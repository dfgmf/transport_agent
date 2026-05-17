import random
import numpy as np
from typing import List, Tuple, Dict, Callable, Any

class RoadEdge:
    def __init__(self, u, v, length, speed_limit=30, reverse_allowed=False, oneway=True):
        self.u = u
        self.v = v
        self.length = length
        self.speed_limit = speed_limit
        self.reverse_allowed = reverse_allowed
        self.oneway = oneway
    
    def get_travel_time(self):
        return (self.length / self.speed_limit) * 3.6

class Individual:
    def __init__(self, genes: List, objectives: List[float] = None):
        self.genes = genes
        self.objectives = objectives if objectives else []
        self.rank = 0
        self.crowding_distance = 0.0
    
    def dominates(self, other: 'Individual') -> bool:
        better_in_all = True
        strictly_better = False
        for f1, f2 in zip(self.objectives, other.objectives):
            if f1 > f2:
                better_in_all = False
                break
            elif f1 < f2:
                strictly_better = True
        return better_in_all and strictly_better

class NSGAII:
    def __init__(self, 
                 pop_size: int = 100,
                 n_generations: int = 50,
                 crossover_rate: float = 0.9,
                 mutation_rate: float = 0.1,
                 seed: int = None):
        self.pop_size = pop_size
        self.n_generations = n_generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        if seed:
            random.seed(seed)
            np.random.seed(seed)
    
    def fast_non_dominated_sort(self, population: List[Individual]) -> List[List[Individual]]:
        fronts = [[]]
        domination_count = [0] * len(population)
        dominated_set = [[] for _ in range(len(population))]
        
        for p in range(len(population)):
            for q in range(len(population)):
                if p == q:
                    continue
                if population[p].dominates(population[q]):
                    dominated_set[p].append(q)
                    domination_count[q] += 1
                elif population[q].dominates(population[p]):
                    dominated_set[q].append(p)
                    domination_count[p] += 1
            
            if domination_count[p] == 0:
                population[p].rank = 0
                fronts[0].append(population[p])
        
        i = 0
        while i < len(fronts) and fronts[i]:
            next_front = []
            for p in fronts[i]:
                p_idx = population.index(p)
                for q in dominated_set[p_idx]:
                    domination_count[q] -= 1
                    if domination_count[q] == 0:
                        population[q].rank = i + 1
                        next_front.append(population[q])
            i += 1
            if next_front:
                fronts.append(next_front)
        
        return [f for f in fronts if f]
    
    def calculate_crowding_distance(self, front: List[Individual]):
        if len(front) <= 2:
            for ind in front:
                ind.crowding_distance = float('inf')
            return
        
        n_objectives = len(front[0].objectives)
        
        for ind in front:
            ind.crowding_distance = 0.0
        
        for m in range(n_objectives):
            front.sort(key=lambda x: x.objectives[m])
            
            front[0].crowding_distance = front[-1].crowding_distance = float('inf')
            
            f_range = front[-1].objectives[m] - front[0].objectives[m]
            if f_range == 0:
                f_range = 1.0
            
            for i in range(1, len(front) - 1):
                front[i].crowding_distance += (front[i + 1].objectives[m] - front[i - 1].objectives[m]) / f_range
    
    def crowding_operator(self, a: Individual, b: Individual) -> int:
        if a.rank < b.rank:
            return -1
        elif a.rank > b.rank:
            return 1
        elif a.crowding_distance > b.crowding_distance:
            return -1
        elif a.crowding_distance < b.crowding_distance:
            return 1
        return 0
    
    def tournament_selection(self, population: List[Individual], k: int = 2) -> Individual:
        candidates = random.sample(population, k)
        candidates.sort(key=lambda x: (x.rank, -x.crowding_distance))
        return candidates[0]
    
    def crossover(self, parent1: Individual, parent2: Individual) -> Tuple[Individual, Individual]:
        if random.random() > self.crossover_rate:
            return parent1, parent2
        
        genes1, genes2 = parent1.genes[:], parent2.genes[:]
        n = len(genes1)
        
        if n > 1:
            pt1, pt2 = sorted(random.sample(range(n), 2))
            genes1[pt1:pt2], genes2[pt1:pt2] = genes2[pt1:pt2], genes1[pt1:pt2]
        
        return Individual(genes1), Individual(genes2)
    
    def mutate(self, individual: Individual, gene_range: Tuple, mutate_func: Callable = None) -> Individual:
        genes = individual.genes[:]
        
        for i in range(len(genes)):
            if random.random() < self.mutation_rate:
                if mutate_func:
                    genes[i] = mutate_func(genes[i], gene_range)
                else:
                    if isinstance(gene_range[0], int):
                        genes[i] = random.randint(gene_range[0], gene_range[1])
                    else:
                        genes[i] = random.uniform(gene_range[0], gene_range[1])
        
        return Individual(genes)
    
    def evolve(self, 
               evaluate_func: Callable[[List], List[float]],
               initialize_func: Callable[[], List[Individual]],
               gene_range: Tuple,
               mutate_func: Callable = None) -> List[Individual]:
        
        population = initialize_func()
        
        for ind in population:
            ind.objectives = evaluate_func(ind.genes)
        
        for gen in range(self.n_generations):
            offspring = []
            
            while len(offspring) < self.pop_size:
                parent1 = self.tournament_selection(population)
                parent2 = self.tournament_selection(population)
                
                child1, child2 = self.crossover(parent1, parent2)
                
                child1 = self.mutate(child1, gene_range, mutate_func)
                child2 = self.mutate(child2, gene_range, mutate_func)
                
                child1.objectives = evaluate_func(child1.genes)
                child2.objectives = evaluate_func(child2.genes)
                
                offspring.extend([child1, child2])
            
            population.extend(offspring[:self.pop_size])
            
            fronts = self.fast_non_dominated_sort(population)
            
            new_population = []
            for front in fronts:
                self.calculate_crowding_distance(front)
                new_population.extend(front)
                if len(new_population) >= self.pop_size:
                    break
            
            population = new_population[:self.pop_size]
        
        final_fronts = self.fast_non_dominated_sort(population)
        self.calculate_crowding_distance(final_fronts[0])
        
        final_fronts[0].sort(key=lambda x: x.crowding_distance, reverse=True)
        
        return final_fronts[0]
    
    def solve(self,
              objectives: List[Callable],
              constraints: List[Callable] = None,
              gene_range: Tuple = (0, 1),
              n_genes: int = 10,
              mutate_func: Callable = None) -> List[Individual]:
        
        def initialize():
            return [Individual([random.uniform(gene_range[0], gene_range[1]) for _ in range(n_genes)]) 
                    for _ in range(self.pop_size)]
        
        def evaluate(genes):
            obj_values = [obj(genes) for obj in objectives]
            
            if constraints:
                penalty = 0
                for cons in constraints:
                    violation = cons(genes)
                    if violation > 0:
                        penalty += violation * 1000
                obj_values = [o + penalty for o in obj_values]
            
            return obj_values
        
        return self.evolve(evaluate, initialize, gene_range, mutate_func)


class MultiObjectiveOptimizer:
    def __init__(self, network):
        self.network = network
        self.nsga2 = NSGAII(pop_size=50, n_generations=30, seed=42)
        self.q_table = {}
        self.gamma = 0.9
        self.alpha = 0.1
        self.epsilon = 0.1
    
    def _get_edges(self):
        edges = []
        for edge_key, edge in self.network.edges.items():
            if isinstance(edge, RoadEdge):
                edges.append(edge)
            else:
                u, v = edge_key
                edges.append(RoadEdge(u, v, edge.get('length', 100) if isinstance(edge, dict) else 100,
                                    edge.get('speed_limit', 30) if isinstance(edge, dict) else 30,
                                    edge.get('reverse_allowed', False) if isinstance(edge, dict) else False,
                                    edge.get('oneway', True) if isinstance(edge, dict) else True))
        return edges
    
    def _get_node_coords(self, node_id):
        if node_id in self.network.nodes:
            node = self.network.nodes[node_id]
            return {"lat": node.lat, "lng": node.lng}
        return {"lat": 0, "lng": 0}
    
    def evaluate_time_objective(self, path: List[str]) -> float:
        if not path or len(path) < 2:
            return 1000
        
        total_time = 0
        for i in range(len(path) - 1):
            edge = self._find_edge(path[i], path[i + 1])
            if edge:
                travel_time = edge.length / edge.speed_limit * 3.6
                total_time += travel_time
            else:
                return 1000
        
        return total_time
    
    def evaluate_compliance_objective(self, path: List[str]) -> float:
        if not path:
            return 0
        
        violations = 0
        for i in range(len(path) - 1):
            edge = self._find_edge(path[i], path[i + 1])
            if edge:
                if not edge.reverse_allowed and edge.oneway:
                    violations += 30
        
        return max(0, 100 - violations)
    
    def evaluate_cost_objective(self, path: List[str]) -> float:
        if not path:
            return 1000
        
        edge_count = len(path) - 1
        return edge_count * 2.0
    
    def evaluate_weighted_sum(self, path: List[str], weights: Dict[str, float]) -> float:
        time_norm = self.evaluate_time_objective(path) / 300
        compliance = self.evaluate_compliance_objective(path) / 100
        cost = self.evaluate_cost_objective(path) / 20
        
        return (weights.get('time', 1.0) * time_norm + 
                weights.get('compliance', 1.0) * compliance + 
                weights.get('cost', 0.5) * cost)
    
    def _find_edge(self, u, v):
        edge_key = (u, v)
        if edge_key in self.network.edges:
            edge = self.network.edges[edge_key]
            if isinstance(edge, RoadEdge):
                return edge
            else:
                return RoadEdge(u, v, edge.get('length', 100) if isinstance(edge, dict) else 100,
                              edge.get('speed_limit', 30) if isinstance(edge, dict) else 30,
                              edge.get('reverse_allowed', False) if isinstance(edge, dict) else False,
                              edge.get('oneway', True) if isinstance(edge, dict) else True)
        return None
    
    def _get_state(self, node: str) -> str:
        return node
    
    def _get_q_values(self, state: str) -> Dict[str, float]:
        if state not in self.q_table:
            neighbors = []
            edges = self._get_edges()
            for edge in edges:
                if edge.u == state:
                    neighbors.append(edge.v)
                if edge.reverse_allowed and edge.v == state:
                    neighbors.append(edge.u)
            
            self.q_table[state] = {action: 0.0 for action in neighbors}
        return self.q_table[state]
    
    def choose_action(self, state: str, available_actions: List[str]) -> str:
        if random.random() < self.epsilon:
            return random.choice(available_actions)
        
        q_values = self._get_q_values(state)
        
        valid_actions = [a for a in available_actions if a in q_values]
        if not valid_actions:
            return random.choice(available_actions)
        
        max_q = max(q_values[a] for a in valid_actions)
        best_actions = [a for a in valid_actions if q_values[a] == max_q]
        
        return random.choice(best_actions)
    
    def update_q_value(self, state: str, action: str, reward: float, next_state: str):
        if state not in self.q_table:
            self._get_q_values(state)
        if next_state not in self.q_table:
            self._get_q_values(next_state)
        
        current_q = self.q_table[state].get(action, 0.0)
        
        next_q_values = list(self.q_table[next_state].values())
        max_next_q = max(next_q_values) if next_q_values else 0.0
        
        new_q = current_q + self.alpha * (reward + self.gamma * max_next_q - current_q)
        self.q_table[state][action] = new_q
    
    def get_reward(self, path: List[str], target: str) -> float:
        if not path:
            return -100
        
        if path[-1] == target:
            return 100
        
        last_node = path[-1]
        edge = self._find_edge(last_node, target)
        
        if edge:
            return 10 - edge.length / 100
        else:
            return -5
    
    def train_q_learning(self, start: str, target: str, n_episodes: int = 100):
        for episode in range(n_episodes):
            state = start
            path = [state]
            
            while state != target and len(path) < 20:
                available = []
                edges = self._get_edges()
                for edge in edges:
                    if edge.u == state:
                        available.append(edge.v)
                    if edge.reverse_allowed and edge.v == state:
                        available.append(edge.u)
                
                if not available:
                    break
                
                action = self.choose_action(state, available)
                next_state = action
                
                path.append(next_state)
                
                reward = self.get_reward(path, target)
                self.update_q_value(state, action, reward, next_state)
                
                state = next_state
    
    def solve_with_nsga2(self, start: str, end: str, weights: Dict[str, float]) -> Tuple[List[str], float]:
        all_paths = self._find_all_paths(start, end, max_length=6)
        
        if not all_paths:
            return [], 0
        
        objectives = [
            lambda p: self.evaluate_time_objective(p),
            lambda p: -self.evaluate_compliance_objective(p),
            lambda p: self.evaluate_cost_objective(p)
        ]
        
        def path_to_genes(path):
            node_to_idx = {node: i for i, node in enumerate(self.network.nodes.keys())}
            return [node_to_idx.get(n, 0) for n in path]
        
        def genes_to_path(genes):
            node_ids = list(self.network.nodes.keys())
            path = [node_ids[int(g) % len(node_ids)] for g in genes]
            valid_path = [start]
            for node in path:
                if node not in valid_path:
                    valid_path.append(node)
                    if node == end:
                        break
            return valid_path
        
        pareto_front = self.nsga2.solve(
            objectives=objectives,
            gene_range=(0, len(self.network.nodes) - 1),
            n_genes=len(all_paths[0]) if all_paths else 5,
            mutate_func=lambda g, r: int(g + random.choice([-1, 0, 1])) % (r[1] - r[0] + 1) + r[0]
        )
        
        if not pareto_front:
            best_path = min(all_paths, key=lambda p: self.evaluate_weighted_sum(p, weights))
            return best_path, self.evaluate_compliance_objective(best_path)
        
        best_individual = pareto_front[0]
        result_path = genes_to_path(best_individual.genes)
        
        return result_path, -best_individual.objectives[1]
    
    def _find_all_paths(self, start: str, end: str, max_length: int = 6) -> List[List[str]]:
        paths = []
        edges = self._get_edges()
        
        def dfs(current: str, path: List[str], visited: set):
            if len(path) > max_length:
                return
            if current == end:
                paths.append(path[:])
                return
            
            for edge in edges:
                if edge.u == current and edge.v not in visited:
                    visited.add(edge.v)
                    path.append(edge.v)
                    dfs(edge.v, path, visited)
                    path.pop()
                    visited.remove(edge.v)
                
                if edge.reverse_allowed and edge.v == current and edge.u not in visited:
                    visited.add(edge.u)
                    path.append(edge.u)
                    dfs(edge.u, path, visited)
                    path.pop()
                    visited.remove(edge.u)
        
        visited = {start}
        dfs(start, [start], visited)
        
        return paths if paths else [[start, end]]
    
    def solve(self, start: str, end: str, method: str = 'hybrid') -> Tuple[Dict, bool]:
        if method == 'nsga2':
            path, score = self.solve_with_nsga2(start, end, {'time': 1.0, 'compliance': 1.0, 'cost': 0.5})
            if not path:
                return {'path': path, 'compliance_score': 0}, False
            return {
                'path': path,
                'path_coords': [self._get_node_coords(n) for n in path],
                'eta': self.evaluate_time_objective(path),
                'total_length': sum(self._find_edge(path[i], path[i+1]).length for i in range(len(path)-1)) if len(path) > 1 else 0,
                'compliance_score': score
            }, True
        
        elif method == 'q_learning':
            self.train_q_learning(start, end, n_episodes=50)
            
            state = start
            path = [start]
            
            while state != end and len(path) < 20:
                q_values = self._get_q_values(state)
                if not q_values:
                    break
                
                available = []
                edges = self._get_edges()
                for edge in edges:
                    if edge.u == state:
                        available.append(edge.v)
                
                valid_actions = [a for a in q_values.keys() if a in available]
                if not valid_actions:
                    break
                
                action = max(valid_actions, key=lambda a: q_values.get(a, 0))
                path.append(action)
                state = action
            
            return {
                'path': path,
                'path_coords': [self._get_node_coords(n) for n in path],
                'eta': self.evaluate_time_objective(path),
                'total_length': sum(self._find_edge(path[i], path[i+1]).length for i in range(len(path)-1)) if len(path) > 1 else 0,
                'compliance_score': self.evaluate_compliance_objective(path)
            }, len(path) > 1 and path[-1] == end
        
        else:
            all_paths = self._find_all_paths(start, end)
            
            if not all_paths:
                return {'path': [start, end], 'compliance_score': 0}, False
            
            compliant_paths = [p for p in all_paths if self.evaluate_compliance_objective(p) >= 60]
            
            if not compliant_paths:
                return {
                    'path': all_paths[0],
                    'compliance_score': self.evaluate_compliance_objective(all_paths[0])
                }, False
            
            best_path = min(compliant_paths, key=lambda p: self.evaluate_weighted_sum(p, {'time': 1.0, 'compliance': 1.0, 'cost': 0.5}))
            
            return {
                'path': best_path,
                'path_coords': [self._get_node_coords(n) for n in best_path],
                'eta': self.evaluate_time_objective(best_path),
                'total_length': sum(self._find_edge(best_path[i], best_path[i+1]).length for i in range(len(best_path)-1)) if len(best_path) > 1 else 0,
                'compliance_score': self.evaluate_compliance_objective(best_path)
            }, True


class ExperienceReplay:
    def __init__(self, capacity: int = 10000):
        self.memory = []
        self.capacity = capacity
    
    def store(self, state, action, reward, next_state, done: bool = False):
        experience = (state, action, reward, next_state, done)
        self.memory.append(experience)
        
        if len(self.memory) > self.capacity:
            self.memory.pop(0)
    
    def sample(self, batch_size: int):
        if len(self.memory) < batch_size:
            return []
        return random.sample(self.memory, batch_size)
    
    def clear(self):
        self.memory = []
    
    def size(self) -> int:
        return len(self.memory)


class QLearningAgent:
    def __init__(self, state_space: List, action_space: List, learning_rate: float = 0.1, 
                 discount_factor: float = 0.95, epsilon: float = 1.0, epsilon_decay: float = 0.995,
                 epsilon_min: float = 0.01):
        self.state_space = state_space
        self.action_space = action_space
        self.lr = learning_rate
        self.gamma = discount_factor
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min
        
        self.q_table = {}
        self.experience_replay = ExperienceReplay()
    
    def get_state_key(self, state) -> str:
        if isinstance(state, (list, tuple)):
            return tuple(sorted(state.items())) if isinstance(state, dict) else str(state)
        return str(state)
    
    def get_q_values(self, state) -> Dict:
        state_key = self.get_state_key(state)
        if state_key not in self.q_table:
            self.q_table[state_key] = {a: 0.0 for a in self.action_space}
        return self.q_table[state_key]
    
    def choose_action(self, state, training: bool = True) -> str:
        if training and random.random() < self.epsilon:
            return random.choice(self.action_space)
        
        q_values = self.get_q_values(state)
        
        if not q_values:
            return random.choice(self.action_space)
        
        max_q = max(q_values.values())
        best_actions = [a for a, q in q_values.items() if q == max_q]
        
        return random.choice(best_actions)
    
    def learn(self, state, action, reward, next_state, done: bool = False):
        state_key = self.get_state_key(state)
        next_state_key = self.get_state_key(next_state)
        
        if state_key not in self.q_table:
            self.q_table[state_key] = {a: 0.0 for a in self.action_space}
        if next_state_key not in self.q_table:
            self.q_table[next_state_key] = {a: 0.0 for a in self.action_space}
        
        current_q = self.q_table[state_key].get(action, 0.0)
        
        if done:
            target_q = reward
        else:
            target_q = reward + self.gamma * max(self.q_table[next_state_key].values())
        
        self.q_table[state_key][action] = current_q + self.lr * (target_q - current_q)
        
        self.experience_replay.store(state, action, reward, next_state, done)
    
    def replay(self, batch_size: int = 32):
        experiences = self.experience_replay.sample(batch_size)
        
        for state, action, reward, next_state, done in experiences:
            self.learn(state, action, reward, next_state, done)
    
    def decay_epsilon(self):
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
    
    def train(self, env, n_episodes: int = 1000, batch_size: int = 32):
        rewards_history = []
        
        for episode in range(n_episodes):
            state = env.reset()
            total_reward = 0
            done = False
            
            while not done:
                action = self.choose_action(state)
                next_state, reward, done, info = env.step(action)
                
                self.learn(state, action, reward, next_state, done)
                
                state = next_state
                total_reward += reward
            
            if episode % batch_size == 0:
                self.replay(batch_size)
            
            self.decay_epsilon()
            
            rewards_history.append(total_reward)
            
            if episode % 100 == 0:
                avg_reward = sum(rewards_history[-100:]) / min(100, len(rewards_history))
                print(f"Episode {episode}: Avg Reward (last 100): {avg_reward:.2f}, Epsilon: {self.epsilon:.4f}")
        
        return rewards_history