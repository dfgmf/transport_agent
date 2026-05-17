<template>
  <div class="decision-panel">
    <el-card class="stats-card">
      <template #header>
        <div class="card-header">
          <span>决策统计</span>
          <el-button type="primary" size="small" @click="refreshData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">{{ statistics.total_decisions }}</div>
            <div class="stat-label">总决策数</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">{{ statistics.llm_usage_rate.toFixed(1) }}%</div>
            <div class="stat-label">LLM使用率</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">{{ statistics.success_rate.toFixed(1) }}%</div>
            <div class="stat-label">成功率</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">{{ statistics.avg_execution_time.toFixed(0) }}ms</div>
            <div class="stat-label">平均执行时间</div>
          </div>
        </el-col>
      </el-row>
      <el-divider />
      <div class="type-stats">
        <h4>决策类型分布</h4>
        <div class="type-list">
          <div v-for="(count, type) in statistics.by_type" :key="type" class="type-item">
            <span class="type-name">{{ getTypeName(type) }}</span>
            <el-progress :percentage="getTypePercentage(count)" :color="getTypeColor(type)" />
            <span class="type-count">{{ count }}</span>
          </div>
        </div>
      </div>
    </el-card>

    <el-card class="logs-card">
      <template #header>
        <div class="card-header">
          <span>决策日志</span>
          <div class="header-actions">
            <el-select v-model="filterType" placeholder="筛选类型" size="small" clearable @change="refreshData">
              <el-option label="全部" value="" />
              <el-option label="路径优化" value="path_optimization" />
              <el-option label="骑手分配" value="rider_assignment" />
              <el-option label="异常处理" value="exception_handling" />
              <el-option label="补偿方案" value="compensation" />
              <el-option label="路线重算" value="route_recalculation" />
            </el-select>
            <el-button type="danger" size="small" @click="clearLogs">
              <el-icon><Delete /></el-icon>
              清空
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table :data="decisions" style="width: 100%" height="400" stripe>
        <el-table-column prop="log_id" label="日志ID" width="180" />
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.timestamp) }}
          </template>
        </el-table-column>
        <el-table-column prop="decision_type" label="类型" width="120">
          <template #default="{ row }">
            <el-tag :type="getTypeTagType(row.decision_type)">
              {{ getTypeName(row.decision_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="order_id" label="订单ID" width="120" />
        <el-table-column prop="rider_id" label="骑手ID" width="100" />
        <el-table-column prop="llm_used" label="LLM" width="80">
          <template #default="{ row }">
            <el-tag :type="row.llm_used ? 'success' : 'info'" size="small">
              {{ row.llm_used ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="success" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.success ? 'success' : 'danger'" size="small">
              {{ row.success ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="confidence" label="置信度" width="100">
          <template #default="{ row }">
            {{ row.confidence ? (row.confidence * 100).toFixed(0) + '%' : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="execution_time_ms" label="耗时(ms)" width="100" />
        <el-table-column prop="strategy" label="策略" width="150" />
        <el-table-column label="详情" width="100">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="showDetail(row)">
              查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="detailDialogVisible" title="决策详情" width="700px">
      <div v-if="currentDecision" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="日志ID">{{ currentDecision.log_id }}</el-descriptions-item>
          <el-descriptions-item label="时间">{{ formatTime(currentDecision.timestamp) }}</el-descriptions-item>
          <el-descriptions-item label="决策类型">{{ getTypeName(currentDecision.decision_type) }}</el-descriptions-item>
          <el-descriptions-item label="订单ID">{{ currentDecision.order_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="骑手ID">{{ currentDecision.rider_id || '-' }}</el-descriptions-item>
          <el-descriptions-item label="使用LLM">{{ currentDecision.llm_used ? '是' : '否' }}</el-descriptions-item>
          <el-descriptions-item label="执行状态">
            <el-tag :type="currentDecision.success ? 'success' : 'danger'">
              {{ currentDecision.success ? '成功' : '失败' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="置信度">
            {{ currentDecision.confidence ? (currentDecision.confidence * 100).toFixed(0) + '%' : '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="执行时间">{{ currentDecision.execution_time_ms }}ms</el-descriptions-item>
          <el-descriptions-item label="策略">{{ currentDecision.strategy || '-' }}</el-descriptions-item>
        </el-descriptions>
        
        <el-divider />
        <h4>输入数据</h4>
        <pre class="json-display">{{ JSON.stringify(currentDecision.input_data, null, 2) }}</pre>
        
        <el-divider />
        <h4>输出数据</h4>
        <pre class="json-display">{{ JSON.stringify(currentDecision.output_data, null, 2) }}</pre>
        
        <el-divider v-if="currentDecision.llm_response" />
        <h4 v-if="currentDecision.llm_response">LLM响应</h4>
        <pre v-if="currentDecision.llm_response" class="json-display">{{ currentDecision.llm_response }}</pre>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Delete } from '@element-plus/icons-vue'

const decisions = ref([])
const statistics = ref({
  total_decisions: 0,
  llm_usage_rate: 0,
  success_rate: 0,
  avg_execution_time: 0,
  by_type: {},
  recent_24h: 0
})
const filterType = ref('')
const detailDialogVisible = ref(false)
const currentDecision = ref(null)

const refreshData = async () => {
  try {
    const [decisionsRes, statsRes] = await Promise.all([
      fetch(`/api/decisions?limit=100&decision_type=${filterType.value}`),
      fetch('/api/decisions/statistics')
    ])
    
    const decisionsData = await decisionsRes.json()
    const statsData = await statsRes.json()
    
    decisions.value = decisionsData.decisions
    statistics.value = statsData
  } catch (error) {
    console.error('Failed to refresh decision data:', error)
  }
}

const clearLogs = async () => {
  try {
    await ElMessageBox.confirm('确定要清空所有决策日志吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await fetch('/api/decisions/clear', { method: 'POST' })
    await refreshData()
    ElMessage.success('日志已清空')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to clear logs:', error)
    }
  }
}

const showDetail = (decision) => {
  currentDecision.value = decision
  detailDialogVisible.value = true
}

const formatTime = (timestamp) => {
  return new Date(timestamp).toLocaleString('zh-CN')
}

const getTypeName = (type) => {
  const names = {
    'path_optimization': '路径优化',
    'rider_assignment': '骑手分配',
    'exception_handling': '异常处理',
    'compensation': '补偿方案',
    'route_recalculation': '路线重算'
  }
  return names[type] || type
}

const getTypeTagType = (type) => {
  const types = {
    'path_optimization': 'primary',
    'rider_assignment': 'success',
    'exception_handling': 'warning',
    'compensation': 'danger',
    'route_recalculation': 'info'
  }
  return types[type] || ''
}

const getTypeColor = (type) => {
  const colors = {
    'path_optimization': '#409EFF',
    'rider_assignment': '#67C23A',
    'exception_handling': '#E6A23C',
    'compensation': '#F56C6C',
    'route_recalculation': '#909399'
  }
  return colors[type] || '#409EFF'
}

const getTypePercentage = (count) => {
  if (statistics.value.total_decisions === 0) return 0
  return (count / statistics.value.total_decisions * 100).toFixed(0)
}

onMounted(() => {
  refreshData()
})
</script>

<style scoped>
.decision-panel {
  padding: 20px;
}

.stats-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.stat-item {
  text-align: center;
  padding: 10px;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #409EFF;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

.type-stats {
  margin-top: 10px;
}

.type-stats h4 {
  margin-bottom: 15px;
  color: #303133;
}

.type-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.type-item {
  display: flex;
  align-items: center;
  gap: 15px;
}

.type-name {
  width: 100px;
  font-size: 14px;
}

.type-item .el-progress {
  flex: 1;
}

.type-count {
  width: 50px;
  text-align: right;
  font-weight: bold;
}

.logs-card {
  margin-bottom: 20px;
}

.detail-content {
  max-height: 600px;
  overflow-y: auto;
}

.detail-content h4 {
  margin: 15px 0 10px;
  color: #303133;
}

.json-display {
  background: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
  font-size: 12px;
  max-height: 200px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
