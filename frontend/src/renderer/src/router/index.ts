// 路由配置：3 个主要页面
import { createRouter, createWebHashHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/dashboard' // 默认跳到仪表盘
  },
  {
    path: '/dashboard',
    name: 'dashboard',
    component: () => import('../views/DashboardView.vue') // 统计页
  },
  {
    path: '/focus',
    name: 'focus',
    component: () => import('../views/FocusView.vue') // 专注计时页
  },
  {
    path: '/settings',
    name: 'settings',
    component: () => import('../views/SettingsView.vue') // 设置页
  }
]

// 使用 Hash 路由（更适合 Electron，本地文件不会 404）
export const router = createRouter({
  history: createWebHashHistory(),
  routes
})



