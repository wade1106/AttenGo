<template>
  <div class="approval-chains">
    <div class="page-header">
      <h1>審批鏈設定</h1>
      <button class="btn-primary" @click="openAddModal">+ 新增審批鏈</button>
    </div>

    <div v-if="loading" class="loading">載入中...</div>
    <div v-else-if="error" class="error-msg">{{ error }}</div>

    <div v-else class="chains-list">
      <div v-if="chains.length === 0" class="empty-state">
        尚未建立審批鏈。新增審批鏈以設定多層請假審批流程。
      </div>
      <div v-for="chain in chains" :key="chain.id" class="chain-card">
        <div class="chain-header">
          <div>
            <h3>{{ chain.name }}</h3>
            <span :class="chain.is_active ? 'tag-success' : 'tag-muted'">
              {{ chain.is_active ? '啟用中' : '已停用' }}
            </span>
          </div>
          <div class="chain-actions">
            <button class="btn-sm" @click="openEditModal(chain)">編輯</button>
            <button class="btn-sm btn-danger" @click="confirmDelete(chain)">刪除</button>
          </div>
        </div>

        <!-- Steps -->
        <div class="steps">
          <div v-if="!chain.steps || chain.steps.length === 0" class="no-steps">
            尚未設定審批步驟
          </div>
          <div v-for="(step, idx) in chain.steps" :key="step.id" class="step-item">
            <div class="step-number">{{ idx + 1 }}</div>
            <div class="step-info">
              <span v-if="step.approver_type === 'SPECIFIC_USER'" class="step-type">
                指定人員：{{ step.approver_user_name || `使用者 #${step.approver_user_id}` }}
              </span>
              <span v-else class="step-type">
                角色：{{ roleLabel(step.approver_role) }}
              </span>
            </div>
            <div class="step-arrow" v-if="idx < chain.steps.length - 1">→</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Add / Edit Chain Modal -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <h2>{{ editTarget ? '編輯審批鏈' : '新增審批鏈' }}</h2>
        <form @submit.prevent="submitForm">
          <div class="form-row">
            <label>審批鏈名稱 *</label>
            <input v-model="form.name" required placeholder="標準請假審批流程" />
          </div>

          <!-- Steps Editor -->
          <div class="steps-editor">
            <div class="steps-header">
              <label>審批步驟</label>
              <button type="button" class="btn-add-step" @click="addStep">+ 新增步驟</button>
            </div>

            <div v-for="(step, idx) in form.steps" :key="idx" class="step-edit-row">
              <span class="step-num">{{ idx + 1 }}</span>
              <select v-model="step.approver_type">
                <option value="ROLE">依角色</option>
                <option value="SPECIFIC_USER">指定人員</option>
              </select>
              <select v-if="step.approver_type === 'ROLE'" v-model="step.approver_role">
                <option value="manager">主管</option>
                <option value="admin">管理員</option>
              </select>
              <input
                v-if="step.approver_type === 'SPECIFIC_USER'"
                v-model.number="step.approver_user_id"
                type="number"
                placeholder="員工 ID"
              />
              <button type="button" class="btn-remove-step" @click="removeStep(idx)">✕</button>
            </div>

            <div v-if="form.steps.length === 0" class="no-steps-hint">
              點擊「新增步驟」設定審批層級
            </div>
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

    <!-- Delete Confirm -->
    <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
      <div class="modal modal-sm">
        <h2>確認刪除</h2>
        <p>確定要刪除審批鏈 <strong>{{ deleteTarget.name }}</strong> 嗎？</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="deleteTarget = null">取消</button>
          <button class="btn-danger-lg" @click="deleteChain" :disabled="submitting">刪除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const chains = ref([])
const loading = ref(false)
const error = ref('')
const showModal = ref(false)
const editTarget = ref(null)
const deleteTarget = ref(null)
const submitting = ref(false)
const formError = ref('')

const emptyForm = () => ({ name: '', steps: [] })
const form = ref(emptyForm())

const roleLabel = (r) => ({ manager: '主管', admin: '管理員' })[r] ?? r

async function fetchChains() {
  loading.value = true
  error.value = ''
  try {
    const res = await axios.get(`${API_BASE}/attendance/approval-chains`)
    chains.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入審批鏈失敗'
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

function openEditModal(chain) {
  editTarget.value = chain
  form.value = {
    name: chain.name,
    steps: (chain.steps || []).map((s) => ({
      approver_type: s.approver_type,
      approver_user_id: s.approver_user_id || null,
      approver_role: s.approver_role || 'manager',
    })),
  }
  formError.value = ''
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  editTarget.value = null
}

function addStep() {
  form.value.steps.push({ approver_type: 'ROLE', approver_role: 'manager', approver_user_id: null })
}

function removeStep(idx) {
  form.value.steps.splice(idx, 1)
}

async function submitForm() {
  submitting.value = true
  formError.value = ''
  try {
    const payload = {
      name: form.value.name,
      steps: form.value.steps.map((s, i) => ({
        step_order: i + 1,
        approver_type: s.approver_type,
        approver_user_id: s.approver_type === 'SPECIFIC_USER' ? s.approver_user_id : null,
        approver_role: s.approver_type === 'ROLE' ? s.approver_role : null,
      })),
    }
    if (editTarget.value) {
      await axios.put(`${API_BASE}/attendance/approval-chains/${editTarget.value.id}`, payload)
    } else {
      await axios.post(`${API_BASE}/attendance/approval-chains`, payload)
    }
    closeModal()
    await fetchChains()
  } catch (e) {
    formError.value = e.response?.data?.detail || '操作失敗'
  } finally {
    submitting.value = false
  }
}

function confirmDelete(chain) {
  deleteTarget.value = chain
}

async function deleteChain() {
  if (!deleteTarget.value) return
  submitting.value = true
  try {
    await axios.delete(`${API_BASE}/attendance/approval-chains/${deleteTarget.value.id}`)
    deleteTarget.value = null
    await fetchChains()
  } catch (e) {
    error.value = e.response?.data?.detail || '刪除失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(fetchChains)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.chains-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.empty-state {
  background: white;
  border-radius: 12px;
  padding: 48px;
  text-align: center;
  color: #999;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.chain-card {
  background: white;
  border-radius: 12px;
  padding: 20px 24px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.chain-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.chain-header h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.chain-actions {
  display: flex;
  gap: 8px;
}

.steps {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.no-steps {
  color: #999;
  font-size: 13px;
}

.step-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.step-number {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #667eea;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.step-info {
  font-size: 13px;
  color: #444;
}

.step-arrow {
  color: #aaa;
  font-size: 18px;
}

.tag-success { color: #389e0d; font-size: 13px; font-weight: 500; }
.tag-muted { color: #999; font-size: 13px; }

.steps-editor {
  border: 1px solid #eee;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.steps-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.steps-header label {
  font-size: 13px;
  font-weight: 500;
  color: #555;
}

.btn-add-step {
  padding: 4px 12px;
  background: #f0f4ff;
  color: #667eea;
  border: 1px solid #c5d0ff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
}

.step-edit-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.step-num {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #667eea;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.step-edit-row select,
.step-edit-row input {
  padding: 6px 10px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 13px;
  flex: 1;
}

.btn-remove-step {
  padding: 4px 8px;
  background: none;
  border: 1px solid #ffb3b3;
  color: #cf1322;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
}

.no-steps-hint {
  color: #aaa;
  font-size: 13px;
  text-align: center;
  padding: 8px;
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

.btn-danger-lg {
  padding: 8px 18px;
  background: #ff4d4f;
  color: white;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
}
.btn-danger-lg:disabled { opacity: 0.6; cursor: not-allowed; }

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal {
  background: white;
  border-radius: 12px;
  padding: 32px;
  width: 520px;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-sm { width: 380px; }

.modal h2 { margin-bottom: 20px; font-size: 18px; }
.modal p { margin-bottom: 16px; color: #555; }

.form-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 16px;
}

.form-row label {
  font-size: 13px;
  font-weight: 500;
  color: #555;
}

.form-row input {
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