<template>
  <div class="knowledge">
    <div class="page-header">
      <h1>知識庫管理</h1>
      <label class="btn-primary upload-label">
        + 上傳文件
        <input type="file" accept=".pdf,.docx,.txt" @change="handleFileUpload" hidden />
      </label>
    </div>

    <div v-if="uploadStatus" :class="['upload-status', uploadStatus.type]">
      {{ uploadStatus.message }}
    </div>

    <div class="card">
      <div v-if="loading" class="loading">載入中...</div>
      <div v-else-if="error" class="error-msg">{{ error }}</div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>文件名稱</th>
            <th>檔案類型</th>
            <th>處理狀態</th>
            <th>上傳時間</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="documents.length === 0">
            <td colspan="5" class="empty-row">尚未上傳任何文件</td>
          </tr>
          <tr v-for="doc in documents" :key="doc.id">
            <td class="doc-title">{{ doc.title }}</td>
            <td><span class="file-type-badge">{{ doc.file_type }}</span></td>
            <td>
              <span :class="['status-badge', `status-${doc.status}`]">
                {{ statusLabel(doc.status) }}
              </span>
            </td>
            <td>{{ formatDate(doc.created_at) }}</td>
            <td>
              <button class="btn-sm btn-danger" @click="confirmDelete(doc)">刪除</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Delete Confirm Modal -->
    <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
      <div class="modal modal-sm">
        <h2>確認刪除</h2>
        <p>確定要刪除文件 <strong>{{ deleteTarget.title }}</strong>？此操作將同步清除所有向量資料。</p>
        <div class="modal-actions">
          <button class="btn-secondary" @click="deleteTarget = null">取消</button>
          <button class="btn-danger-lg" @click="deleteDocument" :disabled="submitting">刪除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const documents = ref([])
const loading = ref(false)
const error = ref('')
const deleteTarget = ref(null)
const submitting = ref(false)
const uploadStatus = ref(null)

const statusLabel = (s) =>
  ({ PROCESSING: '處理中', READY: '就緒', FAILED: '失敗' })[s] ?? s

function formatDate(dt) {
  if (!dt) return '—'
  return new Date(dt).toLocaleString('zh-TW', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

async function fetchDocuments() {
  loading.value = true
  error.value = ''
  try {
    const res = await axios.get(`${API_BASE}/knowledge/documents`)
    documents.value = res.data
  } catch (e) {
    error.value = e.response?.data?.detail || '載入文件失敗'
  } finally {
    loading.value = false
  }
}

async function handleFileUpload(event) {
  const file = event.target.files[0]
  if (!file) return

  const MAX_SIZE = 10 * 1024 * 1024
  if (file.size > MAX_SIZE) {
    uploadStatus.value = { type: 'error', message: '檔案大小不能超過 10MB' }
    return
  }

  const formData = new FormData()
  formData.append('file', file)

  uploadStatus.value = { type: 'info', message: `上傳中：${file.name}...` }

  try {
    await axios.post(`${API_BASE}/knowledge/documents`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    uploadStatus.value = { type: 'success', message: `✓ ${file.name} 上傳成功，正在處理...` }
    await fetchDocuments()
  } catch (e) {
    uploadStatus.value = {
      type: 'error',
      message: e.response?.data?.detail || '上傳失敗，請再試一次',
    }
  }

  event.target.value = ''
  setTimeout(() => { uploadStatus.value = null }, 5000)
}

function confirmDelete(doc) {
  deleteTarget.value = doc
}

async function deleteDocument() {
  if (!deleteTarget.value) return
  submitting.value = true
  try {
    await axios.delete(`${API_BASE}/knowledge/documents/${deleteTarget.value.id}`)
    deleteTarget.value = null
    await fetchDocuments()
  } catch (e) {
    error.value = e.response?.data?.detail || '刪除失敗'
  } finally {
    submitting.value = false
  }
}

onMounted(fetchDocuments)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.upload-label {
  cursor: pointer;
  display: inline-block;
}

.upload-status {
  margin-bottom: 16px;
  padding: 10px 16px;
  border-radius: 8px;
  font-size: 14px;
}

.upload-status.info    { background: #e6f7ff; color: #0958d9; }
.upload-status.success { background: #f6ffed; color: #389e0d; }
.upload-status.error   { background: #fff2f0; color: #cf1322; }

.card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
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

.doc-title { font-weight: 500; }

.file-type-badge {
  padding: 2px 8px;
  background: #f0f0f0;
  border-radius: 4px;
  font-size: 12px;
  text-transform: uppercase;
  font-weight: 600;
  color: #555;
}

.status-badge {
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 600;
}
.status-READY      { background: #f6ffed; color: #389e0d; }
.status-PROCESSING { background: #fff7e6; color: #d46b08; }
.status-FAILED     { background: #fff2f0; color: #cf1322; }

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
  width: 420px;
}

.modal-sm { width: 400px; }

.modal h2 { margin-bottom: 12px; font-size: 18px; }
.modal p  { margin-bottom: 20px; color: #555; font-size: 14px; }

.modal-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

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