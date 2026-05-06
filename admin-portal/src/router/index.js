import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

import LoginView from '@/views/LoginView.vue'
import MainLayout from '@/layouts/MainLayout.vue'
import DashboardView from '@/views/DashboardView.vue'
import EmployeesView from '@/views/EmployeesView.vue'
import AttendanceRecordsView from '@/views/AttendanceRecordsView.vue'
import LocationsView from '@/views/LocationsView.vue'
import LeaveRequestsView from '@/views/LeaveRequestsView.vue'
import ApprovalChainsView from '@/views/ApprovalChainsView.vue'
import KnowledgeBaseView from '@/views/KnowledgeBaseView.vue'
import FAQView from '@/views/FAQView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: LoginView,
      meta: { public: true },
    },
    {
      path: '/',
      component: MainLayout,
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          name: 'dashboard',
          component: DashboardView,
        },
        {
          path: 'employees',
          name: 'employees',
          component: EmployeesView,
          meta: { requiresAdmin: true },
        },
        {
          path: 'attendance',
          name: 'attendance',
          component: AttendanceRecordsView,
        },
        {
          path: 'locations',
          name: 'locations',
          component: LocationsView,
          meta: { requiresAdmin: true },
        },
        {
          path: 'leaves',
          name: 'leaves',
          component: LeaveRequestsView,
        },
        {
          path: 'approval-chains',
          name: 'approval-chains',
          component: ApprovalChainsView,
          meta: { requiresAdmin: true },
        },
        {
          path: 'knowledge',
          name: 'knowledge',
          component: KnowledgeBaseView,
          meta: { requiresAdmin: true },
        },
        {
          path: 'faq',
          name: 'faq',
          component: FAQView,
          meta: { requiresAdmin: true },
        },
      ],
    },
  ],
})

// Navigation guard
router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()

  // Check if route requires authentication
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next('/login')
    return
  }

  // Check if route requires admin
  if (to.meta.requiresAdmin && !authStore.isAdmin) {
    next('/')
    return
  }

  // Redirect to dashboard if already logged in
  if (to.meta.public && authStore.isAuthenticated) {
    next('/')
    return
  }

  next()
})

export default router