import time
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel
from dataclasses import asdict
from ..models.order import Order, Rider, RouteResult, CompensationPlan, OrderStatus
from ..services.multi_objective_optimizer import MultiObjectiveOptimizer
from ..services.llm_exception_handler import LLMExceptionHandler, DecisionLogger, DecisionType
from ..models.road_network import RoadNetwork
from ...llm_client import QianwenClient


router = APIRouter()

network = RoadNetwork.generate_simulation_network()
optimizer = MultiObjectiveOptimizer(network)
llm_client = QianwenClient()
decision_logger = DecisionLogger()
llm_handler = LLMExceptionHandler(llm_client=llm_client, decision_logger=decision_logger)

orders_db = {}
riders_db = {}

initial_riders = [
    Rider(rider_id="R001", name="张三", current_node="A", current_lat=31.2304, current_lng=121.4737, compliance_rate=0.98, experience_level="expert"),
    Rider(rider_id="R002", name="李四", current_node="B", current_lat=31.2315, current_lng=121.4750, compliance_rate=0.95, experience_level="normal"),
    Rider(rider_id="R003", name="王五", current_node="D", current_lat=31.2335, current_lng=121.4755, compliance_rate=0.92, experience_level="normal"),
    Rider(rider_id="R004", name="赵六", current_node="G", current_lat=31.2340, current_lng=121.4740, compliance_rate=0.97, experience_level="expert"),
    Rider(rider_id="R005", name="钱七", current_node="C", current_lat=31.2325, current_lng=121.4765, compliance_rate=0.93, experience_level="normal"),
]

for rider in initial_riders:
    riders_db[rider.rider_id] = rider


class OrderCreate(BaseModel):
    order_id: str
    start_node: str
    end_node: str
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float
    weather: Optional[str] = "sunny"
    time_of_day: Optional[str] = "day"


class ExceptionHandleRequest(BaseModel):
    order_id: str
    start_node: str
    end_node: str
    reason: str
    available_strategies: Optional[List[str]] = None
    context: Optional[dict] = None


@router.get("/orders", response_model=List[Order])
async def get_orders(status: str = None):
    orders = list(orders_db.values())
    if status:
        orders = [o for o in orders if o.status == status]
    return orders


@router.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: str):
    if order_id not in orders_db:
        raise HTTPException(status_code=404, detail="Order not found")
    return orders_db[order_id]


@router.post("/orders", response_model=RouteResult)
async def create_order(order_data: OrderCreate):
    start_time = time.time()
    order = Order(
        order_id=order_data.order_id,
        start_node=order_data.start_node,
        end_node=order_data.end_node,
        start_lat=order_data.start_lat,
        start_lng=order_data.start_lng,
        end_lat=order_data.end_lat,
        end_lng=order_data.end_lng,
        deadline=None
    )
    orders_db[order.order_id] = order
    
    optimizer.update_weights(weather=order_data.weather, time_of_day=order_data.time_of_day)
    
    riders = list(riders_db.values())
    result, success = optimizer.solve(order, riders)
    
    execution_time = (time.time() - start_time) * 1000
    
    if success:
        order.status = OrderStatus.ASSIGNED
        order.assigned_rider = result.assigned_rider
        order.eta = result.eta
        order.compliance_score = result.compliance_score
        
        if result.assigned_rider in riders_db:
            riders_db[result.assigned_rider].current_orders += 1
        
        decision_logger.log_decision(
            decision_type=DecisionType.PATH_OPTIMIZATION,
            order_id=order.order_id,
            rider_id=result.assigned_rider,
            input_data={
                "start_node": order.start_node,
                "end_node": order.end_node,
                "weather": order_data.weather,
                "time_of_day": order_data.time_of_day
            },
            output_data={
                "eta": result.eta,
                "compliance_score": result.compliance_score,
                "path": result.path
            },
            llm_used=False,
            execution_time_ms=execution_time,
            success=True,
            confidence=0.85,
            strategy="nsga2_optimization"
        )
        
        return result
    else:
        compensation_result = llm_handler.handle_infeasible(order, result.eta, 10.0)
        
        decision_logger.log_decision(
            decision_type=DecisionType.COMPENSATION,
            order_id=order.order_id,
            rider_id=None,
            input_data={
                "start_node": order.start_node,
                "end_node": order.end_node,
                "weather": order_data.weather,
                "time_of_day": order_data.time_of_day
            },
            output_data=asdict(compensation_result),
            llm_used=llm_client.is_configured(),
            execution_time_ms=execution_time,
            success=False,
            confidence=0.7,
            strategy="compensation_plan"
        )
        
        raise HTTPException(
            status_code=206, 
            detail="No compliant path found", 
            headers={"X-Compensation-Plan": compensation_result.model_dump_json()}
        )


@router.post("/orders/{order_id}/optimize", response_model=RouteResult)
async def optimize_order(order_id: str, weather: str = "sunny", time_of_day: str = "day"):
    if order_id not in orders_db:
        raise HTTPException(status_code=404, detail="Order not found")
    
    start_time = time.time()
    order = orders_db[order_id]
    optimizer.update_weights(weather=weather, time_of_day=time_of_day)
    
    riders = list(riders_db.values())
    result, success = optimizer.solve(order, riders)
    
    execution_time = (time.time() - start_time) * 1000
    
    if success:
        decision_logger.log_decision(
            decision_type=DecisionType.ROUTE_RECALCULATION,
            order_id=order.order_id,
            rider_id=result.assigned_rider,
            input_data={
                "weather": weather,
                "time_of_day": time_of_day
            },
            output_data={
                "eta": result.eta,
                "compliance_score": result.compliance_score
            },
            llm_used=False,
            execution_time_ms=execution_time,
            success=True,
            confidence=0.85
        )
        return result
    else:
        compensation_result = llm_handler.handle_infeasible(order, result.eta, 10.0)
        raise HTTPException(
            status_code=206, 
            detail="No compliant path found", 
            headers={"X-Compensation-Plan": compensation_result.model_dump_json()}
        )


@router.get("/riders", response_model=List[Rider])
async def get_riders():
    return list(riders_db.values())


@router.get("/riders/{rider_id}", response_model=Rider)
async def get_rider(rider_id: str):
    if rider_id not in riders_db:
        raise HTTPException(status_code=404, detail="Rider not found")
    return riders_db[rider_id]


@router.get("/network")
async def get_network():
    return network.to_json()


@router.get("/test-optimization")
async def test_optimization(start_node: str = "A", end_node: str = "E", weather: str = "sunny", time_of_day: str = "day"):
    optimizer.update_weights(weather=weather, time_of_day=time_of_day)
    
    riders = list(riders_db.values())
    
    test_order = Order(
        order_id="TEST_001",
        start_node=start_node,
        end_node=end_node,
        start_lat=network.nodes[start_node].lat,
        start_lng=network.nodes[start_node].lng,
        end_lat=network.nodes[end_node].lat,
        end_lng=network.nodes[end_node].lng,
        deadline=None
    )
    
    result, success = optimizer.solve(test_order, riders)
    
    if success:
        return {"success": True, "result": result.model_dump()}
    else:
        return {"success": False, "compensation_plan": result.model_dump()}


@router.post("/demo/scenario/{scenario_id}")
async def load_demo_scenario(scenario_id: int):
    scenarios = {
        1: {"weather": "sunny", "time_of_day": "lunch_rush", "description": "午高峰配送"},
        2: {"weather": "rainy", "time_of_day": "day", "description": "雨天配送"},
        3: {"weather": "sunny", "time_of_day": "night", "description": "夜间配送"},
    }
    
    if scenario_id not in scenarios:
        raise HTTPException(status_code=404, detail="Scenario not found")
    
    scenario = scenarios[scenario_id]
    optimizer.update_weights(weather=scenario["weather"], time_of_day=scenario["time_of_day"])
    
    return {
        "scenario_id": scenario_id,
        "description": scenario["description"],
        "current_weights": optimizer.weights
    }


@router.get("/decisions")
async def get_decisions(limit: int = 100, decision_type: Optional[str] = None):
    logs = decision_logger.get_recent_logs(limit=limit, decision_type=decision_type)
    return {
        "decisions": [asdict(log) for log in logs],
        "total": len(logs)
    }


@router.get("/decisions/statistics")
async def get_decision_statistics():
    return decision_logger.get_statistics()


@router.post("/decisions/clear")
async def clear_decisions():
    decision_logger.clear_logs()
    return {"message": "Decision logs cleared successfully"}


@router.post("/llm/handle-exception")
async def handle_exception(request: ExceptionHandleRequest):
    if request.order_id not in orders_db:
        raise HTTPException(status_code=404, detail="Order not found")
    
    order = orders_db[request.order_id]
    result = llm_handler.handle_infeasible(order, 15.0, 10.0)
    
    return {
        "success": True,
        "result": result.model_dump()
    }
