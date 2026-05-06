<template>
  <div class="locations">
    <div class="page-header">
      <h1>打卡地點設定</h1>
      <button class="btn-primary" @click="openAddModal">+ 新增地點</button>
    </div>

    <div class="card">
      <div v-if="loading" class="loading">載入中...</div>
      <div v-else-if="error" class="error-msg">{{ error }}</div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>名稱</th>
            <th>緯度</th>
            <th>經度</th>
            <th>允許半徑（公尺）</th>
            <th>適用對象</th>
            <th>狀態</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="locations.length === 0">
            <td colspan="7" class="empty-row">尚無地點設定</td>
          </tr>
          <tr v-for="loc in locations" :key="loc.id">
            <td>{{ loc.name }}</td>
            <td>{{ loc.lat }}</td>
            <td>{{ loc.lng }}</td>
            <td>{{ loc.radius_meters }} m</td>
            <td>{{ loc.user_id ? `員工 #${loc.user_id}` : '全公司' }}</td>
            <td>
              <span :class="loc.is_active ? 'tag-success' : 'tag-muted'">
                {{ loc.is_active ? '啟用' : '停用' }}
              </span>
            </td>
            <td class="actions">
              <button class="btn-sm" @click="openEditModal(loc)">編輯</button>
              <button class="btn-sm btn-danger" @click="confirmDelete(loc)">刪除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Add / Edit Modal -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <h2>{{ editTarget ? '編輯地點' : '新增打卡地點' }}</h2>

        <div class="coord-hint">
          <p>💡 直接輸入座標，或使用瀏覽器定位取得目前位置。</p>
          <button type="button" class="btn-locate" @click="getCurrentLocation" :disabled="locating">
            {{ locating ? '定位中...' : '📍 取得目前位置' }}
          </button>
          <p v-if="locateError" class="error-msg">{{ locateError }}</p>
        </div>

        <form @submit.prevent="submitForm">
          <div class="form-row">
            <label>名稱 *</label>
            <input v-model="form.name" required placeholder="公司總部" />
          </div>
          <div class="form-row-2col">
            <div class="form-row">
              <label>緯度 *</label>
              <input v-model.number="form.lat" type="number" step="any" required placeholder="25.033" />
            </div>
            <div class="form-row">
              <label>經度 *</label>
              <input v-model.number="form.lng" type="number" step="any" required placeholder="121.565" />
            </div>
          </div>
          <div class="form-row">
            <label>允許半徑（公尺）*</label>
            <input v-model.number="form.radius_meters" type="number" min="10" max="5000" required />
          </div>
          <div class="form-row">
            <label>適用員工 ID（留空 = 全公司）</label>
            <input v-model.number="form.user_id" type="number" placeholder="員工 ID，留空代表全公司" />
          </div>
          <p v-if="formError" class="error-msg">{{ formError }}</p>
          <div class="modal-actions">
            <button type="button" class="btn-secondary" @click="closeModal">取消</button>
            <button type="submit" class="btn-primary" :disabled="submitting">
              {{ submitting ? '儲存中...' : '儲存' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm Modal -->
    <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
      <div class="modal modal-sm">
        <h2>確認刪除</h2>
        <p>確定要刪除地點 <strong>{{ deleteTarget.name }}</strong> 嗎？</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="deleteTarget = null">取消</button>
          <button class="btn-danger-lg" @click="deleteLocation" :disabled="submitting">刪除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const locations = ref([])
const loading = ref(false)
const error = ref('')
const showModal = ref(false)
const editTarget = ref(null)
const deleteTarget = ref(null)
const submitting = ref(false)
const formError = ref('')
const locating = ref(false)
const locateError = ref('')

const emptyForm = () => ({
  name: '',
  lat: null,
  lng: null,
  radius_meters: 100,
  user_id: null,
})
const form = ref(emptyForm())

async function fetchLocations() {
  loading.value = true
  error.value = ''
  try {
    const res = await axios.get(`${API_BASE}/attendance/locations`)
    locations.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入地點失敗'
  } finally {
    loading.value = false
  }
}

function openAddModal() {
  editTarget.value = null
  form.value = emptyForm()
  formError.value = ''
  locateError.value = ''
  showModal.value = true
}

function openEditModal(loc) {
  editTarget.value = loc
  form.value = {
    name: loc.name,
    lat: parseFloat(loc.lat),
    lng: parseFloat(loc.lng),
    radius_meters: loc.radius_meters,
    user_id: loc.user_id || null,
  }
  formError.value = ''
  locateError.value = ''
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  editTarget.value = null
}

function getCurrentLocation() {
  if (!navigator.geolocation) {
    locateError.value = '您的瀏覽器不支援定位功能'
    return
  }
  locating.value = true
  locateError.value = ''
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      form.value.lat = parseFloat(pos.coords.latitude.toFixed(8))
      form.value.lng = parseFloat(pos.coords.longitude.toFixed(8))
      locating.value = false
    },
    (err) => {
      locateError.value = `定位失敗：${err.message}`
      locating.value = false
    },
    { enableHighAccuracy: true, timeout: 10000 },
  )
}

async function submitForm() {
  submitting.value = true
  formError.value = ''
  try {
    const payload = {
      name: form.value.name,
      lat: form.value.lat,
      lng: form.value.lng,
      radius_meters: form.value.radius_meters,
      user_id: form.value.user_id || null,
    }
    if (editTarget.value) {
      await axios.put(`${API_BASE}/attendance/locations/${editTarget.value.id}`, payload)
    } else {
      await axios.post(`${API_BASE}/attendance/locations`, payload)
    }
    closeModal()
    await fetchLocations()
  } catch (e) {
    formError.value = e.response?.data?.detail || '操作失敗'
  } finally {
    submitting.value = false
  }
}

function confirmDelete(loc) {
  deleteTarget.value = loc
}

async function deleteLocation() {
  if (!deleteTarget.value) return
  submitting.value = true
  try {
    await axios.delete(`${API_BASE}/attendance/locations/${deleteTarget.value.id}`)
    deleteTarget.value = null
    await fetchLocations()
  } catch (e) {
    error.value = e.response?.data?.detail || '刪除失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(fetchLocations)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  overflow: hidden;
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

.actions {
  display: flex;
  gap: 8px;
}

.tag-success { color: #389e0d; font-weight: 500; }
.tag-muted { color: #999; }

.coord-hint {
  background: #f6f8ff;
  border: 1px solid #d0d8ff;
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 16px;
  font-size: 13px;
}

.coord-hint p { margin: 0 0 8px; }

.btn-locate {
  padding: 6px 14px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
}
.btn-locate:hover { background: #5a6fd6; }
.btn-locate:disabled { opacity: 0.6; cursor: not-allowed; }

.form-row-2col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.btn-primary {
  padding: 8px 18px;
  background: #667eea;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.btn-primary:hover { background: #5a6fd6; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }

.btn-secondary {
  padding: 8px 18px;
  background: #f0f0f0;
  border: 1px solid #ddd;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}

.btn-sm {
  padding: 4px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  background: white;
}
.btn-sm:hover { background: #f5f5f5; }

.btn-danger {
  padding: 4px 12px;
  background: #ff4d4f;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.btn-danger:hover { background: #d9363e; }

.btn-danger-lg {
  padding: 8px 18px;
  background: #ff4d4f;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.btn-danger-lg:hover { background: #d9363e; }
.btn-danger-lg:disabled { opacity: 0.6; cursor: not-allowed; }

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
  max-height: 90vh;
  overflow-y: auto;
}

.modal-sm { width: 360px; }

.modal h2 {
  margin-bottom: 20px;
  font-size: 18px;
}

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

.form-row input,
.form-row select {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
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