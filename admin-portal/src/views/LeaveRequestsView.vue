<template>
  <div class="leaves">
    <h1>請假管理</h1>

    <!-- Tabs -->
    <div class="tabs">
      <button :class="['tab', { active: activeTab === 'pending' }]" @click="activeTab = 'pending'">
        待審批 <span v-if="pendingCount" class="badge-count">{{ pendingCount }}</span>
      </button>
      <button :class="['tab', { active: activeTab === 'history' }]" @click="activeTab = 'history'">歷史記錄</button>
    </div>

    <!-- Pending Tab -->
    <div v-if="activeTab === 'pending'">
      <div class="card">
        <div v-if="loadingPending" class="loading">載入中...</div>
        <div v-else-if="pendingError" class="error-msg">{{ pendingError }}</div>
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>申請編號</th>
              <th>申請人</th>
              <th>假別</th>
              <th>日期</th>
              <th>原因</th>
              <th>申請時間</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="pendingLeaves.length === 0">
              <td colspan="7" class="empty-row">目前無待審批申請</td>
            </tr>
            <tr v-for="req in pendingLeaves" :key="req.id">
              <td>#{{ req.id }}</td>
              <td>{{ req.user?.name || `員工 #${req.user_id}` }}</td>
              <td>{{ leaveTypeLabel(req.leave_type) }}</td>
              <td>{{ req.start_date }} ～ {{ req.end_date }}</td>
              <td>{{ req.reason || '—' }}</td>
              <td>{{ formatDate(req.created_at) }}</td>
              <td class="actions">
                <button class="btn-approve" @click="openApproveModal(req, 'approve')">核准</button>
                <button class="btn-reject" @click="openApproveModal(req, 'reject')">駁回</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- History Tab -->
    <div v-if="activeTab === 'history'">
      <div class="card filters-card">
        <div class="filters">
          <div class="filter-item">
            <label>狀態</label>
            <select v-model="histFilters.status">
              <option value="">全部</option>
              <option value="APPROVED">已核准</option>
              <option value="REJECTED">已駁回</option>
            </select>
          </div>
          <div class="filter-item">
            <label>開始日期</label>
            <input v-model="histFilters.start_date" type="date" />
          </div>
          <div class="filter-item">
            <label>結束日期</label>
            <input v-model="histFilters.end_date" type="date" />
          </div>
          <button class="btn-primary" @click="fetchHistory">查詢</button>
        </div>
      </div>

      <div class="card">
        <div v-if="loadingHistory" class="loading">載入中...</div>
        <div v-else-if="historyError" class="error-msg">{{ historyError }}</div>
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>申請編號</th>
              <th>申請人</th>
              <th>假別</th>
              <th>日期</th>
              <th>狀態</th>
              <th>申請時間</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="historyLeaves.length === 0">
              <td colspan="6" class="empty-row">查無記錄</td>
            </tr>
            <tr v-for="req in historyLeaves" :key="req.id">
              <td>#{{ req.id }}</td>
              <td>{{ req.user?.name || `員工 #${req.user_id}` }}</td>
              <td>{{ leaveTypeLabel(req.leave_type) }}</td>
              <td>{{ req.start_date }} ～ {{ req.end_date }}</td>
              <td>
                <span :class="['status-badge', `status-${req.status}`]">
                  {{ statusLabel(req.status) }}
                </span>
              </td>
              <td>{{ formatDate(req.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Approve / Reject Modal -->
    <div v-if="actionTarget" class="modal-overlay" @click.self="actionTarget = null">
      <div class="modal modal-sm">
        <h2>{{ actionType === 'approve' ? '核准請假' : '駁回請假' }}</h2>
        <p>
          {{ actionTarget.user?.name || `員工 #${actionTarget.user_id}` }}
          申請 {{ leaveTypeLabel(actionTarget.leave_type) }}
          （{{ actionTarget.start_date }} ～ {{ actionTarget.end_date }}）
        </p>
        <div class="form-row">
          <label>備註（選填）</label>
          <textarea v-model="actionComment" rows="3" placeholder="輸入審批備註..."></textarea>
        </div>
        <p v-if="actionError" class="error-msg">{{ actionError }}</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="actionTarget = null">取消</button>
          <button
            :class="actionType === 'approve' ? 'btn-approve-lg' : 'btn-reject-lg'"
            @click="submitAction"
            :disabled="submitting"
          >
            {{ submitting ? '處理中...' : (actionType === 'approve' ? '確認核准' : '確認駁回') }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const activeTab = ref('pending')
const pendingLeaves = ref([])
const historyLeaves = ref([])
const loadingPending = ref(false)
const loadingHistory = ref(false)
const pendingError = ref('')
const historyError = ref('')
const actionTarget = ref(null)
const actionType = ref('approve')
const actionComment = ref('')
const actionError = ref('')
const submitting = ref(false)

const histFilters = ref({ status: '', start_date: '', end_date: '' })

const pendingCount = computed(() => pendingLeaves.value.length)

const leaveTypeLabel = (t) =>
  ({ ANNUAL: '年假', SICK: '病假', PERSONAL: '事假', OTHER: '其他' })[t] ?? t

const statusLabel = (s) =>
  ({ PENDING: '待審批', APPROVED: '已核准', REJECTED: '已駁回' })[s] ?? s

function formatDate(dt) {
  if (!dt) return '—'
  return new Date(dt).toLocaleDateString('zh-TW')
}

async function fetchPending() {
  loadingPending.value = true
  pendingError.value = ''
  try {
    const res = await axios.get(`${API_BASE}/attendance/leaves`, { params: { status: 'PENDING' } })
    pendingLeaves.value = res.data
  } catch (e) {
    pendingError.value = e.response?.data?.detail || '載入失敗'
  } finally {
    loadingPending.value = false
  }
}

async function fetchHistory() {
  loadingHistory.value = true
  historyError.value = ''
  try {
    const params = {}
    if (histFilters.value.status) params.status = histFilters.value.status
    if (histFilters.value.start_date) params.start_date = histFilters.value.start_date
    if (histFilters.value.end_date) params.end_date = histFilters.value.end_date
    const res = await axios.get(`${API_BASE}/attendance/leaves`, { params })
    historyLeaves.value = res.data.filter((r) => r.status !== 'PENDING')
  } catch (e) {
    historyError.value = e.response?.data?.detail || '載入失敗'
  } finally {
    loadingHistory.value = false
  }
}

function openApproveModal(req, type) {
  actionTarget.value = req
  actionType.value = type
  actionComment.value = ''
  actionError.value = ''
}

async function submitAction() {
  if (!actionTarget.value) return
  submitting.value = true
  actionError.value = ''
  try {
    await axios.post(`${API_BASE}/attendance/leaves/${actionTarget.value.id}/approve`, {
      action: actionType.value.toUpperCase(),
      comment: actionComment.value || null,
    })
    actionTarget.value = null
    await fetchPending()
  } catch (e) {
    actionError.value = e.response?.data?.detail || '操作失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchPending()
  fetchHistory()
})
</script>

<style scoped>
h1 { margin-bottom: 16px; }

.tabs {
  display: flex;
  gap: 4px;
  margin-bottom: 20px;
  border-bottom: 2px solid #f0f0f0;
}

.tab {
  padding: 8px 20px;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 14px;
  color: #666;
  position: relative;
  bottom: -2px;
  border-bottom: 2px solid transparent;
}

.tab.active {
  color: #667eea;
  border-bottom-color: #667eea;
  font-weight: 600;
}

.badge-count {
  display: inline-block;
  background: #ff4d4f;
  color: white;
  border-radius: 10px;
  font-size: 11px;
  padding: 1px 6px;
  margin-left: 4px;
}

.filters-card {
  margin-bottom: 16px;
  padding: 16px 20px;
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

.card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  overflow: hidden;
  margin-bottom: 16px;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.data-table th,
.data-table td {
  padding: 12px 16px;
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

.actions { display: flex; gap: 8px; }

.status-badge {
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}
.status-APPROVED { background: #f6ffed; color: #389e0d; }
.status-REJECTED { background: #fff2f0; color: #cf1322; }
.status-PENDING  { background: #fffbe6; color: #d46b08; }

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

.btn-secondary {
  padding: 8px 18px;
  background: #f0f0f0;
  border: 1px solid #ddd;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}

.btn-approve {
  padding: 4px 12px;
  background: #52c41a;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.btn-approve:hover { background: #389e0d; }

.btn-reject {
  padding: 4px 12px;
  background: #ff7875;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.btn-reject:hover { background: #ff4d4f; }

.btn-approve-lg {
  padding: 8px 18px;
  background: #52c41a;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.btn-approve-lg:hover { background: #389e0d; }
.btn-approve-lg:disabled { opacity: 0.6; cursor: not-allowed; }

.btn-reject-lg {
  padding: 8px 18px;
  background: #ff4d4f;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.btn-reject-lg:hover { background: #d9363e; }
.btn-reject-lg:disabled { opacity: 0.6; cursor: not-allowed; }

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 12px;
  padding: 32px;
  width: 480px;
}

.modal-sm { width: 420px; }

.modal h2 { margin-bottom: 12px; font-size: 18px; }
.modal p { margin-bottom: 16px; color: #555; font-size: 14px; }

.form-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 14px;
}

.form-row label {
  font-size: 13px;
  font-weight: 500;
  color: #555;
}

.form-row textarea {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
  resize: vertical;
}

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
  margin-top: 20px;
}

.loading {
  padding: 40px;
  text-align: center;
  color: #999;
}

.error-msg {
  color: #cf1322;
  font-size: 13px;
  padding: 4px 0;
}
</style>