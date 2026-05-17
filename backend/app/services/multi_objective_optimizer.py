import numpy as np
from typing import List, Dict, Tuple
from ..models.road_network import RoadNetwork
from ..models.order import Order, Rider, RouteResult, CompensationPlan

class MultiObjectiveOptimizer:
    def __init__(self, network: RoadNetwork):
        self.network = network
        self.weights = {
            'time': 0.4,
            'compliance': 0.35,
            'cost': 0.25
        }
    
    def update_weights(self, weather: str = "sunny", time_of_day: str = "day"):
        if weather in ["rainy", "snowy"] or time_of_day == "night":
            self.weights['compliance'] = 0.5
            self.weights['time'] = 0.3
            self.weights['cost'] = 0.2
        else:
            self.weights['time'] = 0.4
            self.weights['compliance'] = 0.35
            self.weights['cost'] = 0.25
    
    def estimate_travel_time(self, path_info: List[Dict]) -> float:
        return sum(segment['travel_time'] for segment in path_info)
    
    def compute_compliance_score(self, path_info: List[Dict]) -> float:
        score = 100
        for segment in path_info:
            if not segment.get('reverse_allowed', False):
                score -= 30
        return max(0, score)
    
    def compute_total_cost(self, path_info: List[Dict], rider: Rider = None) -> float:
        base_cost = 3.0
        distance_cost = sum(segment['length'] for segment in path_info) * 0.001
        rider_factor = 0.8 if rider and rider.experience_level == "expert" else 1.0
        return (base_cost + distance_cost) * rider_factor
    
    def solve(self, order: Order, riders: List[Rider]) -> Tuple[RouteResult, bool]:
        all_paths = self.network.get_all_paths(order.start_node, order.end_node)
        
        if not all_paths:
            return self._handle_infeasible(order), False
        
        compliant_paths = [p for p in all_paths if p['is_compliant']]
        
        if not compliant_paths:
            return self._handle_infeasible(order), False
        
        scored_paths = []
        for path in compliant_paths:
            score = self._calculate_multi_objective_score(path)
            scored_paths.append((score, path))
        
        scored_paths.sort(key=lambda x: x[0], reverse=True)
        best_path = scored_paths[0][1]
        
        best_rider = self._select_best_rider(order, riders)
        
        path_coords = []
        for node_id in best_path['path']:
            coords = self.network.get_node_coords(node_id)
            if coords:
                path_coords.append({"lat": coords[0], "lng": coords[1]})
        
        result = RouteResult(
            order_id=order.order_id,
            assigned_rider=best_rider.rider_id if best_rider else None,
            path=best_path['path'],
            path_coords=path_coords,
            eta=best_path['total_time'],
            total_length=best_path['total_length'],
            compliance_score=best_path['compliance_score'],
            is_compliant=best_path['is_compliant'],
            special_notes=self._generate_safety_notes(best_path)
        )
        
        return result, True
    
    def _calculate_multi_objective_score(self, path: Dict) -> float:
        time_score = max(0, 100 - path['total_time'] * 2) / 100
        compliance_score = path['compliance_score'] / 100
        cost_score = max(0, 100 - path['total_length'] * 0.1) / 100
        
        return (
            self.weights['time'] * time_score +
            self.weights['compliance'] * compliance_score +
            self.weights['cost'] * cost_score
        )
    
    def _select_best_rider(self, order: Order, riders: List[Rider]) -> Rider:
        if not riders:
            return None
        
        best_rider = None
        best_score = float('-inf')
        
        for rider in riders:
            if rider.current_orders >= rider.capacity:
                continue
            
            distance_to_start = self._estimate_distance(rider.current_node, order.start_node)
            rider_score = (
                rider.compliance_rate * 50 +
                (1 - distance_to_start / 1000) * 30 +
                (1 if rider.experience_level == "expert" else 0) * 20
            )
            
            if rider_score > best_score:
                best_score = rider_score
                best_rider = rider
        
        return best_rider
    
    def _estimate_distance(self, node1: str, node2: str) -> float:
        path = self.network.get_shortest_path(node1, node2)
        return path['total_length'] if path else float('inf')
    
    def _generate_safety_notes(self, path: Dict) -> str:
        notes = []
        for segment in path['path_info']:
            if not segment.get('reverse_allowed', False):
                notes.append("注意：此路段禁止逆行")
        
        if path['compliance_score'] < 70:
            notes.append("建议骑手严格遵守交通规则")
        
        return "; ".join(notes) if notes else None
    
    def _handle_infeasible(self, order: Order) -> CompensationPlan:
        delay_time = 15
        compensation_amount = 3.0
        bonus_for_rider = 2.0
        
        explanation = f"当前无可行合规路径，建议延长配送时效{delay_time}分钟，向用户补偿{compensation_amount}元，并向骑手额外支付{bonus_for_rider}元激励金"
        
        return CompensationPlan(
            order_id=order.order_id,
            extend_time=delay_time,
            compensation_amount=compensation_amount,
            bonus_for_rider=bonus_for_rider,
            explanation=explanation
        )