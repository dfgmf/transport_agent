
# 外卖配送路径规划系统

一个完整的外卖配送路径规划系统，支持合规路径优化、多目标权衡、LLM智能异常处理和决策日志追踪。

## ✨ 核心功能

### 1. 合规路径优化
- **硬约束：** 严格禁止逆行
- **智能路网：** 使用有向图表示路网，支持单向/双向道路
- **合规评分：** 实时计算路径合规性

### 2. 多目标优化
- **时间目标：** 最小化配送时长
- **安全目标：** 最大化合规性
- **成本目标：** 最小化配送成本
- **动态权重：** 根据天气和时段自动调整优先级
- **NSGA-II算法：** 多目标进化优化
- **Q-Learning：** 强化学习自适应调整

### 3. LLM智能异常处理
- ** Qianwen集成：** 支持通义千问大模型
- **异常检测：** 自动识别配送异常
- **智能决策：** LLM辅助选择最优补偿策略
- **降级策略：** 无LLM时使用规则引擎

### 4. 决策日志系统
- **全链路追踪：** 记录所有决策过程
- **统计分析：** 实时统计LLM使用情况
- **详情查询：** 可查看每个决策的输入输出
- **性能监控：** 记录执行时间和成功率

### 5. 可视化界面
- **SVG地图：** 自定义路网可视化（无外部依赖）
- **骑手监控：** 实时显示骑手位置
- **订单管理：** 完整的订单生命周期管理
- **数据统计：** 可视化的指标展示
- **决策看板：** 专门的决策日志查看界面

## 📦 项目结构

```
transport_Agent/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI主入口
│   │   ├── models/
│   │   │   ├── road_network.py  # 路网模型
│   │   │   └── order.py         # 订单/骑手模型
│   │   ├── services/
│   │   │   ├── multi_objective_optimizer.py  # 多目标优化
│   │   │   ├── llm_exception_handler.py      # LLM异常处理+决策日志
│   │   │   └── experience_replay.py          # 经验回放
│   │   └── routers/
│   │       └── orders.py        # API路由（含决策日志接口）
│   ├── llm_client.py            # Qianwen API客户端
│   ├── requirements.txt
│   └── .env                     # 环境变量配置
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── components/
│   │       ├── MapPanel.vue     # 地图监控
│   │       ├── OrderPanel.vue   # 订单管理
│   │       ├── RiderPanel.vue   # 骑手管理
│   │       ├── StatisticsPanel.vue  # 数据统计
│   │       ├── SimpleMap.vue    # SVG自定义地图
│   │       └── DecisionPanel.vue    # 决策日志看板
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── start_backend.py            # 后端启动脚本
├── demo_scenarios.py           # 演示脚本
└── README.md
```

## 🚀 快速开始

### 前置要求
- Python 3.8+
- Node.js 16+

### 1. 安装后端依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

在 `backend/.env` 文件中配置（可选）：

```env
QIANWEN_API_KEY=your_api_key_here
LLM_MODEL=qwen-turbo
```

### 3. 安装前端依赖

```bash
cd frontend
npm install
```

### 4. 启动后端服务

方式一：使用启动脚本
```bash
python start_backend.py
```

方式二：直接使用uvicorn
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端将在 http://localhost:8000 启动

### 5. 启动前端服务

打开新的终端：

```bash
cd frontend
npm run dev
```

前端将在 http://localhost:5173 启动

## 🎬 运行演示

### 方式一：使用演示脚本

确保后端已启动，然后运行：

```bash
python demo_scenarios.py
```

演示脚本将自动执行以下场景：
1. 午高峰正常配送
2. 雨天配送
3. 多订单并发
4. 夜间配送
5. 备选路线测试

### 方式二：前端手动操作

1. 打开前端界面 http://localhost:5173
2. 在「地图监控」页面创建订单
3. 在「决策日志」页面查看系统决策

## 📋 功能模块说明

### LLM异常处理器 (`llm_exception_handler.py`)

**核心类：**
- `DecisionLogger`: 决策日志管理器
  - `log_decision()`: 记录决策
  - `get_recent_logs()`: 获取最近日志
  - `get_statistics()`: 获取统计数据

- `LLMExceptionHandler`: LLM异常处理器
  - `handle_infeasible()`: 处理无可行路径情况
  - `_llm_handler()`: LLM智能决策
  - `_fallback_handler()`: 降级策略

**决策类型：**
- `path_optimization`: 路径优化
- `rider_assignment`: 骑手分配
- `exception_handling`: 异常处理
- `compensation`: 补偿方案
- `route_recalculation`: 路线重算

### 决策日志API

```
GET    /api/decisions              # 获取决策日志列表
GET    /api/decisions/statistics   # 获取决策统计
POST   /api/decisions/clear        # 清空决策日志
POST   /api/llm/handle-exception   # 手动触发异常处理
```

## 📊 前端页面

### 1. 地图监控
- SVG自定义地图可视化
- 订单创建和路径规划
- 场景快速切换
- 实时骑手位置

### 2. 订单管理
- 订单列表查看
- 订单详情
- 重新优化功能

### 3. 骑手管理
- 骑手信息展示
- 状态监控

### 4. 数据统计
- 关键指标卡片
- 合规评分分布
- 订单状态饼图
- 系统运行指标

### 5. 决策日志 ✨新增
- 决策统计概览
- 决策日志列表
- 按类型筛选
- 决策详情查看
- 输入输出完整记录
- LLM使用情况追踪

## 🔧 技术栈

### 后端
- **框架：** FastAPI
- **路网计算：** NetworkX
- **数据验证：** Pydantic
- **LLM：** 通义千问API
- **算法：** NSGA-II, Q-Learning

### 前端
- **框架：** Vue 3
- **UI组件：** Element Plus
- **地图：** SVG自定义（无外部依赖）
- **构建工具：** Vite

## 📈 性能指标

| 指标 | 当前值 | 目标值 |
|------|--------|--------|
| 逆行率 | 0% | <1% |
| 准时率 | >90% | >95% |
| 响应时间 | <500ms | <500ms |
| 合规订单占比 | 100% | 100% |
| LLM响应时间 | <3s | <2s |

## 🎯 核心算法

### 多目标优化公式

```
Min F(x) = w_t * T(x) + w_c * (-S(x)) + w_cost * C(x)

约束条件：
- x ∉ 逆行路径集合（硬约束）
- 骑手容量约束

权重默认值：
- 晴天/白天：w_t=0.4, w_c=0.35, w_cost=0.25
- 雨天/夜间：w_t=0.3, w_c=0.5, w_cost=0.2
```

### 决策日志结构

```python
DecisionLog {
    log_id: str
    timestamp: str
    decision_type: str
    order_id: Optional[str]
    rider_id: Optional[str]
    input_data: Dict
    output_data: Dict
    llm_used: bool
    llm_response: Optional[str]
    execution_time_ms: float
    success: bool
    confidence: Optional[float]
    strategy: Optional[str]
}
```

## 🔮 扩展方向

1. **真实数据接入**：接入真实的地图API和订单数据
2. **实时交通**：集成实时交通信息
3. **强化学习**：用历史数据训练更好的策略
4. **LLM深度集成**：更复杂的LLM提示工程
5. **多智能体协作**：支持多骑手协同配送
6. **持久化存储**：将决策日志存储到数据库
7. **实时推送**：WebSocket实时推送决策更新

## 📞 开发说明

### 本地开发
- 后端热重载：已启用 `--reload` 模式
- 前端热更新：Vite自动刷新

### 代码规范
- 遵循PEP 8 Python代码规范
- 使用Vue 3 Composition API
- 组件化和模块化设计

### 调试建议
1. 查看决策日志了解系统决策过程
2. 使用 `/docs` 查看API文档
3. 检查后端终端日志

## 📄 许可证

MIT License

