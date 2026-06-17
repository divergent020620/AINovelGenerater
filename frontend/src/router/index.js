import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('../views/Dashboard.vue'),
  },
  {
    path: '/project/:id/outline',
    name: 'OutlineEditor',
    component: () => import('../views/OutlineEditor.vue'),
  },
  {
    path: '/project/:id/review/:chapterId',
    name: 'ReviewWorkbench',
    component: () => import('../views/ReviewWorkbench.vue'),
  },
  {
    path: '/project/:id/settings',
    name: 'ProjectSettings',
    component: () => import('../views/ProjectSettings.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
