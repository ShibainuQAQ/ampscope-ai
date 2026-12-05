import { createRouter, createWebHistory } from 'vue-router'
import HistoryDetailView from '../views/HistoryDetailView.vue'
import HistoryView from '../views/HistoryView.vue'
import ReportView from '../views/ReportView.vue'
import WorkbenchView from '../views/WorkbenchView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'workbench',
      component: WorkbenchView,
    },
    {
      path: '/history',
      name: 'history',
      component: HistoryView,
    },
    {
      path: '/history/:id(\\d+)',
      name: 'history-detail',
      component: HistoryDetailView,
    },
    {
      path: '/report/:id(\\d+)',
      name: 'report',
      component: ReportView,
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

export default router
