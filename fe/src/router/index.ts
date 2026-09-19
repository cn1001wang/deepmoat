import type { RouteRecordRaw } from 'vue-router'
import { createRouter, createWebHistory } from 'vue-router'




const routes: RouteRecordRaw[] = [
  { path: '/methodology', component: () => import('@/views/methodology.vue') },
  { path: '/sync', component: () => import('@/views/sync-center.vue') },
  { path: '/compare', component: () => import('@/views/stock-compare.vue') },
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
  },
  {
    path: '/stock/:tscode',
    name: 'FinanceStock',
    component: () => import('@/views/finanace-stock.vue'),
    props: true,
  },
  {
    path: '/stock/:tscode/card',
    name: 'StockCard',
    redirect: to => `/stock/${to.params.tscode}`,
  },
  {
    path: '/StockList',
    name: 'StockList',
    component: () => import('@/views/stock-list.vue'),
  },
  {
    path: '/Industry',
    name: 'Industry',
    component: () => import('@/views/Industry.vue'),
  },
  {
    path: '/screener',
    name: 'StockScreener',
    component: () => import('@/views/stock-screener.vue'),
  },
  {
    path: '/stock/:tscode/cashflow',
    name: 'CashFlowAnalysis',
    component: () => import('@/views/cashflow-analysis.vue'),
    props: true,
  },
  {
    path: '/stock/:tscode/income',
    name: 'IncomeAnalysis',
    component: () => import('@/views/income-analysis.vue'),
    props: true,
  },
  {
    path: '/stock/:tscode/balance',
    name: 'BalanceAnalysis',
    component: () => import('@/views/balance-analysis.vue'),
    props: true,
  },
  {
    path: '/stock/:tscode/ai-valuation',
    name: 'AiValuation',
    component: () => import('@/views/ai-valuation.vue'),
    props: true,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
