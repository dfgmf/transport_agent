<template>
  <div class="order-panel">
    <el-card title="订单列表" class="order-card">
      <el-table :data="orders" border>
        <el-table-column prop="order_id" label="订单ID" />
        <el-table-column prop="start_node" label="起点" />
        <el-table-column prop="end_node" label="终点" />
        <el-table-column prop="status" label="状态">
          <template #default="scope">
            <el-tag :type="getStatusType(scope.row.status)">
              {{ getStatusText(scope.row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="assigned_rider" label="骑手" />
        <el-table-column prop="eta" label="预计时间(min)">
          <template #default="scope">
            {{ scope.row.eta ? scope.row.eta.toFixed(1) : '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="compliance_score" label="合规评分">
          <template #default="scope">
            <span :class="getComplianceClass(scope.row.compliance_score)">
              {{ scope.row.compliance_score ? scope.row.compliance_score.toFixed(1) : '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作">
          <template #default="scope">
            <el-button size="small" type="primary" @click="handleOptimize(scope.row.order_id)">
              重新规划
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div v-if="orders.length === 0" class="empty-state">
        <el-icon size="48" color="#ccc">ShoppingCart</el-icon>
        <p>暂无订单</p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
defineProps({
  orders: Array
})

const emit = defineEmits(['optimize-order'])

const getStatusType = (status) => {
  const types = {
    'pending': 'info',
    'assigned': 'warning',
    'in_delivery': 'primary',
    'completed': 'success',
    'cancelled': 'danger'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    'pending': '待分配',
    'assigned': '已分配',
    'in_delivery': '配送中',
    'completed': '已完成',
    'cancelled': '已取消'
  }
  return texts[status] || status
}

const getComplianceClass = (score) => {
  if (!score) return ''
  if (score >= 80) return 'compliance-success'
  if (score >= 60) return 'compliance-warning'
  return 'compliance-danger'
}

const handleOptimize = (orderId) => {
  emit('optimize-order', orderId)
}
</script>

<style scoped>
.order-panel {
  height: 100%;
}

.order-card {
  height: 100%;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  color: #999;
}

.empty-state p {
  margin-top: 10px;
}

.compliance-success {
  color: #52c41a;
  font-weight: bold;
}

.compliance-warning {
  color: #faad14;
  font-weight: bold;
}

.compliance-danger {
  color: #ff4d4f;
  font-weight: bold;
}
</style>