<template>
  <div class="employees">
    <div class="page-header">
      <h1>員工管理</h1>
      <button class="btn-primary" @click="openAddModal">+ 新增員工</button>
    </div>

    <div class="toolbar">
      <input v-model="searchQuery" class="search-input" placeholder="搜尋姓名 / 部門..." />
    </div>

    <div class="card">
      <div v-if="loading" class="loading">載入中...</div>
      <div v-else-if="error" class="error-msg">{{ error }}</div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>姓名</th>
            <th>Email</th>
            <th>部門</th>
            <th>職稱</th>
            <th>角色</th>
            <th>LINE 綁定</th>
            <th>狀態</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredEmployees.length === 0">
            <td colspan="8" class="empty-row">尚無員工資料</td>
          </tr>
          <tr v-for="emp in filteredEmployees" :key="emp.id">
            <td>{{ emp.name }}</td>
            <td>{{ emp.email || '—' }}</td>
            <td>{{ emp.department || '—' }}</td>
            <td>{{ emp.title || '—' }}</td>
            <td><span :class="['badge', `badge-${emp.role}`]">{{ roleLabel(emp.role) }}</span></td>
            <td>
              <span :class="emp.line_user_id ? 'tag-success' : 'tag-muted'">
                {{ emp.line_user_id ? '已綁定' : '未綁定' }}
              </span>
            </td>
            <td>
              <span :class="emp.is_active ? 'tag-success' : 'tag-danger'">
                {{ emp.is_active ? '在職' : '停用' }}
              </span>
            </td>
            <td class="actions">
              <button class="btn-sm" @click="openEditModal(emp)">編輯</button>
              <button class="btn-sm btn-danger" @click="confirmDelete(emp)">刪除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Add / Edit Modal -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <h2>{{ editTarget ? '編輯員工' : '新增員工' }}</h2>
        <form @submit.prevent="submitForm">
          <div class="form-row">
            <label>姓名 *</label>
            <input v-model="form.name" required placeholder="王小明" />
          </div>
          <div class="form-row">
            <label>Email</label>
            <input v-model="form.email" type="email" placeholder="user@example.com" />
          </div>
          <div class="form-row" v-if="!editTarget">
            <label>密碼</label>
            <input v-model="form.password" type="password" placeholder="初始密碼" />
          </div>
          <div class="form-row">
            <label>部門</label>
            <input v-model="form.department" placeholder="業務部" />
          </div>
          <div class="form-row">
            <label>職稱</label>
            <input v-model="form.title" placeholder="專員" />
          </div>
          <div class="form-row">
            <label>角色</label>
            <select v-model="form.role">
              <option value="employee">員工</option>
              <option value="manager">主管</option>
              <option value="admin">管理員</option>
            </select>
          </div>
          <div class="form-row">
            <label>LINE User ID</label>
            <input v-model="form.line_user_id" placeholder="Uxxxxxxxx" />
          </div>
          <div class="form-row" v-if="editTarget">
            <label>狀態</label>
            <select v-model="form.is_active">
              <option :value="true">在職</option>
              <option :value="false">停用</option>
            </select>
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
        <p>確定要刪除員工 <strong>{{ deleteTarget.name }}</strong> 嗎？此操作無法復原。</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="deleteTarget = null">取消</button>
          <button class="btn-danger-lg" @click="deleteEmployee" :disabled="submitting">刪除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const employees = ref([])
const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const showModal = ref(false)
const editTarget = ref(null)
const deleteTarget = ref(null)
const submitting = ref(false)
const formError = ref('')

const emptyForm = () => ({
  name: '',
  email: '',
  password: '',
  department: '',
  title: '',
  role: 'employee',
  line_user_id: '',
  is_active: true,
})
const form = ref(emptyForm())

const filteredEmployees = computed(() => {
  const q = searchQuery.value.toLowerCase()
  if (!q) return employees.value
  return employees.value.filter(
    (e) =>
      e.name.toLowerCase().includes(q) ||
      (e.department || '').toLowerCase().includes(q),
  )
})

const roleLabel = (role) =>
  ({ admin: '管理員', manager: '主管', employee: '員工' })[role] ?? role

async function fetchEmployees() {
  loading.value = true
  error.value = ''
  try {
    const res = await axios.get(`${API_BASE}/employees`)
    employees.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入員工資料失敗'
  } finally {
    loading.value = false
  }
}

function openAddModal() {
  editTarget.value = null
  form.value = emptyForm()
  formError.value = ''
  showModal.value = true
}

function openEditModal(emp) {
  editTarget.value = emp
  form.value = {
    name: emp.name,
    email: emp.email || '',
    password: '',
    department: emp.department || '',
    title: emp.title || '',
    role: emp.role,
    line_user_id: emp.line_user_id || '',
    is_active: emp.is_active,
  }
  formError.value = ''
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  editTarget.value = null
}

async function submitForm() {
  submitting.value = true
  formError.value = ''
  try {
    const payload = { ...form.value }
    if (!payload.line_user_id) payload.line_user_id = null
    if (!payload.email) payload.email = null
    if (editTarget.value) {
      await axios.put(`${API_BASE}/employees/${editTarget.value.id}`, payload)
    } else {
      await axios.post(`${API_BASE}/employees`, payload)
    }
    closeModal()
    await fetchEmployees()
  } catch (e) {
    formError.value = e.response?.data?.detail || '操作失敗，請再試一次'
  } finally {
    submitting.value = false
  }
}

function confirmDelete(emp) {
  deleteTarget.value = emp
}

async function deleteEmployee() {
  if (!deleteTarget.value) return
  submitting.value = true
  try {
    await axios.delete(`${API_BASE}/employees/${deleteTarget.value.id}`)
    deleteTarget.value = null
    await fetchEmployees()
  } catch (e) {
    error.value = e.response?.data?.detail || '刪除失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(fetchEmployees)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.toolbar {
  margin-bottom: 16px;
}

.search-input {
  padding: 8px 14px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
  width: 280px;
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

.badge {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}
.badge-admin { background: #fff0f6; color: #c41d7f; }
.badge-manager { background: #e6f7ff; color: #0958d9; }
.badge-employee { background: #f6ffed; color: #389e0d; }

.tag-success { color: #389e0d; font-weight: 500; }
.tag-muted { color: #999; }
.tag-danger { color: #cf1322; font-weight: 500; }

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
  padding: 8px 0;
}
</style>