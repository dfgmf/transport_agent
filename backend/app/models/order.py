from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class OrderStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_DELIVERY = "in_delivery"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class Order(BaseModel):
    order_id: str
    start_node: str
    end_node: str
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float
    deadline: datetime
    created_at: datetime = datetime.now()
    status: OrderStatus = OrderStatus.PENDING
    assigned_rider: str = None
    eta: float = None
    compliance_score: float = None
    compensation: float = None
    
    class Config:
        orm_mode = True

class Rider(BaseModel):
    rider_id: str
    name: str
    current_node: str
    current_lat: float
    current_lng: float
    capacity: int = 3
    current_orders: int = 0
    speed: float = 25
    compliance_rate: float = 0.95
    experience_level: str = "normal"
    
    class Config:
        orm_mode = True

class RouteResult(BaseModel):
    order_id: str
    assigned_rider: str = None
    path: list
    path_coords: list
    eta: float
    total_length: float
    compliance_score: float
    is_compliant: bool
    special_notes: str = None
    compensation: float = None

class CompensationPlan(BaseModel):
    order_id: str
    extend_time: float
    compensation_amount: float
    bonus_for_rider: float
    explanation: str