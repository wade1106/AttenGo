<template>
  <div class="faq">
    <div class="page-header">
      <h1>FAQ 管理</h1>
      <button class="btn-primary" @click="openAddModal">+ 新增 FAQ</button>
    </div>

    <div class="toolbar">
      <input v-model="searchQuery" class="search-input" placeholder="搜尋問題..." />
    </div>

    <div class="card">
      <div v-if="loading" class="loading">載入中...</div>
      <div v-else-if="error" class="error-msg">{{ error }}</div>
      <div v-else>
        <div v-if="filteredFaqs.length === 0" class="empty-row">尚無 FAQ 資料</div>
        <div v-for="faq in filteredFaqs" :key="faq.id" class="faq-item">
          <div class="faq-content">
            <div class="faq-question">Q: {{ faq.question }}</div>
            <div class="faq-answer">A: {{ faq.answer }}</div>
          </div>
          <div class="faq-actions">
            <button class="btn-sm" @click="openEditModal(faq)">編輯</button>
            <button class="btn-sm btn-danger" @click="confirmDelete(faq)">刪除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Add / Edit Modal -->
    <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
      <div class="modal">
        <h2>{{ editTarget ? '編輯 FAQ' : '新增 FAQ' }}</h2>
        <form @submit.prevent="submitForm">
          <div class="form-row">
            <label>問題 *</label>
            <textarea v-model="form.question" required rows="2" placeholder="常見問題內容..." />
          </div>
          <div class="form-row">
            <label>答案 *</label>
            <textarea v-model="form.answer" required rows="5" placeholder="對應的解答..." />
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
        <p>確定要刪除此 FAQ 嗎？向量資料也將一併清除。</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="deleteTarget = null">取消</button>
          <button class="btn-danger-lg" @click="deleteFaq" :disabled="submitting">刪除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const faqs = ref([])
const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const showModal = ref(false)
const editTarget = ref(null)
const deleteTarget = ref(null)
const submitting = ref(false)
const formError = ref('')

const form = ref({ question: '', answer: '' })

const filteredFaqs = computed(() => {
  const q = searchQuery.value.toLowerCase()
  if (!q) return faqs.value
  return faqs.value.filter(
    (f) => f.question.toLowerCase().includes(q) || f.answer.toLowerCase().includes(q),
  )
})

async function fetchFaqs() {
  loading.value = true
  error.value = ''
  try {
    const res = await axios.get(`${API_BASE}/knowledge/faqs`)
    faqs.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入 FAQ 失敗'
  } finally {
    loading.value = false
  }
}

function openAddModal() {
  editTarget.value = null
  form.value = { question: '', answer: '' }
  formError.value = ''
  showModal.value = true
}

function openEditModal(faq) {
  editTarget.value = faq
  form.value = { question: faq.question, answer: faq.answer }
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
    if (editTarget.value) {
      await axios.put(`${API_BASE}/knowledge/faqs/${editTarget.value.id}`, form.value)
    } else {
      await axios.post(`${API_BASE}/knowledge/faqs`, form.value)
    }
    closeModal()
    await fetchFaqs()
  } catch (e) {
    formError.value = e.response?.data?.detail || '操作失敗'
  } finally {
    submitting.value = false
  }
}

function confirmDelete(faq) {
  deleteTarget.value = faq
}

async function deleteFaq() {
  if (!deleteTarget.value) return
  submitting.value = true
  try {
    await axios.delete(`${API_BASE}/knowledge/faqs/${deleteTarget.value.id}`)
    deleteTarget.value = null
    await fetchFaqs()
  } catch (e) {
    error.value = e.response?.data?.detail || '刪除失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(fetchFaqs)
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
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
  overflow: hidden;
}

.faq-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
  gap: 16px;
}

.faq-item:last-child { border-bottom: none; }

.faq-content { flex: 1; }

.faq-question {
  font-weight: 600;
  color: #333;
  margin-bottom: 6px;
  font-size: 14px;
}

.faq-answer {
  color: #666;
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
}

.faq-actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.empty-row {
  padding: 48px;
  text-align: center;
  color: #999;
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
  color: #cf1322;
  border-color: #ffb3b3;
}
.btn-danger:hover { background: #fff2f0; }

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
  width: 560px;
  max-height: 90vh;
  overflow-y: auto;
}

.modal-sm { width: 400px; }

.modal h2 { margin-bottom: 20px; font-size: 18px; }
.modal p  { margin-bottom: 20px; color: #555; }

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

.form-row textarea {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
  resize: vertical;
  line-height: 1.5;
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