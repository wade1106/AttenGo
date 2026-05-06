<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="logo">
        <h2>AttenGo</h2>
      </div>
      <nav class="nav">
        <router-link to="/" class="nav-item" exact>
          <span class="icon">📊</span>
          <span>儀表板</span>
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/employees" class="nav-item">
          <span class="icon">👥</span>
          <span>員工管理</span>
        </router-link>
        <router-link to="/attendance" class="nav-item">
          <span class="icon">📝</span>
          <span>考勤記錄</span>
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/locations" class="nav-item">
          <span class="icon">📍</span>
          <span>打卡地點</span>
        </router-link>
        <router-link to="/leaves" class="nav-item">
          <span class="icon">📅</span>
          <span>請假管理</span>
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/approval-chains" class="nav-item">
          <span class="icon">🔗</span>
          <span>審批鏈設定</span>
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/knowledge" class="nav-item">
          <span class="icon">📚</span>
          <span>知識庫</span>
        </router-link>
        <router-link v-if="authStore.isAdmin" to="/faq" class="nav-item">
          <span class="icon">❓</span>
          <span>FAQ 管理</span>
        </router-link>
      </nav>
      <div class="user-section">
        <div class="user-info">
          <span>{{ authStore.user?.name }}</span>
          <small>{{ authStore.user?.role }}</small>
        </div>
        <button class="logout-btn" @click="handleLogout">登出</button>
      </div>
    </aside>
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const authStore = useAuthStore()

function handleLogout() {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 260px;
  background: #2c3e50;
  color: white;
  display: flex;
  flex-direction: column;
  position: fixed;
  height: 100vh;
}

.logo {
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.logo h2 {
  font-size: 24px;
  font-weight: 600;
}

.nav {
  flex: 1;
  padding: 20px 0;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  padding: 14px 20px;
  color: rgba(255, 255, 255, 0.8);
  text-decoration: none;
  transition: all 0.2s;
  gap: 12px;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.1);
  color: white;
}

.nav-item.router-link-active {
  background: #667eea;
  color: white;
}

.icon {
  font-size: 20px;
}

.user-section {
  padding: 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.user-info {
  margin-bottom: 12px;
}

.user-info span {
  display: block;
  font-weight: 500;
}

.user-info small {
  color: rgba(255, 255, 255, 0.6);
  text-transform: uppercase;
  font-size: 12px;
}

.logout-btn {
  width: 100%;
  padding: 10px;
  background: rgba(255, 255, 255, 0.1);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.2);
}

.main-content {
  flex: 1;
  margin-left: 260px;
  padding: 30px;
  background: #f5f5f5;
  min-height: 100vh;
}
</style>