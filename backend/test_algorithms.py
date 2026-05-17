from multi_objective_optimizer import NSGAII, MultiObjectiveOptimizer, QLearningAgent, ExperienceReplay
import random

print("=" * 60)
print("核心算法测试")
print("=" * 60)

print("\n1. 测试 NSGA-II 多目标优化算法")
print("-" * 40)

def time_objective(path):
    return len(path) * 10 + random.uniform(0, 5)

def cost_objective(path):
    return len(path) * 5 + random.uniform(0, 3)

def compliance_objective(path):
    return 100 - len(path) * 15 + random.uniform(-5, 5)

def initialize_population():
    return [Individual([random.randint(0, 10) for _ in range(5)]) for _ in range(20)]

nsga2 = NSGAII(pop_size=20, n_generations=10, seed=42)

objectives = [time_objective, cost_objective, compliance_objective]

pareto_front = nsga2.solve(
    objectives=objectives,
    gene_range=(0, 10),
    n_genes=5
)

print(f"找到 {len(pareto_front)} 个帕累托最优解")
for i, ind in enumerate(pareto_front[:3]):
    print(f"  解 {i+1}: 基因={ind.genes}, 目标值={[f'{o:.2f}' for o in ind.objectives]}")

print("\n2. 测试 Q-Learning Agent")
print("-" * 40)

state_space = ['A', 'B', 'C', 'D', 'E']
action_space = ['up', 'down', 'left', 'right']

q_agent = QLearningAgent(
    state_space=state_space,
    action_space=action_space,
    learning_rate=0.1,
    discount_factor=0.95,
    epsilon=1.0,
    epsilon_decay=0.99,
    epsilon_min=0.01
)

print(f"初始epsilon: {q_agent.epsilon:.4f}")

for episode in range(100):
    state = random.choice(state_space)
    action = q_agent.choose_action(state, training=True)
    reward = random.uniform(-10, 10)
    next_state = random.choice(state_space)
    q_agent.learn(state, action, reward, next_state)
    
    if episode % 20 == 0:
        q_agent.decay_epsilon()

print(f"训练后epsilon: {q_agent.epsilon:.4f}")
print(f"Q表大小: {len(q_agent.q_table)}")

print("\n3. 测试 ExperienceReplay")
print("-" * 40)

replay = ExperienceReplay(capacity=100)

for i in range(50):
    state = f"state_{i % 10}"
    action = f"action_{i % 4}"
    reward = random.uniform(-10, 10)
    next_state = f"state_{(i+1) % 10}"
    replay.store(state, action, reward, next_state)

print(f"经验池大小: {replay.size()}")

batch = replay.sample(10)
print(f"采样batch大小: {len(batch)}")

print("\n4. 测试 MultiObjectiveOptimizer (集成)")
print("-" * 40)

from app_flask import RoadNetwork, AdvancedOptimizer

network = RoadNetwork.generate_simulation_network()
optimizer = AdvancedOptimizer(network)

node_ids = [node.node_id for node in network.nodes.values()]
print(f"路网节点: {node_ids}")
print(f"路网边数: {len(network.edges)}")

result, success = optimizer.solve('A', 'E', method='hybrid')
print(f"\n混合方法求解 A -> E: {'成功' if success else '失败'}")
if success:
    print(f"  路径: {' -> '.join(result['path'])}")
    print(f"  合规评分: {result['compliance_score']:.2f}")
    print(f"  ETA: {result['eta']:.2f} 分钟")

print("\n5. 测试 Q-Learning 路径优化")
print("-" * 40)

optimizer.train_q_learning('A', 'E', n_episodes=20)

result, success = optimizer.solve('A', 'E', method='q_learning')
print(f"Q-Learning 求解 A -> E: {'成功' if success else '失败'}")
if success:
    print(f"  路径: {' -> '.join(result['path'])}")
    print(f"  合规评分: {result['compliance_score']:.2f}")

print(f"\nQ表节点数: {len(optimizer.q_table)}")

print("\n" + "=" * 60)
print("核心算法测试完成!")
print("=" * 60)