<template>
  <div class="error-view">
    <div class="error-icon">⚠️</div>
    <h1>無法開啟頁面</h1>
    <p>{{ message }}</p>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const message = ref('請在 LINE 應用程式中開啟此頁面')

onMounted(() => {
  const isInLine = navigator.userAgent.includes('Line')
  if (isInLine) {
    message.value = '發生錯誤，請關閉後重新開啟'
  }
})
</script>

<style scoped>
.error-view {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  text-align: center;
}

.error-icon {
  font-size: 64px;
  margin-bottom: 20px;
}

h1 {
  font-size: 24px;
  margin-bottom: 12px;
  color: #333;
}

p {
  color: #666;
  line-height: 1.6;
}
</style>