import networkx as nx
import json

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
    
    def to_dict(self):
        return {
            "u": self.u,
            "v": self.v,
            "length": self.length,
            "speed_limit": self.speed_limit,
            "reverse_allowed": self.reverse_allowed,
            "oneway": self.oneway
        }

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
                if not edge.get('reverse_allowed', False):
                    score -= 30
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
                    if not edge.get('reverse_allowed', False):
                        is_compliant = False
                
                all_paths.append({
                    "path": path,
                    "path_info": path_info,
                    "total_time": total_time,
                    "total_length": total_length,
                    "compliance_score": self._calculate_compliance(path),
                    "is_compliant": is_compliant
                })
        except nx.NetworkXNoPath:
            pass
        
        return all_paths
    
    def get_node_coords(self, node_id):
        if node_id in self.nodes:
            return (self.nodes[node_id].lat, self.nodes[node_id].lng)
        return None
    
    def to_json(self):
        return {
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [edge.to_dict() for edge in self.edges.values()]
        }
    
    @classmethod
    def from_json(cls, data):
        network = cls()
        for node_data in data.get("nodes", []):
            node = RoadNode(
                node_id=node_data["node_id"],
                lat=node_data["lat"],
                lng=node_data["lng"],
                name=node_data.get("name", "")
            )
            network.add_node(node)
        
        for edge_data in data.get("edges", []):
            edge = RoadEdge(
                u=edge_data["u"],
                v=edge_data["v"],
                length=edge_data["length"],
                speed_limit=edge_data.get("speed_limit", 30),
                reverse_allowed=edge_data.get("reverse_allowed", False),
                oneway=edge_data.get("oneway", True)
            )
            network.add_edge(edge)
        
        return network
    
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