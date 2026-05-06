<template>
  <div class="attendance">
    <h1>考勤記錄</h1>

    <!-- Filters -->
    <div class="card filters-card">
      <div class="filters">
        <div class="filter-item">
          <label>開始日期</label>
          <input v-model="filters.start_date" type="date" />
        </div>
        <div class="filter-item">
          <label>結束日期</label>
          <input v-model="filters.end_date" type="date" />
        </div>
        <div class="filter-item">
          <label>事件類型</label>
          <select v-model="filters.event_type">
            <option value="">全部</option>
            <option value="CHECK_IN">上班打卡</option>
            <option value="WORK_LEAVE">外出</option>
            <option value="WORK_RETURN">返回</option>
            <option value="CHECK_OUT">下班打卡</option>
          </select>
        </div>
        <div class="filter-item">
          <label>異常只顯示</label>
          <select v-model="filters.invalid_only">
            <option :value="false">全部記錄</option>
            <option :value="true">僅異常</option>
          </select>
        </div>
        <button class="btn-primary" @click="fetchRecords">查詢</button>
      </div>
    </div>

    <!-- Results -->
    <div class="card">
      <div v-if="loading" class="loading">載入中...</div>
      <div v-else-if="error" class="error-msg">{{ error }}</div>
      <div v-else>
        <div class="result-summary">共 {{ filteredRecords.length }} 筆記錄</div>
        <table class="data-table">
          <thead>
            <tr>
              <th>員工</th>
              <th>事件</th>
              <th>打卡時間</th>
              <th>來源</th>
              <th>緯度</th>
              <th>經度</th>
              <th>位置狀態</th>
              <th>備註</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="filteredRecords.length === 0">
              <td colspan="8" class="empty-row">查無記錄</td>
            </tr>
            <tr
              v-for="rec in filteredRecords"
              :key="rec.id"
              :class="{ 'row-invalid': rec.is_valid_location === false }"
            >
              <td>{{ rec.user?.name || `#${rec.user_id}` }}</td>
              <td>
                <span :class="['event-badge', `event-${rec.event_type}`]">
                  {{ eventLabel(rec.event_type) }}
                </span>
              </td>
              <td>{{ formatDatetime(rec.recorded_at) }}</td>
              <td>{{ rec.source }}</td>
              <td>{{ rec.lat ?? '—' }}</td>
              <td>{{ rec.lng ?? '—' }}</td>
              <td>
                <span v-if="rec.is_valid_location === null" class="tag-muted">未驗證</span>
                <span v-else-if="rec.is_valid_location" class="tag-success">正常</span>
                <span v-else class="tag-danger">⚠ 位置異常</span>
              </td>
              <td>{{ rec.note || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const records = ref([])
const loading = ref(false)
const error = ref('')

const filters = ref({
  start_date: '',
  end_date: '',
  event_type: '',
  invalid_only: false,
})

const filteredRecords = computed(() => {
  if (!filters.value.invalid_only) return records.value
  return records.value.filter((r) => r.is_valid_location === false)
})

const eventLabel = (type) =>
  ({
    CHECK_IN: '上班打卡',
    WORK_LEAVE: '外出',
    WORK_RETURN: '返回',
    CHECK_OUT: '下班打卡',
  })[type] ?? type

function formatDatetime(dt) {
  if (!dt) return '—'
  return new Date(dt).toLocaleString('zh-TW', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

async function fetchRecords() {
  loading.value = true
  error.value = ''
  try {
    const params = {}
    if (filters.value.start_date) params.start_date = filters.value.start_date
    if (filters.value.end_date) params.end_date = filters.value.end_date
    if (filters.value.event_type) params.event_type = filters.value.event_type
    const res = await axios.get(`${API_BASE}/attendance/records`, { params })
    records.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入失敗'
  } finally {
    loading.value = false
  }
}

onMounted(fetchRecords)
</script>

<style scoped>
h1 { margin-bottom: 20px; }

.filters-card {
  margin-bottom: 16px;
  padding: 20px 24px;
}

.card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  align-items: flex-end;
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.filter-item label {
  font-size: 12px;
  font-weight: 500;
  color: #555;
}

.filter-item input,
.filter-item select {
  padding: 7px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
}

.btn-primary {
  padding: 8px 18px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  align-self: flex-end;
}
.btn-primary:hover { background: #5a6fd6; }

.result-summary {
  padding: 12px 16px;
  font-size: 13px;
  color: #666;
  border-bottom: 1px solid #f0f0f0;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.data-table th,
.data-table td {
  padding: 10px 14px;
  text-align: left;
  border-bottom: 1px solid #f0f0f0;
}

.data-table th {
  background: #fafafa;
  font-weight: 600;
  color: #555;
}

.empty-row {
  text-align: center;
  color: #999;
  padding: 40px !important;
}

.row-invalid td {
  background: #fff2f0;
}

.event-badge {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}
.event-CHECK_IN { background: #f6ffed; color: #389e0d; }
.event-CHECK_OUT { background: #fff7e6; color: #d46b08; }
.event-WORK_LEAVE { background: #e6f7ff; color: #0958d9; }
.event-WORK_RETURN { background: #f9f0ff; color: #722ed1; }

.tag-success { color: #389e0d; font-weight: 500; }
.tag-muted { color: #999; }
.tag-danger { color: #cf1322; font-weight: 600; }

.loading {
  padding: 40px;
  text-align: center;
  color: #999;
}

.error-msg {
  color: #cf1322;
  font-size: 13px;
  padding: 12px 16px;
}
</style>