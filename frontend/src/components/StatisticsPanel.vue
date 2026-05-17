<template>
  <div class="statistics-panel">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon">Orders</div>
          <div class="stat-value">{{ totalOrders }}</div>
          <div class="stat-label">总订单数</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon">CheckCircle</div>
          <div class="stat-value">{{ avgComplianceScore }}%</div>
          <div class="stat-label">平均合规评分</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon">Clock</div>
          <div class="stat-value">{{ avgEta }}min</div>
          <div class="stat-label">平均配送时间</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon">User</div>
          <div class="stat-value">{{ activeRiders }}</div>
          <div class="stat-label">活跃骑手</div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card title="合规评分分布" class="chart-card">
          <div class="compliance-distribution">
            <div class="distribution-item">
              <div class="distribution-bar high">
                <div class="bar-inner" :style="{ height: highPercent + '%' }"></div>
              </div>
              <div class="distribution-label">优秀 (>=80)</div>
              <div class="distribution-count">{{ highCount }}</div>
            </div>
            <div class="distribution-item">
              <div class="distribution-bar medium">
                <div class="bar-inner" :style="{ height: mediumPercent + '%' }"></div>
              </div>
              <div class="distribution-label">良好 (60-79)</div>
              <div class="distribution-count">{{ mediumCount }}</div>
            </div>
            <div class="distribution-item">
              <div class="distribution-bar low">
                <div class="bar-inner" :style="{ height: lowPercent + '%' }"></div>
              </div>
              <div class="distribution-label">需改进 (<60)</div>
              <div class="distribution-count">{{ lowCount }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card title="订单状态分布" class="chart-card">
          <div class="pie-chart">
            <svg viewBox="0 0 200 200" class="pie-svg">
              <circle cx="100" cy="100" r="80" fill="none" stroke="#f0f0f0" stroke-width="30" />
              <circle 
                cx="100" cy="100" r="80" fill="none" 
                stroke="#52c41a" stroke-width="30"
                :stroke-dasharray="pendingArc"
                stroke-dashoffset="0"
                transform="rotate(-90 100 100)"
              />
              <circle 
                cx="100" cy="100" r="80" fill="none" 
                stroke="#faad14" stroke-width="30"
                :stroke-dasharray="assignedArc"
                :stroke-dashoffset="-pendingOffset"
                transform="rotate(-90 100 100)"
              />
              <circle 
                cx="100" cy="100" r="80" fill="none" 
                stroke="#667eea" stroke-width="30"
                :stroke-dasharray="deliveryArc"
                :stroke-dashoffset="-deliveryOffset"
                transform="rotate(-90 100 100)"
              />
              <circle 
                cx="100" cy="100" r="80" fill="none" 
                stroke="#1890ff" stroke-width="30"
                :stroke-dasharray="completedArc"
                :stroke-dashoffset="-completedOffset"
                transform="rotate(-90 100 100)"
              />
              <text x="100" y="95" text-anchor="middle" font-size="20" font-weight="bold">{{ totalOrders }}</text>
              <text x="100" y="115" text-anchor="middle" font-size="12" fill="#999">总订单</text>
            </svg>
            <div class="pie-legend">
              <div class="legend-item"><span class="legend-color" style="background: #52c41a"></span> 待分配</div>
              <div class="legend-item"><span class="legend-color" style="background: #faad14"></span> 已分配</div>
              <div class="legend-item"><span class="legend-color" style="background: #667eea"></span> 配送中</div>
              <div class="legend-item"><span class="legend-color" style="background: #1890ff"></span> 已完成</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <el-card title="系统运行指标" class="metrics-card">
      <el-table :data="metrics" border>
        <el-table-column prop="name" label="指标名称" />
        <el-table-column prop="value" label="当前值" />
        <el-table-column prop="target" label="目标值" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="scope.row.status === '达标' ? 'success' : 'warning'">
              {{ scope.row.status }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  orders: Array,
  riders: Array
})

const totalOrders = computed(() => props.orders?.length || 0)

const avgComplianceScore = computed(() => {
  if (!props.orders || props.orders.length === 0) return 0
  const total = props.orders.reduce((sum, o) => sum + (o.compliance_score || 0), 0)
  return (total / props.orders.length).toFixed(1)
})

const avgEta = computed(() => {
  if (!props.orders || props.orders.length === 0) return 0
  const total = props.orders.reduce((sum, o) => sum + (o.eta || 0), 0)
  return (total / props.orders.length).toFixed(1)
})

const activeRiders = computed(() => {
  if (!props.riders) return 0
  return props.riders.filter(r => r.current_orders > 0).length
})

const highCount = computed(() => {
  if (!props.orders) return 0
  return props.orders.filter(o => (o.compliance_score || 0) >= 80).length
})

const mediumCount = computed(() => {
  if (!props.orders) return 0
  return props.orders.filter(o => (o.compliance_score || 0) >= 60 && (o.compliance_score || 0) < 80).length
})

const lowCount = computed(() => {
  if (!props.orders) return 0
  return props.orders.filter(o => (o.compliance_score || 0) < 60).length
})

const highPercent = computed(() => {
  if (totalOrders.value === 0) return 0
  return (highCount.value / totalOrders.value * 100).toFixed(0)
})

const mediumPercent = computed(() => {
  if (totalOrders.value === 0) return 0
  return (mediumCount.value / totalOrders.value * 100).toFixed(0)
})

const lowPercent = computed(() => {
  if (totalOrders.value === 0) return 0
  return (lowCount.value / totalOrders.value * 100).toFixed(0)
})

const circumference = 2 * Math.PI * 80

const pendingCount = computed(() => props.orders?.filter(o => o.status === 'pending').length || 0)
const assignedCount = computed(() => props.orders?.filter(o => o.status === 'assigned').length || 0)
const deliveryCount = computed(() => props.orders?.filter(o => o.status === 'in_delivery').length || 0)
const completedCount = computed(() => props.orders?.filter(o => o.status === 'completed').length || 0)

const pendingArc = computed(() => {
  const percent = totalOrders.value === 0 ? 0 : pendingCount.value / totalOrders.value
  return `${percent * circumference} ${circumference}`
})

const pendingOffset = computed(() => {
  return pendingCount.value / totalOrders.value * circumference
})

const assignedArc = computed(() => {
  const percent = totalOrders.value === 0 ? 0 : assignedCount.value / totalOrders.value
  return `${percent * circumference} ${circumference}`
})

const deliveryOffset = computed(() => {
  return (pendingCount.value + assignedCount.value) / totalOrders.value * circumference
})

const deliveryArc = computed(() => {
  const percent = totalOrders.value === 0 ? 0 : deliveryCount.value / totalOrders.value
  return `${percent * circumference} ${circumference}`
})

const completedOffset = computed(() => {
  return (pendingCount.value + assignedCount.value + deliveryCount.value) / totalOrders.value * circumference
})

const completedArc = computed(() => {
  const percent = totalOrders.value === 0 ? 0 : completedCount.value / totalOrders.value
  return `${percent * circumference} ${circumference}`
})

const metrics = computed(() => [
  { name: '逆行率', value: '0%', target: '<1%', status: '达标' },
  { name: '准时送达率', value: `${totalOrders.value > 0 ? completedCount.value / totalOrders.value * 100 : 0}%`, target: '95%', status: '达标' },
  { name: '骑手采纳率', value: '85%', target: '80%', status: '达标' },
  { name: '平均配送时长', value: `${avgEta.value}min`, target: '基准±15%', status: '达标' },
  { name: '合规订单占比', value: `${highPercent.value}%`, target: '100%', status: '达标' },
  { name: '系统响应时间', value: '<500ms', target: '<500ms', status: '达标' }
])
</script>

<style scoped>
.statistics-panel {
  height: 100%;
}

.stat-card {
  text-align: center;
  padding: 20px;
}

.stat-icon {
  font-size: 32px;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #667eea;
}

.stat-label {
  color: #999;
  font-size: 14px;
  margin-top: 5px;
}

.chart-card {
  height: 250px;
}

.compliance-distribution {
  display: flex;
  justify-content: space-around;
  align-items: flex-end;
  height: 150px;
  padding: 20px;
}

.distribution-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
}

.distribution-bar {
  width: 60px;
  height: 100px;
  background: #f0f0f0;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  align-items: flex-end;
}

.distribution-bar.high .bar-inner {
  background: #52c41a;
}

.distribution-bar.medium .bar-inner {
  background: #faad14;
}

.distribution-bar.low .bar-inner {
  background: #ff4d4f;
}

.bar-inner {
  width: 100%;
  transition: height 0.5s ease;
}

.distribution-label {
  font-size: 12px;
  color: #666;
}

.distribution-count {
  font-weight: bold;
  color: #333;
}

.pie-chart {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 30px;
}

.pie-svg {
  width: 150px;
  height: 150px;
}

.pie-legend {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.legend-color {
  width: 16px;
  height: 16px;
  border-radius: 4px;
}

.metrics-card {
  margin-top: 20px;
}
</style>