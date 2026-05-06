import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5174,
    // 給 LINE 使用時，務必允許你的網域，否則會被 Vite 的安全機制阻擋
    allowedHosts: [
      'liffattengo.aurateach.cc'
    ],
  },
})