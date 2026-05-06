import { createRouter, createWebHistory } from 'vue-router'
import CheckInView from '@/views/CheckInView.vue'
import ErrorView from '@/views/ErrorView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'check-in',
      component: CheckInView,
    },
    {
      path: '/error',
      name: 'error',
      component: ErrorView,
    },
  ],
})

export default router