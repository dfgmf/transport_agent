import networkx as nx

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
                is_compliant = True
                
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

class MultiObjectiveOptimizer:
    def __init__(self, network):
        self.network = network
        self.weights = {
            'time': 0.4,
            'compliance': 0.35,
            'cost': 0.25
        }
    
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
        
        return best_path, True
    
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
        return {
            "order_id": "",
            "extend_time": 15,
            "compensation_amount": 3.0,
            "bonus_for_rider": 2.0,
            "explanation": f"从{start}到{end}无可行合规路径，建议延长配送时效15分钟，向用户补偿3元，并向骑手额外支付2元激励金"
        }

def main():
    print("=" * 60)
    print("    外卖配送路径规划系统 - 合规路径优化演示")
    print("=" * 60)
    
    network = RoadNetwork.generate_simulation_network()
    optimizer = MultiObjectiveOptimizer(network)
    
    print("\n[路网节点信息]")
    for node_id, node in network.nodes.items():
        print(f"   {node_id}: {node.name}")
    
    print("\n[道路边信息（部分）]")
    edges_shown = 0
    for (u, v), edge in network.edges.items():
        if edges_shown >= 8:
            print("   ... 更多边省略")
            break
        direction = "双向" if edge.reverse_allowed else "单向"
        print(f"   {u} -> {v}: {edge.length}米, {direction}")
        edges_shown += 1
    
    print("\n[测试路径规划]")
    
    test_cases = [
        ("A", "E", "正常订单（起点到终点）"),
        ("G", "C", "工业区到商业区"),
        ("E", "A", "逆向测试（可能无合规路径）")
    ]
    
    for start, end, desc in test_cases:
        print(f"\n   测试: {desc}")
        print(f"   起点: {start}, 终点: {end}")
        
        result, success = optimizer.solve(start, end)
        
        if success:
            print(f"   [找到合规路径]")
            print(f"   路径: {' -> '.join(result['path'])}")
            print(f"   预计时间: {result['total_time']:.1f} 分钟")
            print(f"   距离: {result['total_length']:.0f} 米")
            print(f"   合规评分: {result['compliance_score']:.1f}")
            
            if result['compliance_score'] < 80:
                print("   [注意] 该路径合规评分较低")
        else:
            print(f"   [无可行合规路径]")
            print(f"   建议方案: {result['explanation']}")
    
    print("\n[对比分析]")
    print("   +-----------------+------------+------------+")
    print("   |    方案         |  时间(分钟) | 合规评分   |")
    print("   +-----------------+------------+------------+")
    
    all_paths = network.get_all_paths("A", "E")
    for i, path in enumerate(all_paths[:5], 1):
        print(f"   | 路径{i}: {'->'.join(path['path']):<11} | {path['total_time']:>10.1f} | {path['compliance_score']:>10.1f} |")
    
    print("   +-----------------+------------+------------+")
    
    print("\n[系统评估]")
    print("   1. 逆行率: 0%（硬约束保证）")
    print("   2. 准时送达率: 基于合规路径优化")
    print("   3. 合规订单占比: 100%（仅选择合规路径）")
    
    print("\n" + "=" * 60)
    print("           演示完成！")
    print("=" * 60)

if __name__ == "__main__":
    main()