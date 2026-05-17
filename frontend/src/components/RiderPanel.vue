<template>
  <div class="rider-panel">
    <el-row :gutter="20">
      <el-col :span="12">
        <el-card title="骑手列表" class="rider-card">
          <el-table :data="riders" border>
            <el-table-column prop="rider_id" label="骑手ID" />
            <el-table-column prop="name" label="姓名" />
            <el-table-column prop="current_node" label="当前位置" />
            <el-table-column prop="current_orders" label="当前订单">
              <template #default="scope">
                <span :class="scope.row.current_orders >= scope.row.capacity ? 'text-danger' : ''">
                  {{ scope.row.current_orders }}/{{ scope.row.capacity }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="compliance_rate" label="合规率">
              <template #default="scope">
                <span :class="getComplianceClass(scope.row.compliance_rate)">
                  {{ (scope.row.compliance_rate * 100).toFixed(0) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="experience_level" label="等级">
              <template #default="scope">
                <el-tag :type="scope.row.experience_level === 'expert' ? 'success' : 'info'">
                  {{ scope.row.experience_level === 'expert' ? '专家' : '普通' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card title="骑手分布" class="distribution-card">
          <div class="distribution-chart">
            <div class="chart-title">订单负载分布</div>
            <div class="bars">
              <div v-for="rider in riders" :key="rider.rider_id" class="bar-item">
                <div class="bar-label">{{ rider.name }}</div>
                <div class="bar-container">
                  <div 
                    class="bar-fill" 
                    :style="{ width: (rider.current_orders / rider.capacity * 100) + '%' }"
                    :class="rider.current_orders >= rider.capacity ? 'full' : ''"
                  ></div>
                </div>
                <div class="bar-value">{{ rider.current_orders }}/{{ rider.capacity }}</div>
              </div>
            </div>
          </div>
        </el-card>
        
        <el-card title="统计概览" class="stats-card">
          <el-row :gutter="10">
            <el-col :span="8">
              <div class="stat-item">
                <div class="stat-value">{{ riders.length }}</div>
                <div class="stat-label">骑手总数</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="stat-item">
                <div class="stat-value">{{ avgCompliance }}%</div>
                <div class="stat-label">平均合规率</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="stat-item">
                <div class="stat-value">{{ expertCount }}</div>
                <div class="stat-label">专家骑手</div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  riders: Array
})

const avgCompliance = computed(() => {
  if (!props.riders || props.riders.length === 0) return 0
  const total = props.riders.reduce((sum, r) => sum + r.compliance_rate, 0)
  return (total / props.riders.length * 100).toFixed(0)
})

const expertCount = computed(() => {
  if (!props.riders) return 0
  return props.riders.filter(r => r.experience_level === 'expert').length
})

const getComplianceClass = (rate) => {
  if (rate >= 0.95) return 'text-success'
  if (rate >= 0.9) return 'text-warning'
  return 'text-danger'
}
</script>

<style scoped>
.rider-panel {
  height: 100%;
}

.rider-card, .distribution-card, .stats-card {
  margin-bottom: 20px;
}

.distribution-chart {
  padding: 10px;
}

.chart-title {
  font-weight: bold;
  margin-bottom: 15px;
}

.bars {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.bar-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.bar-label {
  width: 40px;
  font-size: 12px;
}

.bar-container {
  flex: 1;
  height: 20px;
  background: #f0f0f0;
  border-radius: 10px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea, #764ba2);
  transition: width 0.3s ease;
}

.bar-fill.full {
  background: #ff4d4f;
}

.bar-value {
  width: 60px;
  text-align: right;
  font-size: 12px;
}

.stat-item {
  text-align: center;
  padding: 15px;
  background: #fafafa;
  border-radius: 8px;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #667eea;
}

.stat-label {
  font-size: 12px;
  color: #999;
  margin-top: 5px;
}
</style>