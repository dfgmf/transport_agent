<template>
  <div class="map-panel">
    <el-row :gutter="20">
      <el-col :span="18">
        <SimpleMap 
          :network="network" 
          :riders="riders" 
          :route-coords="selectedRoute?.path_coords || []"
        />
      </el-col>
      <el-col :span="6">
        <el-card title="演示配置" class="config-card">
          <el-form :model="config" label-width="80px">
            <el-form-item label="天气">
              <el-select v-model="config.weather">
                <el-option label="晴天" value="sunny" />
                <el-option label="雨天" value="rainy" />
                <el-option label="下雪" value="snowy" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="applyConfig" size="small">应用配置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        <el-card title="订单创建" class="create-order-card">
          <el-form :model="orderForm" label-width="80px">
            <el-form-item label="订单ID">
              <el-input v-model="orderForm.order_id" placeholder="输入订单ID" />
            </el-form-item>
            <el-form-item label="起点">
              <el-select v-model="orderForm.start_node" placeholder="选择起点">
                <el-option v-for="node in nodes" :key="node.node_id" :label="node.name" :value="node.node_id" />
              </el-select>
            </el-form-item>
            <el-form-item label="终点">
              <el-select v-model="orderForm.end_node" placeholder="选择终点">
                <el-option v-for="node in nodes" :key="node.node_id" :label="node.name" :value="node.node_id" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="submitOrder" :disabled="!isFormValid">创建并规划</el-button>
            </el-form-item>
          </el-form>
        </el-card>
        <el-card title="演示场景" class="demo-scenarios">
          <el-button size="small" type="info" @click="loadDemo(1)">场景1：午高峰</el-button>
          <el-button size="small" type="info" @click="loadDemo(2)">场景2：雨天配送</el-button>
          <el-button size="small" type="info" @click="loadDemo(3)">场景3：特殊路段</el-button>
        </el-card>
        <el-card title="路线信息" class="route-info-card">
          <div v-if="selectedRoute" class="route-details">
            <div class="detail-item">
              <span class="label">路径:</span>
              <span class="value">{{ selectedRoute.path.join(' -> ') }}</span>
            </div>
            <div class="detail-item">
              <span class="label">预计时间:</span>
              <span class="value">{{ selectedRoute.eta.toFixed(1) }} 分钟</span>
            </div>
            <div class="detail-item">
              <span class="label">距离:</span>
              <span class="value">{{ selectedRoute.total_length.toFixed(0) }} 米</span>
            </div>
            <div class="detail-item">
              <span class="label">合规评分:</span>
              <span class="value" :class="getComplianceClass(selectedRoute.compliance_score)">
                {{ selectedRoute.compliance_score.toFixed(1) }}
              </span>
            </div>
          </div>
          <div v-else class="no-route">暂无路线信息</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import SimpleMap from './SimpleMap.vue'

const props = defineProps({
  network: Object,
  orders: Array,
  riders: Array
})

const emit = defineEmits(['create-order', 'config-changed'])

const config = ref({
  weather: 'sunny',
  timeOfDay: 'day'
})

const orderForm = ref({
  order_id: '',
  start_node: '',
  end_node: ''
})

const selectedRoute = ref(null)

const nodes = computed(() => {
  if (!props.network || !props.network.nodes) return []
  return props.network.nodes
})

const isFormValid = computed(() => {
  return orderForm.value.order_id && orderForm.value.start_node && orderForm.value.end_node
})

const getComplianceClass = (score) => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const applyConfig = () => {
  emit('config-changed', config.value)
}

const loadDemo = (demoId) => {
  if (demoId === 1) {
    config.value.weather = 'sunny'
    config.value.timeOfDay = 'lunch_rush'
  } else if (demoId === 2) {
    config.value.weather = 'rainy'
    config.value.timeOfDay = 'day'
  } else if (demoId === 3) {
    config.value.weather = 'sunny'
    config.value.timeOfDay = 'night'
  }
  orderForm.value.order_id = 'DEMO_' + demoId
  orderForm.value.start_node = 'A'
  orderForm.value.end_node = 'E'
  applyConfig()
}

const submitOrder = async () => {
  if (!isFormValid.value) return
  const startNode = nodes.value.find(n => n.node_id === orderForm.value.start_node)
  const endNode = nodes.value.find(n => n.node_id === orderForm.value.end_node)
  const orderData = {
    order_id: orderForm.value.order_id,
    start_node: orderForm.value.start_node,
    end_node: orderForm.value.end_node,
    start_lat: startNode ? startNode.lat : 0,
    start_lng: startNode ? startNode.lng : 0,
    end_lat: endNode ? endNode.lat : 0,
    end_lng: endNode ? endNode.lng : 0,
    deadline: null,
    weather: config.value.weather,
    time_of_day: config.value.timeOfDay
  }
  try {
    const response = await fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(orderData)
    })
    if (response.status === 200) {
      const result = await response.json()
      selectedRoute.value = result
      emit('create-order', orderData)
    } else if (response.status === 206) {
      const result = await response.json()
      alert('无可行合规路径\n\n' + result.explanation)
    }
  } catch (error) {
    console.error('Failed to create order:', error)
  }
}
</script>

<style scoped>
.map-panel { height: 100%; }
.config-card, .create-order-card, .demo-scenarios, .route-info-card { margin-bottom: 20px; }
.demo-scenarios .el-button { margin: 5px; }
.route-details { padding: 10px; }
.detail-item { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
.detail-item:last-child { border-bottom: none; }
.detail-item .label { font-weight: bold; color: #666; }
.detail-item .value { color: #333; }
.detail-item .value.success { color: #52c41a; }
.detail-item .value.warning { color: #faad14; }
.detail-item .value.danger { color: #ff4d4f; }
.no-route { text-align: center; color: #999; padding: 20px; }
</style>