import random
from collections import deque
from typing import List, Tuple, Dict

class ExperienceReplay:
    def __init__(self, capacity: int = 10000):
        self.memory = deque(maxlen=capacity)
        self.gamma = 0.99
        self.alpha = 0.1
    
    def store(self, state: Dict, action: str, reward: float, next_state: Dict):
        experience = {
            'state': state,
            'action': action,
            'reward': reward,
            'next_state': next_state
        }
        self.memory.append(experience)
    
    def sample(self, batch_size: int) -> List[Dict]:
        if len(self.memory) < batch_size:
            return list(self.memory)
        return random.sample(list(self.memory), batch_size)
    
    def calculate_reward(self, order_result: Dict) -> float:
        reward = 0
        
        if order_result.get('is_compliant', False):
            reward += 10
        if order_result.get('on_time', False):
            reward += 5
        if order_result.get('rider_accepted', False):
            reward += 2
        if order_result.get('new_path_found', False):
            reward += 15
        
        if order_result.get('detected_reverse', False):
            reward -= 50
        if order_result.get('user_complaint', False):
            reward -= 20
        if order_result.get('rider_rejected', False):
            reward -= 5
        
        return reward
    
    def get_statistics(self) -> Dict:
        if not self.memory:
            return {
                'total_experiences': 0,
                'avg_reward': 0,
                'compliance_rate': 0,
                'on_time_rate': 0
            }
        
        total_reward = sum(exp['reward'] for exp in self.memory)
        compliant_count = sum(1 for exp in self.memory if exp['state'].get('is_compliant', False))
        on_time_count = sum(1 for exp in self.memory if exp['state'].get('on_time', False))
        
        return {
            'total_experiences': len(self.memory),
            'avg_reward': total_reward / len(self.memory),
            'compliance_rate': compliant_count / len(self.memory),
            'on_time_rate': on_time_count / len(self.memory)
        }