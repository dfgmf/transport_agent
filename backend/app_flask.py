from flask import Flask, request, jsonify
from flask_cors import CORS
import networkx as nx
import requests
import os
import json
import logging
from dotenv import load_dotenv

from llm_client import QianwenClient
from llm_exception_handler import LLMExceptionHandler, DecisionLogger, DecisionType, DecisionStatus, DecisionLog
from multi_objective_optimizer import NSGAII, MultiObjectiveOptimizer, QLearningAgent, ExperienceReplay

load_dotenv()

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

class LLMHandler:
    def __init__(self):
        self.api_key = os.getenv("QIANWEN_API_KEY", "")
        self.model_name = os.getenv("LLM_MODEL", "qwen-turbo")
        self.base_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    
    def is_configured(self):
        return self.api_key != ""
    
    def call_llm(self, prompt):
        if not self.is_configured():
            return None
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "input": {
                "prompt": prompt
            },
            "parameters": {
                "temperature": 0.7,
                "max_tokens": 500
            }
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            return result["output"]["text"]
        except Exception as e:
            print(f"LLM调用失败: {str(e)}")
            return None
    
    def handle_exception(self, start_node, end_node, delay_minutes=15):
        if not self.is_configured():
            return {
                "extend_time": delay_minutes,
                "compensation_amount": 3.0,
                "bonus_for_rider": 2.0,
                "explanation": f"从{start_node}到{end_node}无可行合规路径，建议延长配送时效{delay_minutes}分钟，向用户补偿3元，并向骑手额外支付2元激励金"
            }
        
        prompt = f"""
        你是一个外卖配送调度系统的AI助手。
        
        当前问题：订单从节点{start_node}到节点{end_node}，所有合规路线都会超时{delay_minutes}分钟。
        
        请提供最优解决方案，包括：
        1. 是否延长配送时效？如果延长，延长多久？
        2. 需要向用户补偿多少金额（单位：元）？
        3. 是否需要给骑手额外激励金（单位：元）？
        4. 简要说明决策理由。
        
        请用JSON格式输出，包含以下字段：
        - extend_time: 延长的分钟数（整数）
        - compensation_amount: 用户补偿金额（浮点数）
        - bonus_for_rider: 骑手激励金额（浮点数）
        - explanation: 决策理由（字符串）
        
        示例输出格式：
        {{"extend_time": 15, "compensation_amount": 3.0, "bonus_for_rider": 2.0, "explanation": "理由说明"}}
        """
        
        llm_response = self.call_llm(prompt)
        
        if llm_response:
            try:
                result = json.loads(llm_response)
                return result
            except:
                print("LLM响应解析失败，使用默认方案")
        
        return {
            "extend_time": delay_minutes,
            "compensation_amount": 3.0,
            "bonus_for_rider": 2.0,
            "explanation": f"从{start_node}到{end_node}无可行合规路径，建议延长配送时效{delay_minutes}分钟，向用户补偿3元，并向骑手额外支付2元激励金"
        }

llm_client = QianwenClient()
decision_logger = DecisionLogger()
llm_exception_handler = LLMExceptionHandler(llm_client, decision_logger)

class RoadNode:
    def __init__(self, node_id, lat, lng, name=""):
        self.node_id = node_id
        self.lat = lat
        self.lng = lng
        self.name = name
    
    def to_dict(self):
        return {
            "node_id": self.node_id,
            "lat": self.lat,
            "lng": self.lng,
            "name": self.name
        }

class RoadEdge:
    def __init__(self, u, v, length, speed_limit=30, reverse_allowed=False, oneway=True):
        self.u = u
        self.v = v
        self.length = length
        self.speed_limit = speed_limit
        self.reverse_allowed = reverse_allowed
        self.oneway = oneway
    
    def get_travel_time(self):
        return self.length / (self.speed_limit / 3.6)

class RoadNetwork:
    def __init__(self):
        self.G = nx.DiGraph()
        self.nodes = {}
        self.edges = {}
    
    def add_node(self, node):
        self.nodes[node.node_id] = node
        self.G.add_node(node.node_id, **node.to_dict())
    
    def add_edge(self, edge):
        edge_key = (edge.u, edge.v)
        self.edges[edge_key] = edge
        
        travel_time = edge.get_travel_time()
        self.G.add_edge(edge.u, edge.v, 
                       length=edge.length,
                       speed_limit=edge.speed_limit,
                       reverse_allowed=edge.reverse_allowed,
                       oneway=edge.oneway,
                       travel_time=travel_time)
        
        if edge.reverse_allowed:
            reverse_key = (edge.v, edge.u)
            self.edges[reverse_key] = RoadEdge(edge.v, edge.u, edge.length, 
                                              edge.speed_limit, True, False)
            self.G.add_edge(edge.v, edge.u,
                           length=edge.length,
                           speed_limit=edge.speed_limit,
                           reverse_allowed=True,
                           oneway=False,
                           travel_time=travel_time)
    
    def get_shortest_path(self, start_id, end_id, weight='travel_time'):
        try:
            path = nx.shortest_path(self.G, start_id, end_id, weight=weight)
            path_info = []
            total_time = 0
            total_length = 0
            
            for i in range(len(path) - 1):
                u, v = path[i], path[i+1]
                edge = self.G[u][v]
                path_info.append({
                    "from": u,
                    "to": v,
                    "length": edge['length'],
                    "travel_time": edge['travel_time'],
                    "reverse_allowed": edge['reverse_allowed']
                })
                total_time += edge['travel_time']
                total_length += edge['length']
            
            return {
                "path": path,
                "path_info": path_info,
                "total_time": total_time,
                "total_length": total_length,
                "compliance_score": self._calculate_compliance(path)
            }
        except nx.NetworkXNoPath:
            return None
    
    def _calculate_compliance(self, path):
        score = 100
        for i in range(len(path) - 1):
            u, v = path[i], path[i+1]
            if u in self.G and v in self.G[u]:
                edge = self.G[u][v]
                if edge.get('oneway', False) and not edge.get('reverse_allowed', False):
                    score -= 10
        return max(0, score)
    
    def get_all_paths(self, start_id, end_id, max_paths=10):
        all_paths = []
        try:
            for path in nx.all_simple_paths(self.G, start_id, end_id, cutoff=15):
                if len(all_paths) >= max_paths:
                    break
                
                path_info = []
                total_time = 0
                total_length = 0
                
                for i in range(len(path) - 1):
                    u, v = path[i], path[i+1]
                    edge = self.G[u][v]
                    path_info.append({
                        "from": u,
                        "to": v,
                        "length": edge['length'],
                        "travel_time": edge['travel_time'],
                        "reverse_allowed": edge.get('reverse_allowed', False)
                    })
                    total_time += edge['travel_time']
                    total_length += edge['length']
                
                compliance_score = self._calculate_compliance(path)
                all_paths.append({
                    "path": path,
                    "path_info": path_info,
                    "total_time": total_time,
                    "total_length": total_length,
                    "compliance_score": compliance_score,
                    "is_compliant": compliance_score >= 60
                })
        except nx.NetworkXNoPath:
            pass
        
        return all_paths
    
    @classmethod
    def generate_simulation_network(cls):
        network = cls()
        
        nodes = [
            RoadNode("A", 31.2304, 121.4737, "起点区域"),
            RoadNode("B", 31.2315, 121.4750, "十字路口1"),
            RoadNode("C", 31.2325, 121.4765, "商业区"),
            RoadNode("D", 31.2335, 121.4755, "住宅区"),
            RoadNode("E", 31.2345, 121.4775, "终点区域"),
            RoadNode("F", 31.2310, 121.4780, "绕行路段"),
            RoadNode("G", 31.2340, 121.4740, "工业区"),
            RoadNode("H", 31.2320, 121.4785, "备选路线")
        ]
        
        for node in nodes:
            network.add_node(node)
        
        edges = [
            RoadEdge("A", "B", 500, 30, False, True),
            RoadEdge("B", "C", 400, 30, False, True),
            RoadEdge("C", "E", 600, 30, False, True),
            RoadEdge("B", "D", 350, 30, False, True),
            RoadEdge("D", "E", 500, 30, False, True),
            RoadEdge("B", "F", 450, 30, True, False),
            RoadEdge("F", "H", 300, 30, False, True),
            RoadEdge("H", "E", 450, 30, False, True),
            RoadEdge("A", "G", 400, 30, False, True),
            RoadEdge("G", "D", 300, 30, False, True),
            RoadEdge("D", "C", 250, 30, False, True),
            RoadEdge("C", "D", 250, 30, False, True)
        ]
        
        for edge in edges:
            network.add_edge(edge)
        
        return network
    
    def to_json(self):
        nodes_list = [node.to_dict() for node in self.nodes.values()]
        edges_list = []
        for (u, v), edge in self.edges.items():
            edges_list.append({
                "u": u,
                "v": v,
                "length": edge.length,
                "speed_limit": edge.speed_limit,
                "reverse_allowed": edge.reverse_allowed,
                "oneway": edge.oneway
            })
        return {
            "nodes": nodes_list,
            "edges": edges_list
        }

class MultiObjectiveOptimizer:
    def __init__(self, network):
        self.network = network
        self.weights = {
            'time': 0.4,
            'compliance': 0.35,
            'cost': 0.25
        }
    
    def update_weights(self, weather="sunny", time_of_day="day"):
        if weather == "rainy":
            self.weights['time'] = 0.5
            self.weights['compliance'] = 0.3
            self.weights['cost'] = 0.2
        elif time_of_day == "night":
            self.weights['time'] = 0.35
            self.weights['compliance'] = 0.4
            self.weights['cost'] = 0.25
        else:
            self.weights = {'time': 0.4, 'compliance': 0.35, 'cost': 0.25}
    
    def solve(self, start_node, end_node):
        all_paths = self.network.get_all_paths(start_node, end_node)
        
        if not all_paths:
            return self._handle_infeasible(start_node, end_node), False
        
        compliant_paths = [p for p in all_paths if p['is_compliant']]
        
        if not compliant_paths:
            return self._handle_infeasible(start_node, end_node), False
        
        scored_paths = []
        for path in compliant_paths:
            score = self._calculate_multi_objective_score(path)
            scored_paths.append((score, path))
        
        scored_paths.sort(key=lambda x: x[0], reverse=True)
        best_path = scored_paths[0][1]
        
        path_coords = []
        for node_id in best_path['path']:
            if node_id in self.network.nodes:
                node = self.network.nodes[node_id]
                path_coords.append({"lat": node.lat, "lng": node.lng})
        
        result = {
            "order_id": "",
            "path": best_path['path'],
            "path_coords": path_coords,
            "eta": best_path['total_time'],
            "total_length": best_path['total_length'],
            "compliance_score": best_path['compliance_score'],
            "assigned_rider": "R001"
        }
        
        return result, True
    
    def _calculate_multi_objective_score(self, path):
        time_score = max(0, 100 - path['total_time'] * 2) / 100
        compliance_score = path['compliance_score'] / 100
        cost_score = max(0, 100 - path['total_length'] * 0.1) / 100
        
        return (
            self.weights['time'] * time_score +
            self.weights['compliance'] * compliance_score +
            self.weights['cost'] * cost_score
        )
    
    def _handle_infeasible(self, start, end):
        return llm_handler.handle_exception(start, end)

from multi_objective_optimizer import NSGAII, MultiObjectiveOptimizer as AdvancedOptimizer, QLearningAgent, ExperienceReplay

network = RoadNetwork.generate_simulation_network()
advanced_optimizer = AdvancedOptimizer(network)
optimizer = MultiObjectiveOptimizer(network)

orders_db = {}
riders_db = {
    "R001": {"rider_id": "R001", "name": "张三", "current_node": "A", "current_lat": 31.2304, "current_lng": 121.4737, "compliance_rate": 0.98, "experience_level": "expert", "current_orders": 0, "capacity": 5},
    "R002": {"rider_id": "R002", "name": "李四", "current_node": "B", "current_lat": 31.2315, "current_lng": 121.4750, "compliance_rate": 0.95, "experience_level": "normal", "current_orders": 0, "capacity": 5},
    "R003": {"rider_id": "R003", "name": "王五", "current_node": "D", "current_lat": 31.2335, "current_lng": 121.4755, "compliance_rate": 0.92, "experience_level": "normal", "current_orders": 0, "capacity": 5},
    "R004": {"rider_id": "R004", "name": "赵六", "current_node": "G", "current_lat": 31.2340, "current_lng": 121.4740, "compliance_rate": 0.97, "experience_level": "expert", "current_orders": 0, "capacity": 5},
    "R005": {"rider_id": "R005", "name": "钱七", "current_node": "C", "current_lat": 31.2325, "current_lng": 121.4765, "compliance_rate": 0.93, "experience_level": "normal", "current_orders": 0, "capacity": 5}
}

@app.route('/')
def root():
    return jsonify({"message": "外卖配送路径规划系统 - 合规路径优化"})

@app.route('/health')
def health_check():
    return jsonify({"status": "healthy"})

@app.route('/api/network')
def get_network():
    return jsonify(network.to_json())

@app.route('/api/orders', methods=['GET'])
def get_orders():
    status = request.args.get('status')
    orders = list(orders_db.values())
    if status:
        orders = [o for o in orders if o.get('status') == status]
    return jsonify(orders)

@app.route('/api/orders/<order_id>', methods=['GET'])
def get_order(order_id):
    if order_id not in orders_db:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(orders_db[order_id])

@app.route('/api/orders', methods=['POST'])
def create_order():
    try:
        order_data = request.get_json()
        order_id = order_data.get('order_id')
        
        optimizer.update_weights(
            weather=order_data.get('weather', 'sunny'),
            time_of_day=order_data.get('time_of_day', 'day')
        )
        
        result, success = optimizer.solve(
            order_data.get('start_node'),
            order_data.get('end_node')
        )
        
        if success:
            order = {
                "order_id": order_id,
                "start_node": order_data.get('start_node'),
                "end_node": order_data.get('end_node'),
                "start_lat": order_data.get('start_lat'),
                "start_lng": order_data.get('start_lng'),
                "end_lat": order_data.get('end_lat'),
                "end_lng": order_data.get('end_lng'),
                "status": "assigned",
                "assigned_rider": result.get('assigned_rider'),
                "eta": result.get('eta'),
                "compliance_score": result.get('compliance_score'),
                "path": result.get('path'),
                "path_coords": result.get('path_coords')
            }
            orders_db[order_id] = order
            
            if result.get('assigned_rider') in riders_db:
                riders_db[result.get('assigned_rider')]['current_orders'] += 1
            
            return jsonify(result)
        else:
            return jsonify(result), 206
    except Exception as e:
        logger.error(f"Error in create_order: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/orders/<order_id>/optimize', methods=['POST'])
def optimize_order(order_id):
    if order_id not in orders_db:
        return jsonify({"error": "Order not found"}), 404
    
    weather = request.args.get('weather', 'sunny')
    time_of_day = request.args.get('time_of_day', 'day')
    
    optimizer.update_weights(weather=weather, time_of_day=time_of_day)
    
    order = orders_db[order_id]
    result, success = optimizer.solve(order['start_node'], order['end_node'])
    
    if success:
        return jsonify(result)
    else:
        return jsonify(result), 206

@app.route('/api/riders', methods=['GET'])
def get_riders():
    return jsonify(list(riders_db.values()))

@app.route('/api/riders/<rider_id>', methods=['GET'])
def get_rider(rider_id):
    if rider_id not in riders_db:
        return jsonify({"error": "Rider not found"}), 404
    return jsonify(riders_db[rider_id])

@app.route('/api/test-optimization')
def test_optimization():
    start_node = request.args.get('start_node', 'A')
    end_node = request.args.get('end_node', 'E')
    weather = request.args.get('weather', 'sunny')
    time_of_day = request.args.get('time_of_day', 'day')
    
    optimizer.update_weights(weather=weather, time_of_day=time_of_day)
    result, success = optimizer.solve(start_node, end_node)
    
    if success:
        return jsonify({"success": True, "result": result})
    else:
        return jsonify({"success": False, "compensation_plan": result})

@app.route('/api/demo/scenario/<int:scenario_id>', methods=['POST'])
def load_demo_scenario(scenario_id):
    scenarios = {
        1: {"weather": "sunny", "time_of_day": "lunch_rush", "description": "午高峰配送"},
        2: {"weather": "rainy", "time_of_day": "day", "description": "雨天配送"},
        3: {"weather": "sunny", "time_of_day": "night", "description": "夜间配送"},
    }
    
    if scenario_id not in scenarios:
        return jsonify({"error": "Scenario not found"}), 404
    
    scenario = scenarios[scenario_id]
    optimizer.update_weights(weather=scenario["weather"], time_of_day=scenario["time_of_day"])
    
    return jsonify({
        "scenario_id": scenario_id,
        "description": scenario["description"],
        "current_weights": optimizer.weights
    })

@app.route('/api/optimize/nsga2', methods=['POST'])
def optimize_with_nsga2():
    data = request.get_json()
    start_node = data.get('start_node')
    end_node = data.get('end_node')
    
    weights = {
        'time': data.get('weight_time', 1.0),
        'compliance': data.get('weight_compliance', 1.0),
        'cost': data.get('weight_cost', 0.5)
    }
    
    result, success = advanced_optimizer.solve(start_node, end_node, method='nsga2')
    
    if success:
        return jsonify(result)
    else:
        return jsonify(result), 206

@app.route('/api/optimize/qlearning', methods=['POST'])
def optimize_with_qlearning():
    data = request.get_json()
    start_node = data.get('start_node')
    end_node = data.get('end_node')
    n_episodes = data.get('n_episodes', 50)
    
    advanced_optimizer.train_q_learning(start_node, end_node, n_episodes=n_episodes)
    
    result, success = advanced_optimizer.solve(start_node, end_node, method='q_learning')
    
    if success:
        return jsonify(result)
    else:
        return jsonify(result), 206

@app.route('/api/optimize/compare', methods=['POST'])
def compare_optimizers():
    data = request.get_json()
    start_node = data.get('start_node')
    end_node = data.get('end_node')
    
    baseline_result, baseline_success = optimizer.solve(start_node, end_node)
    nsga2_result, nsga2_success = advanced_optimizer.solve(start_node, end_node, method='nsga2')
    
    advanced_optimizer.train_q_learning(start_node, end_node, n_episodes=30)
    ql_result, ql_success = advanced_optimizer.solve(start_node, end_node, method='q_learning')
    
    return jsonify({
        "start_node": start_node,
        "end_node": end_node,
        "baseline": {
            "success": baseline_success,
            "path": baseline_result.get('path', []),
            "compliance_score": baseline_result.get('compliance_score', 0),
            "eta": baseline_result.get('eta', 0)
        },
        "nsga2": {
            "success": nsga2_success,
            "path": nsga2_result.get('path', []),
            "compliance_score": nsga2_result.get('compliance_score', 0),
            "eta": nsga2_result.get('eta', 0)
        },
        "q_learning": {
            "success": ql_success,
            "path": ql_result.get('path', []),
            "compliance_score": ql_result.get('compliance_score', 0),
            "eta": ql_result.get('eta', 0)
        }
    })

@app.route('/api/qtable', methods=['GET'])
def get_q_table():
    return jsonify({
        "q_table": advanced_optimizer.q_table,
        "size": len(advanced_optimizer.q_table)
    })

@app.route('/api/qtable/train', methods=['POST'])
def train_q_learning():
    data = request.get_json()
    start_node = data.get('start_node', 'A')
    end_node = data.get('end_node', 'E')
    n_episodes = data.get('n_episodes', 100)
    
    advanced_optimizer.train_q_learning(start_node, end_node, n_episodes=n_episodes)
    
    return jsonify({
        "message": f"Q-Learning trained for {n_episodes} episodes",
        "q_table_size": len(advanced_optimizer.q_table)
    })

@app.route('/api/decisions', methods=['GET'])
def get_decisions():
    limit = int(request.args.get('limit', 100))
    logs = decision_logger.get_recent_logs(limit)
    return jsonify({
        "decisions": [log.to_dict() for log in logs],
        "total": len(logs)
    })

@app.route('/api/decisions/statistics', methods=['GET'])
def get_decision_statistics():
    return jsonify(decision_logger.get_statistics())

@app.route('/api/decisions/<decision_id>', methods=['GET'])
def get_decision(decision_id):
    logs = decision_logger.get_recent_logs(1000)
    for log in logs:
        if log.decision_id == decision_id:
            return jsonify(log.to_dict())
    return jsonify({"error": "Decision not found"}), 404

@app.route('/api/llm/handle_exception', methods=['POST'])
def handle_exception_api():
    data = request.get_json()
    order_id = data.get('order_id', 'unknown')
    start_node = data.get('start_node', 'A')
    end_node = data.get('end_node', 'E')
    reason = data.get('reason', 'Unknown exception')
    available_strategies = data.get('available_strategies', None)
    context = data.get('context', {})
    
    result = llm_exception_handler.handle_exception(
        order_id=order_id,
        start_node=start_node,
        end_node=end_node,
        reason=reason,
        available_strategies=available_strategies,
        context=context
    )
    
    return jsonify(result)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)