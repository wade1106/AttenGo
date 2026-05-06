<template>
  <div class="check-in">
    <div class="header">
      <h1>打卡</h1>
      <p class="date">{{ currentDate }}</p>
    </div>

    <div v-if="loading" class="loading">
      <p>載入中...</p>
    </div>

    <div v-else-if="error" class="error">
      <p>{{ error }}</p>
      <button @click="retry">重試</button>
    </div>

    <div v-else class="content">
      <div class="status-card">
        <h3>目前狀態</h3>
        <p class="status">{{ currentStatus }}</p>
      </div>

      <div class="location-info" v-if="location">
        <p>📍 {{ location.lat.toFixed(6) }}, {{ location.lng.toFixed(6) }}</p>
        <p v-if="location.accuracy">準確度: ±{{ Math.round(location.accuracy) }} 公尺</p>
      </div>

      <div class="actions">
        <button
          v-for="event in availableEvents"
          :key="event.type"
          :class="['check-in-btn', event.class]"
          @click="handleCheckIn(event.type)"
          :disabled="isSubmitting || !location"
        >
          {{ event.label }}
        </button>
      </div>

      <p v-if="!location" class="location-warning">
        正在取得位置資訊...
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import liff from '@line/liff'
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

// State
const loading = ref(true)
const error = ref('')
const isSubmitting = ref(false)
const location = ref(null)
const liffToken = ref('')
const companyId = ref('')
const lastEvent = ref(null)

// Get company_id from URL query
const urlParams = new URLSearchParams(window.location.search)
companyId.value = urlParams.get('company_id') || ''

const currentDate = computed(() => {
  return new Date().toLocaleDateString('zh-TW', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
    weekday: 'long'
  })
})

const currentStatus = computed(() => {
  if (!lastEvent.value) return '尚未打卡'
  const statusMap = {
    'CHECK_IN': '已上班',
    'WORK_LEAVE': '外出中',
    'WORK_RETURN': '已返回',
    'CHECK_OUT': '已下班'
  }
  return statusMap[lastEvent.value] || '未知'
})

const availableEvents = computed(() => {
  if (!lastEvent.value) {
    return [{ type: 'CHECK_IN', label: '上班打卡', class: 'check-in' }]
  }

  const transitions = {
    'CHECK_IN': [
      { type: 'WORK_LEAVE', label: '外出', class: 'leave' },
      { type: 'CHECK_OUT', label: '下班打卡', class: 'check-out' }
    ],
    'WORK_RETURN': [
      { type: 'WORK_LEAVE', label: '外出', class: 'leave' },
      { type: 'CHECK_OUT', label: '下班打卡', class: 'check-out' }
    ],
    'WORK_LEAVE': [
      { type: 'WORK_RETURN', label: '返回', class: 'return' }
    ],
    'CHECK_OUT': []
  }

  return transitions[lastEvent.value] || []
})

async function initLIFF() {
  try {
    await liff.init({ liffId: import.meta.env.VITE_LIFF_ID || '' })

    if (!liff.isLoggedIn()) {
      error.value = '請在 LINE 應用程式中開啟此頁面'
      return false
    }

    liffToken.value = liff.getAccessToken()
    return true
  } catch (err) {
    error.value = 'LIFF 初始化失敗，請在 LINE 中開啟'
    return false
  }
}

function getLocation() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('瀏覽器不支援地理位置功能'))
      return
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        location.value = {
          lat: position.coords.latitude,
          lng: position.coords.longitude,
          accuracy: position.coords.accuracy
        }
        resolve(location.value)
      },
      (err) => {
        reject(new Error('無法取得位置資訊，請開啟定位權限'))
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 60000
      }
    )
  })
}

async function fetchStatus() {
  try {
    const response = await axios.get(`${API_BASE_URL}/attendance/status/${companyId.value}`, {
      headers: { Authorization: `Bearer ${liffToken.value}` }
    })
    lastEvent.value = response.data.last_event
  } catch (err) {
    console.error('Failed to fetch status:', err)
  }
}

async function handleCheckIn(eventType) {
  if (!location.value) return

  isSubmitting.value = true
  error.value = ''

  try {
    const response = await axios.post(
      `${API_BASE_URL}/attendance/check-in/${companyId.value}`,
      {
        event_type: eventType,
        lat: location.value.lat,
        lng: location.value.lng,
        liff_token: liffToken.value
      }
    )

    if (response.data.success) {
      alert(response.data.message)
      lastEvent.value = eventType
    } else {
      error.value = response.data.message
    }
  } catch (err) {
    error.value = err.response?.data?.detail || '打卡失敗，請重試'
  } finally {
    isSubmitting.value = false
  }
}

async function retry() {
  error.value = ''
  loading.value = true
  await init()
}

async function init() {
  loading.value = true
  error.value = ''

  try {
    // Check if in LINE browser
    const isInLine = navigator.userAgent.includes('Line')
    if (!isInLine && !import.meta.env.DEV) {
      error.value = '請在 LINE 應用程式中開啟此頁面'
      loading.value = false
      return
    }

    // Initialize LIFF
    const liffSuccess = await initLIFF()
    if (!liffSuccess) {
      loading.value = false
      return
    }

    // Get location
    await getLocation()

    // Fetch current status
    await fetchStatus()

    loading.value = false
  } catch (err) {
    error.value = err.message || '初始化失敗'
    loading.value = false
  }
}

onMounted(init)
</script>

<style scoped>
.check-in {
  max-width: 480px;
  margin: 0 auto;
  padding: 20px;
}

.header {
  text-align: center;
  margin-bottom: 24px;
}

.header h1 {
  font-size: 24px;
  margin-bottom: 8px;
}

.date {
  color: #666;
  font-size: 14px;
}

.loading, .error {
  text-align: center;
  padding: 40px 20px;
}

.error {
  color: #e74c3c;
}

.error button {
  margin-top: 16px;
  padding: 12px 24px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
}

.status-card {
  background: white;
  padding: 20px;
  border-radius: 12px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.status-card h3 {
  color: #666;
  font-size: 14px;
  margin-bottom: 8px;
}

.status {
  font-size: 20px;
  font-weight: 600;
  color: #333;
}

.location-info {
  background: #f0f0f0;
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 20px;
  font-size: 14px;
}

.location-info p {
  margin: 4px 0;
  color: #666;
}

.actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.check-in-btn {
  padding: 20px;
  border: none;
  border-radius: 12px;
  font-size: 18px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.check-in-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.check-in-btn.check-in {
  background: #27ae60;
  color: white;
}

.check-in-btn.check-out {
  background: #e74c3c;
  color: white;
}

.check-in-btn.leave {
  background: #f39c12;
  color: white;
}

.check-in-btn.return {
  background: #3498db;
  color: white;
}

.location-warning {
  text-align: center;
  color: #f39c12;
  margin-top: 20px;
}
</style>