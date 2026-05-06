<template>
  <div class="dashboard">
    <h1>儀表板</h1>
    <p>歡迎回來，{{ authStore.user?.name }}！</p>

    <div class="stats-grid">
      <div class="stat-card">
        <h3>今日打卡</h3>
        <p class="stat-value">--</p>
      </div>
      <div class="stat-card">
        <h3>待審批假單</h3>
        <p class="stat-value">--</p>
      </div>
      <div class="stat-card">
        <h3>知識庫文件</h3>
        <p class="stat-value">--</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
</script>

<style scoped>
.dashboard h1 {
  margin-bottom: 10px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 20px;
  margin-top: 30px;
}

.stat-card {
  background: white;
  padding: 24px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.stat-card h3 {
  color: #666;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  color: #667eea;
}
</style>