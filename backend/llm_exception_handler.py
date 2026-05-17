from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import os
import time
from enum import Enum


class DecisionType(Enum):
    PATH_PLANNING = "path_planning"
    RIDER_ASSIGNMENT = "rider_assignment"
    EXCEPTION_HANDLING = "exception_handling"
    WEIGHT_ADJUSTMENT = "weight_adjustment"
    EMERGENCY_BYPASS = "emergency_bypass"


class DecisionStatus(Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    PENDING = "pending"
    FALLBACK = "fallback"
    ERROR = "error"


@dataclass
class DecisionLog:
    decision_id: str
    timestamp: datetime
    decision_type: DecisionType
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    llm_response: Optional[str] = None
    llm_used: bool = False
    status: DecisionStatus = DecisionStatus.PENDING
    execution_time_ms: float = 0.0
    confidence: float = 0.0
    reasoning: str = ""
    alternatives: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "timestamp": self.timestamp.isoformat(),
            "decision_type": self.decision_type.value,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "llm_response": self.llm_response,
            "llm_used": self.llm_used,
            "status": self.status.value,
            "execution_time_ms": self.execution_time_ms,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "alternatives": self.alternatives
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DecisionLog':
        return cls(
            decision_id=data["decision_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            decision_type=DecisionType(data["decision_type"]),
            input_data=data["input_data"],
            output_data=data["output_data"],
            llm_response=data.get("llm_response"),
            llm_used=data.get("llm_used", False),
            status=DecisionStatus(data.get("status", "pending")),
            execution_time_ms=data.get("execution_time_ms", 0.0),
            confidence=data.get("confidence", 0.0),
            reasoning=data.get("reasoning", ""),
            alternatives=data.get("alternatives", [])
        )


class DecisionLogger:
    def __init__(self, log_dir: str = "decision_logs"):
        self.log_dir = log_dir
        self.logs: List[DecisionLog] = []
        self.log_file = os.path.join(log_dir, f"decisions_{datetime.now().strftime('%Y%m%d')}.jsonl")
        self._ensure_log_dir()
    
    def _ensure_log_dir(self):
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
    
    def log(self, decision: DecisionLog) -> str:
        self.logs.append(decision)
        self._write_to_file(decision)
        return decision.decision_id
    
    def _write_to_file(self, decision: DecisionLog):
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(decision.to_dict(), ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"Warning: Failed to write decision log: {e}")
    
    def get_recent_logs(self, limit: int = 100) -> List[DecisionLog]:
        return self.logs[-limit:]
    
    def get_logs_by_type(self, decision_type: DecisionType) -> List[DecisionLog]:
        return [log for log in self.logs if log.decision_type == decision_type]
    
    def get_logs_by_status(self, status: DecisionStatus) -> List[DecisionLog]:
        return [log for log in self.logs if log.status == status]
    
    def get_statistics(self) -> Dict[str, Any]:
        total = len(self.logs)
        if total == 0:
            return {"total": 0}
        
        status_counts = {}
        type_counts = {}
        llm_count = 0
        avg_execution_time = 0.0
        
        for log in self.logs:
            status_counts[log.status.value] = status_counts.get(log.status.value, 0) + 1
            type_counts[log.decision_type.value] = type_counts.get(log.decision_type.value, 0) + 1
            if log.llm_used:
                llm_count += 1
            avg_execution_time += log.execution_time_ms
        
        avg_execution_time /= total
        
        return {
            "total": total,
            "status_counts": status_counts,
            "type_counts": type_counts,
            "llm_used_count": llm_count,
            "llm_usage_percentage": (llm_count / total) * 100,
            "avg_execution_time_ms": avg_execution_time
        }
    
    def clear(self):
        self.logs = []


class LLMExceptionHandler:
    def __init__(self, llm_client=None, logger=None):
        self.llm_client = llm_client
        self.logger = logger or DecisionLogger()
        
        self.fallback_strategies = {
            "delay_extension": self._delay_extension_strategy,
            "compensation": self._compensation_strategy,
            "rider_reward": self._rider_reward_strategy,
            "route_optimization": self._route_optimization_strategy
        }
    
    def handle_exception(self, 
                       order_id: str,
                       start_node: str,
                       end_node: str,
                       reason: str,
                       available_strategies: List[str] = None,
                       context: Dict[str, Any] = None) -> Dict[str, Any]:
        
        start_time = time.time()
        
        if available_strategies is None:
            available_strategies = ["delay_extension", "compensation", "rider_reward"]
        
        if context is None:
            context = {}
        
        decision_id = f"decision_{int(time.time() * 1000)}"
        
        try:
            if self.llm_client:
                llm_result = self._call_llm(
                    order_id=order_id,
                    start_node=start_node,
                    end_node=end_node,
                    reason=reason,
                    available_strategies=available_strategies,
                    context=context
                )
                
                execution_time = (time.time() - start_time) * 1000
                
                decision_log = DecisionLog(
                    decision_id=decision_id,
                    timestamp=datetime.now(),
                    decision_type=DecisionType.EXCEPTION_HANDLING,
                    input_data={
                        "order_id": order_id,
                        "start_node": start_node,
                        "end_node": end_node,
                        "reason": reason,
                        "context": context
                    },
                    output_data=llm_result,
                    llm_response=llm_result.get("llm_raw_response"),
                    llm_used=True,
                    status=DecisionStatus.ACCEPTED,
                    execution_time_ms=execution_time,
                    confidence=llm_result.get("confidence", 0.7),
                    reasoning=llm_result.get("reasoning", "")
                )
                
                self.logger.log(decision_log)
                return llm_result
            
            else:
                fallback_result = self._use_fallback_strategies(
                    order_id, start_node, end_node, reason, available_strategies
                )
                
                execution_time = (time.time() - start_time) * 1000
                
                decision_log = DecisionLog(
                    decision_id=decision_id,
                    timestamp=datetime.now(),
                    decision_type=DecisionType.EXCEPTION_HANDLING,
                    input_data={
                        "order_id": order_id,
                        "start_node": start_node,
                        "end_node": end_node,
                        "reason": reason,
                        "context": context
                    },
                    output_data=fallback_result,
                    llm_used=False,
                    status=DecisionStatus.FALLBACK,
                    execution_time_ms=execution_time,
                    confidence=0.5,
                    reasoning="No LLM configured, using fallback strategy"
                )
                
                self.logger.log(decision_log)
                return fallback_result
        
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            
            error_result = self._delay_extension_strategy(
                order_id, start_node, end_node, reason
            )
            
            decision_log = DecisionLog(
                decision_id=decision_id,
                timestamp=datetime.now(),
                decision_type=DecisionType.EXCEPTION_HANDLING,
                input_data={
                    "order_id": order_id,
                    "start_node": start_node,
                    "end_node": end_node,
                    "reason": reason,
                    "error": str(e)
                },
                output_data=error_result,
                llm_used=False,
                status=DecisionStatus.ERROR,
                execution_time_ms=execution_time,
                confidence=0.3,
                reasoning=f"LLM error: {str(e)}, using emergency fallback"
            )
            
            self.logger.log(decision_log)
            return error_result
    
    def _call_llm(self, order_id: str, start_node: str, end_node: str, 
                reason: str, available_strategies: List[str], 
                context: Dict[str, Any]) -> Dict[str, Any]:
        
        prompt = self._build_prompt(order_id, start_node, end_node, reason, 
                                   available_strategies, context)
        
        llm_response = self.llm_client.generate(prompt)
        
        result = self._parse_llm_response(llm_response)
        
        result["llm_raw_response"] = llm_response
        
        return result
    
    def _build_prompt(self, order_id: str, start_node: str, end_node: str, 
                    reason: str, available_strategies: List[str], 
                    context: Dict[str, Any]) -> str:
        
        strategies_desc = "\n".join([f"- {s}" for s in available_strategies])
        
        return f"""你是一个外卖配送调度系统的智能决策助手。

当前情况：
- 订单ID：{order_id}
- 起点：{start_node}
- 终点：{end_node}
- 问题：{reason}

可用策略：
{strategies_desc}

请选择最优策略，或者组合多个策略。

请以JSON格式回复，包含：
- "strategy": 选择的策略名或组合策略名
- "extend_time": 延长的时间（分钟，如15）
- "compensation_amount": 补偿金额（元，如3.0）
- "bonus_for_rider": 骑手奖励（元，如2.0）
- "reasoning": 决策理由
- "confidence": 置信度（0-1，如0.8）

示例输出：
{{
  "strategy": "delay_extension + compensation",
  "extend_time": 15,
  "compensation_amount": 3.0,
  "bonus_for_rider": 2.0,
  "reasoning": "考虑到高峰期交通拥堵，延长配送时间并提供小额补偿是最佳选择。",
  "confidence": 0.85
}}"""
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        try:
            result = json.loads(response)
            return result
        except json.JSONDecodeError:
            try:
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
            except:
                pass
            
            return {
                "strategy": "delay_extension",
                "extend_time": 15,
                "compensation_amount": 3.0,
                "bonus_for_rider": 2.0,
                "reasoning": "Failed to parse LLM response, using default",
                "confidence": 0.5
            }
    
    def _use_fallback_strategies(self, order_id: str, start_node: str, 
                               end_node: str, reason: str, 
                               available_strategies: List[str]) -> Dict[str, Any]:
        
        if "delay_extension" in available_strategies:
            return self._delay_extension_strategy(order_id, start_node, end_node, reason)
        
        return {
            "strategy": "default",
            "extend_time": 15,
            "compensation_amount": 3.0,
            "bonus_for_rider": 2.0,
            "reasoning": "Using default fallback strategy",
            "confidence": 0.5
        }
    
    def _delay_extension_strategy(self, order_id: str, start_node: str, 
                                end_node: str, reason: str) -> Dict[str, Any]:
        return {
            "strategy": "delay_extension",
            "extend_time": 15,
            "compensation_amount": 3.0,
            "bonus_for_rider": 2.0,
            "reasoning": f"延长配送时间15分钟，补偿用户3元，骑手奖励2元。原因：{reason}",
            "confidence": 0.7
        }
    
    def _compensation_strategy(self, order_id: str, start_node: str, 
                             end_node: str, reason: str) -> Dict[str, Any]:
        return {
            "strategy": "compensation",
            "extend_time": 0,
            "compensation_amount": 5.0,
            "bonus_for_rider": 3.0,
            "reasoning": f"直接补偿用户5元，骑手奖励3元。原因：{reason}",
            "confidence": 0.6
        }
    
    def _rider_reward_strategy(self, order_id: str, start_node: str, 
                              end_node: str, reason: str) -> Dict[str, Any]:
        return {
            "strategy": "rider_reward",
            "extend_time": 10,
            "compensation_amount": 2.0,
            "bonus_for_rider": 5.0,
            "reasoning": f"小幅延长时间，主要通过增加骑手奖励来激励。原因：{reason}",
            "confidence": 0.65
        }
    
    def _route_optimization_strategy(self, order_id: str, start_node: str, 
                                   end_node: str, reason: str) -> Dict[str, Any]:
        return {
            "strategy": "route_optimization",
            "extend_time": 5,
            "compensation_amount": 0,
            "bonus_for_rider": 1.0,
            "reasoning": f"优化路线，小幅度延长时间。原因：{reason}",
            "confidence": 0.75
        }
