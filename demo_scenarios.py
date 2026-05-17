
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:8000"

class DemoRunner:
    def __init__(self):
        self.base_url = BASE_URL
        self.order_counter = 0
    
    def print_header(self, title):
        print("\n" + "="*60)
        print(f"  {title}")
        print("="*60)
    
    def print_success(self, message):
        print(f"✓ {message}")
    
    def print_info(self, message):
        print(f"  {message}")
    
    def print_error(self, message):
        print(f"✗ {message}")
    
    def create_order(self, order_id, start_node, end_node, weather="sunny", time_of_day="day"):
        network = self._get_network()
        start_coords = None
        end_coords = None
        
        for node in network.get('nodes', []):
            if node['node_id'] == start_node:
                start_coords = (node['lat'], node['lng'])
            if node['node_id'] == end_node:
                end_coords = (node['lat'], node['lng'])
        
        if not start_coords or not end_coords:
            self.print_error(f"无法找到节点坐标: {start_node} -> {end_node}")
            return None
        
        data = {
            "order_id": order_id,
            "start_node": start_node,
            "end_node": end_node,
            "start_lat": start_coords[0],
            "start_lng": start_coords[1],
            "end_lat": end_coords[0],
            "end_lng": end_coords[1],
            "weather": weather,
            "time_of_day": time_of_day
        }
        
        try:
            response = requests.post(f"{self.base_url}/api/orders", json=data)
            if response.status_code == 200:
                result = response.json()
                self.print_success(f"订单 {order_id} 创建成功")
                self.print_info(f"  分配骑手: {result.get('assigned_rider')}")
                self.print_info(f"  预计耗时: {result.get('eta', 0):.1f} 分钟")
                self.print_info(f"  合规评分: {result.get('compliance_score', 0)}")
                return result
            elif response.status_code == 206:
                compensation = json.loads(response.headers.get('X-Compensation-Plan', '{}'))
                self.print_info(f"订单 {order_id} 无合规路径")
                self.print_info(f"  补偿方案: {compensation.get('explanation', 'N/A')}")
                return compensation
        except Exception as e:
            self.print_error(f"创建订单失败: {e}")
            return None
    
    def _get_network(self):
        try:
            response = requests.get(f"{self.base_url}/api/network")
            return response.json()
        except:
            return {}
    
    def get_decisions(self):
        try:
            response = requests.get(f"{self.base_url}/api/decisions")
            return response.json()
        except:
            return {"decisions": []}
    
    def get_statistics(self):
        try:
            response = requests.get(f"{self.base_url}/api/decisions/statistics")
            return response.json()
        except:
            return {}
    
    def clear_decisions(self):
        try:
            requests.post(f"{self.base_url}/api/decisions/clear")
        except:
            pass
    
    def scenario_1_normal_delivery(self):
        """场景1: 午高峰正常配送"""
        self.print_header("场景1: 午高峰正常配送 (A -> E)")
        
        self.print_info("场景描述: 晴朗天气,午高峰时段,从起点到终点的常规配送")
        
        time.sleep(0.5)
        self.create_order("DEMO_001", "A", "E", "sunny", "lunch_rush")
    
    def scenario_2_rainy_day(self):
        """场景2: 雨天配送"""
        self.print_header("场景2: 雨天配送 (B -> E)")
        
        self.print_info("场景描述: 雨天,白天时段,考虑天气因素影响配送路径")
        
        time.sleep(0.5)
        self.create_order("DEMO_002", "B", "E", "rainy", "day")
    
    def scenario_3_multiple_orders(self):
        """场景3: 多订单并发"""
        self.print_header("场景3: 多订单并发配送")
        
        self.print_info("场景描述: 同时创建多个订单,观察系统分配情况")
        
        orders = [
            ("DEMO_003", "A", "C"),
            ("DEMO_004", "B", "D"),
            ("DEMO_005", "C", "E"),
            ("DEMO_006", "A", "D"),
        ]
        
        for order_id, start, end in orders:
            time.sleep(0.3)
            self.create_order(order_id, start, end)
    
    def scenario_4_night_delivery(self):
        """场景4: 夜间配送"""
        self.print_header("场景4: 夜间配送 (G -> E)")
        
        self.print_info("场景描述: 夜间时段,从工业区到终点的配送")
        
        time.sleep(0.5)
        self.create_order("DEMO_007", "G", "E", "sunny", "night")
    
    def scenario_5_alternative_route(self):
        """场景5: 备选路线测试"""
        self.print_header("场景5: 备选路线测试 (A -> F -> H -> E)")
        
        self.print_info("场景描述: 测试绕行路线的选择")
        
        time.sleep(0.5)
        self.create_order("DEMO_008", "A", "E", "sunny", "day")
    
    def show_statistics(self):
        """显示决策统计"""
        self.print_header("决策统计摘要")
        
        stats = self.get_statistics()
        decisions = self.get_decisions()
        
        self.print_info(f"总决策数: {stats.get('total_decisions', 0)}")
        self.print_info(f"LLM使用率: {stats.get('llm_usage_rate', 0):.1f}%")
        self.print_info(f"成功率: {stats.get('success_rate', 0):.1f}%")
        self.print_info(f"平均执行时间: {stats.get('avg_execution_time', 0):.0f}ms")
        
        by_type = stats.get('by_type', {})
        if by_type:
            self.print_info("\n决策类型分布:")
            type_names = {
                'path_optimization': '路径优化',
                'rider_assignment': '骑手分配',
                'exception_handling': '异常处理',
                'compensation': '补偿方案',
                'route_recalculation': '路线重算'
            }
            for decision_type, count in by_type.items():
                name = type_names.get(decision_type, decision_type)
                self.print_info(f"  - {name}: {count}")
        
        self.print_info(f"\n决策日志数量: {len(decisions.get('decisions', []))}")
    
    def run_all_scenarios(self):
        """运行所有演示场景"""
        print("\n" + "="*60)
        print("  外卖配送路径规划系统 - 演示脚本")
        print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        print("="*60)
        
        self.clear_decisions()
        self.print_info("已清空历史决策日志")
        
        time.sleep(1)
        
        self.scenario_1_normal_delivery()
        time.sleep(1)
        
        self.scenario_2_rainy_day()
        time.sleep(1)
        
        self.scenario_3_multiple_orders()
        time.sleep(1)
        
        self.scenario_4_night_delivery()
        time.sleep(1)
        
        self.scenario_5_alternative_route()
        time.sleep(1)
        
        self.show_statistics()
        
        print("\n" + "="*60)
        print("  演示完成!")
        print("  请在前端界面查看详细的决策日志和系统运行情况")
        print("="*60 + "\n")

def main():
    runner = DemoRunner()
    runner.run_all_scenarios()

if __name__ == "__main__":
    main()

