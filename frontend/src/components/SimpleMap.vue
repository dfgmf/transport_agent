<template>
  <div class="simple-map-container">
    <svg ref="svgRef" :width="width" :height="height" class="map-svg">
      <defs>
        <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
          <polygon points="0 0, 10 3.5, 0 7" fill="#667eea" />
        </marker>
        <marker id="arrowhead-red" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
          <polygon points="0 0, 10 3.5, 0 7" fill="#ff6b6b" />
        </marker>
        <filter id="glow">
          <feGaussianBlur stdDeviation="2" result="coloredBlur"/>
          <feMerge>
            <feMergeNode in="coloredBlur"/>
            <feMergeNode in="SourceGraphic"/>
          </feMerge>
        </filter>
      </defs>
      
      <g class="grid-lines">
        <line v-for="i in 10" :key="'h'+i" 
              :x1="0" :y1="i * height / 10" 
              :x2="width" :y2="i * height / 10" 
              stroke="#e0e0e0" stroke-width="0.5" stroke-dasharray="5,5" />
        <line v-for="i in 10" :key="'v'+i" 
              :x1="i * width / 10" :y1="0" 
              :x2="i * width / 10" :y2="height" 
              stroke="#e0e0e0" stroke-width="0.5" stroke-dasharray="5,5" />
      </g>
      
      <g class="edges">
        <g v-for="edge in edges" :key="edge.u + '-' + edge.v">
          <line 
            :x1="getX(edge.startLng)" :y1="getY(edge.startLat)" 
            :x2="getX(edge.endLng)" :y2="getY(edge.endLat)"
            :stroke="edge.reverseAllowed ? '#52c41a' : '#667eea'"
            stroke-width="3"
            :marker-end="edge.reverseAllowed ? 'none' : 'url(#arrowhead)'"
            class="edge-line"
          />
          <text 
            v-if="edge.isRoute"
            :x="(getX(edge.startLng) + getX(edge.endLng)) / 2"
            :y="(getY(edge.startLat) + getY(edge.endLat)) / 2 - 5"
            text-anchor="middle"
            fill="#ff6b6b"
            font-size="12"
            font-weight="bold"
          >
            {{ Math.round(edge.length) }}m
          </text>
        </g>
      </g>
      
      <g class="route-path">
        <polyline 
          v-if="routeCoords.length > 1"
          :points="routeCoords.map(c => `${getX(c.lng)},${getY(c.lat)}`).join(' ')"
          fill="none"
          stroke="#ff6b6b"
          stroke-width="5"
          stroke-dasharray="10,10"
          stroke-linecap="round"
          stroke-linejoin="round"
          class="animated-route"
        />
      </g>
      
      <g class="rider-paths">
        <g v-for="rider in ridersWithPaths" :key="'path-'+rider.rider_id">
          <polyline 
            v-if="rider.path?.length > 1"
            :points="rider.path.map(p => `${getX(p.lng)},${getY(p.lat)}`).join(' ')"
            fill="none"
            stroke="rgba(82, 196, 26, 0.3)"
            stroke-width="4"
            stroke-dasharray="8,8"
          />
        </g>
      </g>
      
      <g class="nodes">
        <g v-for="node in nodes" :key="node.node_id" class="node-group" @click="handleNodeClick(node)">
          <circle 
            :cx="getX(node.lng)" :cy="getY(node.lat)" 
            :r="node.isSelected ? 14 : 12"
            :fill="node.isSelected ? '#ff6b6b' : '#667eea'"
            stroke="white"
            stroke-width="3"
            class="node-circle"
          />
          <text 
            :x="getX(node.lng)" :y="getY(node.lat)"
            text-anchor="middle"
            dominant-baseline="middle"
            fill="white"
            font-size="12"
            font-weight="bold"
          >
            {{ node.node_id }}
          </text>
          <text 
            :x="getX(node.lng)" :y="getY(node.lat) + 25"
            text-anchor="middle"
            fill="#666"
            font-size="11"
          >
            {{ node.name }}
          </text>
        </g>
      </g>
      
      <g class="riders">
        <g v-for="rider in animatedRiders" :key="rider.rider_id" class="rider-group">
          <circle 
            :cx="getX(rider.animLng)" :cy="getY(rider.animLat)" 
            r="14"
            fill="#52c41a"
            stroke="white"
            stroke-width="3"
            class="rider-pulse"
            filter="url(#glow)"
          />
          <circle 
            :cx="getX(rider.animLng)" :cy="getY(rider.animLat)" 
            r="10"
            fill="#52c41a"
            stroke="white"
            stroke-width="2"
            class="rider-circle"
          />
          <text 
            :x="getX(rider.animLng)" :y="getY(rider.animLat)"
            text-anchor="middle"
            dominant-baseline="middle"
            fill="white"
            font-size="10"
            font-weight="bold"
          >
            {{ rider.name[0] }}
          </text>
          <circle 
            v-if="rider.current_orders > 0"
            :cx="getX(rider.animLng) + 12" :cy="getY(rider.animLat) - 12"
            r="10"
            fill="#ff6b6b"
            stroke="white"
            stroke-width="2"
          />
          <text 
            v-if="rider.current_orders > 0"
            :x="getX(rider.animLng) + 12" :y="getY(rider.animLat) - 12"
            text-anchor="middle"
            dominant-baseline="middle"
            fill="white"
            font-size="9"
            font-weight="bold"
          >
            {{ rider.current_orders }}
          </text>
        </g>
      </g>
    </svg>
    
    <div v-if="selectedNode" class="node-tooltip" :style="tooltipStyle">
      <div class="tooltip-title">{{ selectedNode.node_id }} - {{ selectedNode.name }}</div>
      <div class="tooltip-coords">
        坐标: {{ selectedNode.lat.toFixed(4) }}, {{ selectedNode.lng.toFixed(4) }}
      </div>
    </div>
    
    <div class="legend">
      <div class="legend-item">
        <div class="legend-dot" style="background: #667eea;"></div>
        <span>单向道路</span>
      </div>
      <div class="legend-item">
        <div class="legend-dot" style="background: #52c41a;"></div>
        <span>双向道路</span>
      </div>
      <div class="legend-item">
        <div class="legend-dot" style="background: #ff6b6b;"></div>
        <span>规划路线</span>
      </div>
      <div class="legend-item">
        <div class="legend-dot rider" style="background: #52c41a;"></div>
        <span>骑手</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'

const props = defineProps({
  network: Object,
  riders: Array,
  routeCoords: Array,
  selectedNode: Object
})

const emit = defineEmits(['node-click'])

const svgRef = ref(null)
const width = 600
const height = 450
const animationTime = ref(0)
let animationFrame = null

const minLat = 31.2300
const maxLat = 31.2350
const minLng = 121.4730
const maxLng = 121.4790

const getX = (lng) => {
  return ((lng - minLng) / (maxLng - minLng)) * width
}

const getY = (lat) => {
  return height - ((lat - minLat) / (maxLat - minLat)) * height
}

const nodes = computed(() => {
  if (!props.network?.nodes) return []
  return props.network.nodes.map(node => ({
    ...node,
    isSelected: props.selectedNode?.node_id === node.node_id
  }))
})

const edges = computed(() => {
  if (!props.network?.edges || !props.routeCoords?.length) return []
  
  const routeNodeIds = props.routeCoords.map(c => {
    for (const node of props.network.nodes) {
      if (Math.abs(node.lat - c.lat) < 0.001 && Math.abs(node.lng - c.lng) < 0.001) {
        return node.node_id
      }
    }
    return null
  }).filter(Boolean)
  
  return props.network.edges.map(edge => {
    const fromNode = props.network.nodes.find(n => n.node_id === edge.u)
    const toNode = props.network.nodes.find(n => n.node_id === edge.v)
    
    const isRoute = routeNodeIds.length >= 2 && 
      routeNodeIds.includes(edge.u) && 
      routeNodeIds.includes(edge.v)
    
    return {
      ...edge,
      startLat: fromNode?.lat || 0,
      startLng: fromNode?.lng || 0,
      endLat: toNode?.lat || 0,
      endLng: toNode?.lng || 0,
      isRoute
    }
  })
})

const ridersWithPaths = computed(() => {
  if (!props.riders?.length || !props.network?.nodes) return []
  
  return props.riders.map(rider => {
    const path = generateRandomPath(rider.current_node)
    return {
      ...rider,
      path
    }
  })
})

const generateRandomPath = (startNodeId) => {
  const path = []
  const nodeIds = props.network.nodes.map(n => n.node_id)
  const connections = {}
  
  props.network.edges.forEach(edge => {
    if (!connections[edge.u]) connections[edge.u] = []
    connections[edge.u].push(edge.v)
    if (edge.reverse_allowed) {
      if (!connections[edge.v]) connections[edge.v] = []
      connections[edge.v].push(edge.u)
    }
  })
  
  let current = startNodeId
  path.push(props.network.nodes.find(n => n.node_id === current))
  
  for (let i = 0; i < 3; i++) {
    const neighbors = connections[current] || []
    if (neighbors.length === 0) break
    
    const nextNodeId = neighbors[Math.floor(Math.random() * neighbors.length)]
    const nextNode = props.network.nodes.find(n => n.node_id === nextNodeId)
    if (nextNode) {
      path.push(nextNode)
      current = nextNodeId
    }
  }
  
  return path
}

const animatedRiders = computed(() => {
  if (!ridersWithPaths.value.length) return []
  
  return ridersWithPaths.value.map(rider => {
    if (!rider.path || rider.path.length < 2) {
      return {
        ...rider,
        animLat: rider.current_lat,
        animLng: rider.current_lng
      }
    }
    
    const pathProgress = (animationTime.value % 5000) / 5000
    const totalSegments = rider.path.length - 1
    const segmentIndex = Math.floor(pathProgress * totalSegments)
    const segmentProgress = (pathProgress * totalSegments) % 1
    
    const startNode = rider.path[segmentIndex]
    const endNode = rider.path[Math.min(segmentIndex + 1, rider.path.length - 1)]
    
    const animLat = startNode.lat + (endNode.lat - startNode.lat) * segmentProgress
    const animLng = startNode.lng + (endNode.lng - startNode.lng) * segmentProgress
    
    return {
      ...rider,
      animLat,
      animLng
    }
  })
})

const tooltipStyle = computed(() => {
  if (!props.selectedNode) return { display: 'none' }
  return {
    left: `${getX(props.selectedNode.lng) + 20}px`,
    top: `${getY(props.selectedNode.lat) - 30}px`
  }
})

const handleNodeClick = (node) => {
  emit('node-click', node)
}

const animate = () => {
  animationTime.value = (animationTime.value + 16) % 5000
  animationFrame = requestAnimationFrame(animate)
}

onMounted(() => {
  animate()
})

onUnmounted(() => {
  if (animationFrame) {
    cancelAnimationFrame(animationFrame)
  }
})
</script>

<style scoped>
.simple-map-container {
  position: relative;
  width: 100%;
  height: 100%;
  background: #f8f9fa;
  border-radius: 8px;
  overflow: hidden;
}

.map-svg {
  display: block;
  width: 100%;
  height: auto;
}

.edge-line {
  transition: stroke 0.3s ease;
}

.edge-line:hover {
  stroke: #764ba2;
  stroke-width: 4;
}

.node-circle {
  cursor: pointer;
  transition: all 0.3s ease;
}

.node-circle:hover {
  filter: drop-shadow(0 0 8px rgba(102, 126, 234, 0.6));
}

.rider-circle {
  cursor: pointer;
  transition: all 0.3s ease;
}

.rider-circle:hover {
  filter: drop-shadow(0 0 10px rgba(82, 196, 26, 0.8));
}

.rider-pulse {
  animation: pulse 2s infinite;
  opacity: 0.6;
}

@keyframes pulse {
  0%, 100% {
    r: 14;
    opacity: 0.6;
  }
  50% {
    r: 18;
    opacity: 0.3;
  }
}

.animated-route {
  stroke-dashoffset: 0;
  animation: dash 20s linear infinite;
}

@keyframes dash {
  to {
    stroke-dashoffset: -100;
  }
}

.node-tooltip {
  position: absolute;
  background: white;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  padding: 10px 15px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  z-index: 100;
  pointer-events: none;
}

.tooltip-title {
  font-weight: bold;
  color: #333;
  margin-bottom: 5px;
}

.tooltip-coords {
  font-size: 12px;
  color: #666;
}

.legend {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background: rgba(255, 255, 255, 0.9);
  border-radius: 8px;
  padding: 10px 15px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  display: flex;
  gap: 15px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #666;
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.legend-dot.rider {
  box-shadow: 0 0 0 3px rgba(82, 196, 26, 0.3);
}
</style>