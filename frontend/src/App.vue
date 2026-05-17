<template>
  <div class="app-container">
    <el-container>
      <el-header class="app-header">
        <div class="header-title">
          <span>外卖配送路径规划系统</span>
        </div>
        <div class="header-actions">
          <el-button type="primary" @click="refreshData">
            <el-icon><Refresh /></el-icon>
            刷新数据
          </el-button>
        </div>
      </el-header>
      
      <el-container>
        <el-aside width="200px" class="app-sidebar">
          <el-menu :default-active="activeTab" mode="vertical" @select="handleTabChange">
            <el-menu-item index="map">
              <span>地图监控</span>
            </el-menu-item>
            <el-menu-item index="orders">
              <span>订单管理</span>
            </el-menu-item>
            <el-menu-item index="riders">
              <span>骑手管理</span>
            </el-menu-item>
            <el-menu-item index="statistics">
              <span>数据统计</span>
            </el-menu-item>
            <el-menu-item index="decisions">
              <span>决策日志</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        
        <el-main class="app-main">
          <MapPanel v-if="activeTab === 'map'" :network="network" :orders="orders" :riders="riders" @create-order="handleCreateOrder" @config-changed="handleConfigChanged" />
          <OrderPanel v-if="activeTab === 'orders'" :orders="orders" @optimize-order="handleOptimizeOrder" />
          <RiderPanel v-if="activeTab === 'riders'" :riders="riders" />
          <StatisticsPanel v-if="activeTab === 'statistics'" :orders="orders" :riders="riders" />
          <DecisionPanel v-if="activeTab === 'decisions'" />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { ref, onMounted, h } from 'vue'
import { ElMessage } from 'element-plus'
import MapPanel from './components/MapPanel.vue'
import OrderPanel from './components/OrderPanel.vue'
import RiderPanel from './components/RiderPanel.vue'
import StatisticsPanel from './components/StatisticsPanel.vue'
import DecisionPanel from './components/DecisionPanel.vue'
import { Refresh } from '@element-plus/icons-vue'

const activeTab = ref('map')
const network = ref(null)
const orders = ref([])
const riders = ref([])

const handleTabChange = (tab) => {
  activeTab.value = tab
}

const fetchNetwork = async () => {
  try {
    const response = await fetch('/api/network')
    network.value = await response.json()
  } catch (error) {
    console.error('Failed to fetch network:', error)
  }
}

const fetchOrders = async () => {
  try {
    const response = await fetch('/api/orders')
    orders.value = await response.json()
  } catch (error) {
    console.error('Failed to fetch orders:', error)
  }
}

const fetchRiders = async () => {
  try {
    const response = await fetch('/api/riders')
    riders.value = await response.json()
  } catch (error) {
    console.error('Failed to fetch riders:', error)
  }
}

const refreshData = () => {
  fetchNetwork()
  fetchOrders()
  fetchRiders()
}

const handleCreateOrder = async (orderData) => {
  await fetchOrders()
  await fetchRiders()
  ElMessage.success('订单创建成功')
}

const handleConfigChanged = (config) => {
  ElMessage.success(`配置已更新: 天气=${config.weather}, 时段=${config.timeOfDay}`)
}

const handleOptimizeOrder = async (orderId) => {
  try {
    const response = await fetch(`/api/orders/${orderId}/optimize`, {
      method: 'POST'
    })
    
    if (response.status === 200) {
      await fetchOrders()
      ElMessage.success('优化完成')
    } else if (response.status === 206) {
      const compensationPlan = JSON.parse(response.headers.get('X-Compensation-Plan'))
      ElMessage.warning(`无可行合规路径，建议: ${compensationPlan.explanation}`)
    }
  } catch (error) {
    console.error('Failed to optimize order:', error)
    ElMessage.error('优化失败')
  }
}

onMounted(() => {
  refreshData()
})
</script>

<style>
.app-container {
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 20px;
  font-weight: bold;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.app-sidebar {
  background: #f5f5f5;
}

.app-main {
  padding: 20px;
}

.el-menu {
  border-right: none;
}
</style>
