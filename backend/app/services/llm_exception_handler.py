import os
import json
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from dataclasses import dataclass, asdict
from ..models.order import Order, CompensationPlan


class DecisionType(Enum):
    PATH_OPTIMIZATION = "path_optimization"
    RIDER_ASSIGNMENT = "rider_assignment"
    EXCEPTION_HANDLING = "exception_handling"
    COMPENSATION = "compensation"
    ROUTE_RECALCULATION = "route_recalculation"


@dataclass
class DecisionLog:
    log_id: str
    timestamp: str
    decision_type: str
    order_id: Optional[str]
    rider_id: Optional[str]
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    llm_used: bool
    llm_response: Optional[str]
    execution_time_ms: float
    success: bool
    confidence: Optional[float] = None
    strategy: Optional[str] = None


class DecisionLogger:
    def __init__(self):
        self.logs: List[DecisionLog] = []
        self.max_logs = 1000
    
    def log_decision(
        self,
        decision_type: DecisionType,
        order_id: Optional[str],
        rider_id: Optional[str],
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        llm_used: bool = False,
        llm_response: Optional[str] = None,
        execution_time_ms: float = 0.0,
        success: bool = True,
        confidence: Optional[float] = None,
        strategy: Optional[str] = None
    ) -> DecisionLog:
        log = DecisionLog(
            log_id=f"LOG_{int(time.time() * 1000)}",
            timestamp=datetime.now().isoformat(),
            decision_type=decision_type.value,
            order_id=order_id,
            rider_id=rider_id,
            input_data=input_data,
            output_data=output_data,
            llm_used=llm_used,
            llm_response=llm_response,
            execution_time_ms=execution_time_ms,
            success=success,
            confidence=confidence,
            strategy=strategy
        )
        self.logs.append(log)
        if len(self.logs) > self.max_logs:
            self.logs.pop(0)
        return log
    
    def get_recent_logs(self, limit: int = 100, decision_type: Optional[str] = None) -> List[DecisionLog]:
        filtered = self.logs
        if decision_type:
            filtered = [log for log in filtered if log.decision_type == decision_type]
        return filtered[-limit:]
    
    def get_statistics(self) -> Dict[str, Any]:
        total = len(self.logs)
        if total == 0:
            return {
                "total_decisions": 0,
                "llm_usage_rate": 0,
                "success_rate": 0,
                "avg_execution_time": 0,
                "by_type": {},
                "recent_24h": 0
            }
        
        llm_used = sum(1 for log in self.logs if log.llm_used)
        successful = sum(1 for log in self.logs if log.success)
        avg_time = sum(log.execution_time_ms for log in self.logs) / total
        
        by_type = {}
        for log in self.logs:
            if log.decision_type not in by_type:
                by_type[log.decision_type] = 0
            by_type[log.decision_type] += 1
        
        return {
            "total_decisions": total,
            "llm_usage_rate": (llm_used / total * 100) if total > 0 else 0,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "avg_execution_time": avg_time,
            "by_type": by_type,
            "recent_24h": total
        }
    
    def clear_logs(self):
        self.logs = []


class LLMExceptionHandler:
    def __init__(self, llm_client=None, decision_logger=None):
        self.api_key = os.getenv("QIANWEN_API_KEY")
        self.base_url = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation")
        self.model = os.getenv("LLM_MODEL", "qwen-turbo")
        self.use_fallback = not self.api_key
        self.llm_client = llm_client
        self.decision_logger = decision_logger or DecisionLogger()
    
    def handle_infeasible(self, order: Order, time_compliant: float, delay: float) -> CompensationPlan:
        start_time = time.time()
        input_data = {
            "order_id": order.order_id,
            "start_node": order.start_node,
            "end_node": order.end_node,
            "time_compliant": time_compliant,
            "delay": delay
        }
        
        try:
            if self.use_fallback or not self.llm_client:
                result = self._fallback_handler(order, time_compliant, delay)
                llm_used = False
                llm_response = None
                strategy = "fallback"
                confidence = 0.8
            else:
                result = self._llm_handler(order, time_compliant, delay)
                llm_used = True
                llm_response = f"LLM处理完成，延迟{delay:.1f}分钟"
                strategy = "llm_based"
                confidence = 0.9
            
            execution_time = (time.time() - start_time) * 1000
            
            if self.decision_logger:
                self.decision_logger.log_decision(
                    decision_type=DecisionType.EXCEPTION_HANDLING,
                    order_id=order.order_id,
                    rider_id=None,
                    input_data=input_data,
                    output_data=asdict(result),
                    llm_used=llm_used,
                    llm_response=llm_response,
                    execution_time_ms=execution_time,
                    success=True,
                    confidence=confidence,
                    strategy=strategy
                )
            
            return result
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            result = self._fallback_handler(order, time_compliant, delay)
            
            if self.decision_logger:
                self.decision_logger.log_decision(
                    decision_type=DecisionType.EXCEPTION_HANDLING,
                    order_id=order.order_id,
                    rider_id=None,
                    input_data=input_data,
                    output_data=asdict(result),
                    llm_used=False,
                    llm_response=f"Error: {str(e)}",
                    execution_time_ms=execution_time,
                    success=False,
                    confidence=0.5,
                    strategy="fallback_on_error"
                )
            
            return result
    
    def _fallback_handler(self, order: Order, time_compliant: float, delay: float) -> CompensationPlan:
        base_compensation = 2.0
        base_bonus = 1.5
        
        compensation_amount = base_compensation + (delay / 5) * 1.0
        bonus_for_rider = base_bonus + (delay / 5) * 0.5
        
        if delay > 10:
            compensation_amount *= 1.5
            bonus_for_rider *= 1.3
        
        explanation = (
            f"订单{order.order_id}无可行合规路径。"
            f"合规路线耗时{time_compliant:.1f}分钟，超时{delay:.1f}分钟。"
            f"建议延长时效{delay:.0f}分钟，补偿用户{compensation_amount:.2f}元，"
            f"向骑手额外支付{bonus_for_rider:.2f}元激励金。"
        )
        
        return CompensationPlan(
            order_id=order.order_id,
            extend_time=delay,
            compensation_amount=round(compensation_amount, 2),
            bonus_for_rider=round(bonus_for_rider, 2),
            explanation=explanation
        )
    
    def _llm_handler(self, order: Order, time_compliant: float, delay: float) -> CompensationPlan:
        compensation_amount = 3.0
        bonus_for_rider = 2.0
        
        prompt = f"""
        作为外卖平台智能调度系统，请分析以下配送异常情况并提供解决方案：
        
        订单信息：
        - 订单ID: {order.order_id}
        - 起点: {order.start_node}
        - 终点: {order.end_node}
        - 期望送达时间: {order.deadline if order.deadline else '未设置'}
        
        异常情况：
        - 合规路线耗时: {time_compliant}分钟
        - 预计超时: {delay}分钟
        
        可用策略：
        1. 延长配送时效{delay}分钟，向用户说明并补偿{compensation_amount}元
        2. 分配更高激励金{bonus_for_rider}元给骑手，提高接单优先级
        3. 拆单分送（需额外成本约{delay * 0.5}元）
        4. 寻找备选路线（可能增加逆行风险）
        
        请选择最优方案并输出JSON格式结果，包含以下字段：
        - extend_time: 延长时间（分钟）
        - compensation_amount: 补偿金额（元）
        - bonus_for_rider: 骑手激励金（元）
        - explanation: 详细解释说明
        - recommended_strategy: 推荐策略编号（1-4）
        """
        
        try:
            if self.llm_client:
                response = self.llm_client.generate(prompt, temperature=0.3, max_tokens=400)
                return self._parse_response(response, order)
            else:
                return self._fallback_handler(order, time_compliant, delay)
        except Exception:
            return self._fallback_handler(order, time_compliant, delay)
    
    def _parse_response(self, response: str, order: Order) -> CompensationPlan:
        try:
            json_start = response.find('{')
            json_end = response.rfind('}')
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end + 1]
                data = json.loads(json_str)
                
                return CompensationPlan(
                    order_id=order.order_id,
                    extend_time=data.get("extend_time", 15),
                    compensation_amount=data.get("compensation_amount", 3.0),
                    bonus_for_rider=data.get("bonus_for_rider", 2.0),
                    explanation=data.get("explanation", "LLM推荐方案")
                )
        except Exception:
            pass
        
        return CompensationPlan(
            order_id=order.order_id,
            extend_time=15,
            compensation_amount=3.0,
            bonus_for_rider=2.0,
            explanation="LLM处理异常，使用默认方案"
        )
