<script setup lang="ts">
import type { Stock } from '@/api/finance'
import { onMounted, ref, shallowRef } from 'vue'
import { readMarketSnapshot, writeMarketSnapshot } from '@/utils/market-cache'
import { getAllUserStockData, getAnnualMetricTrends, getDailyBasic, getFinaIndicator, getIndexMember, getStockBasicAll, getStockCompany } from '@/api/finance'
import StockListTable from '@/components/StockListTable.vue'
const stockList = shallowRef<Stock[]>([]), loading = ref(false), loadingTrends = ref(false), status = ref(''), cachedAt = ref('')
// IndexedDB accommodates the full market payload; Web Storage's small
// quota otherwise silently defeats caching after enrichment.
async function saveCache() {
  const at = Date.now()
  try { await writeMarketSnapshot({ at, rows: stockList.value }); cachedAt.value = new Date(at).toLocaleString() }
  catch { status.value = [status.value, '本机缓存不可用，刷新时将重新加载。'].filter(Boolean).join(' ') }
}
const sortRows = (rows: Stock[]) => [...rows].sort((a,b) => (a.l1Code || '').localeCompare(b.l1Code || '') || (a.l2Code || '').localeCompare(b.l2Code || '') || (a.l3Code || '').localeCompare(b.l3Code || '') || a.tsCode.localeCompare(b.tsCode))
async function loadData() {
  if (loading.value) return
  loading.value = true; status.value = ''
  try {
    // Render identities first. Enrichment failures do not blank the market.
    const basic = await getStockBasicAll()
    const previous = new Map(stockList.value.map(s => [s.tsCode, s]))
    stockList.value = basic.data.map(s => ({...previous.get(s.tsCode), ...s}))
    const today = new Date()
    const date = `${today.getFullYear()}${String(today.getMonth()+1).padStart(2,'0')}${String(today.getDate()).padStart(2,'0')}`
    const results = await Promise.allSettled([getIndexMember(), getStockCompany(), getFinaIndicator({endDate: date}), getDailyBasic({tradeDate: date}), getAllUserStockData(), getAnnualMetricTrends({years:10})])
    const maps = results.map(res => new Map(res.status === 'fulfilled' ? res.value.data.map((s:any) => [s.tsCode, s]) : []))
    stockList.value = sortRows(stockList.value.map(s => {
      const [industry, company, finance, daily, user, trend] = maps.map(m => m.get(s.tsCode))
      return { ...s, ...company, ...industry, ...finance, ...daily, ...user, annualMetrics: trend?.annualMetrics ?? s.annualMetrics, name:s.name, tsCode:s.tsCode, totalMv: daily?.totalMv != null ? Number((daily.totalMv/10000).toFixed(2)) : s.totalMv }
    }))
    if (results.some(r => r.status === 'rejected')) status.value = '部分资料加载失败，已显示可用数据，可点击更新重试。'
    await saveCache()
  } catch { status.value = '列表更新失败，已保留可用缓存。请检查后端服务后重试。' }
  finally { loading.value = false }
}
async function loadTrends() {
  loadingTrends.value = true
  try { const res = await getAnnualMetricTrends({years:10}); const map = new Map(res.data.map(s => [s.tsCode,s.annualMetrics])); stockList.value = stockList.value.map(s => ({...s,annualMetrics:map.get(s.tsCode)})); await saveCache() }
  catch { status.value = '十年趋势加载失败，请重试' }
  finally { loadingTrends.value = false }
}
onMounted(async () => {
  try {
    const cached = await readMarketSnapshot()
    if (cached) {
      stockList.value = cached.rows
      cachedAt.value = new Date(cached.at).toLocaleString()
      if (cached.rows.some(row => !row.annualMetrics)) await loadTrends()
      return
    }
  } catch {}
  await loadData()
})
</script>
<template><main class="stock-list"><header><router-link to="/">← 研究首页</router-link><h1>股票列表</h1><div><button :disabled="loading" @click="loadData">{{ loading ? '更新中…' : '更新列表' }}</button><button :disabled="loadingTrends || !stockList.length" @click="loadTrends">{{ loadingTrends ? '趋势加载中…' : '重载十年趋势' }}</button></div></header><p>{{ stockList.length }} 只股票 · {{ cachedAt ? `缓存更新于 ${cachedAt}（15 分钟内刷新复用）` : '正在加载基础资料与十年趋势' }}。行情取本地库不晚于今天的最近交易日，财务指标取每只股票最近报告期。</p><p v-if="status" role="alert">{{ status }}</p><div class="grid"><StockListTable :data="stockList" /></div></main></template>
<style scoped>.stock-list{padding:24px;height:100vh;box-sizing:border-box;display:flex;flex-direction:column;color:#102a43}header{display:flex;align-items:center;gap:24px;flex-wrap:wrap}header h1{font-size:24px}header div{margin-left:auto;display:flex;gap:12px}a{color:#0f766e}button{background:white;color:#0f766e;border:1px solid #cbd5e1;border-radius:8px;padding:10px 16px;cursor:pointer}p{font-size:13px;color:#64748b}.grid{flex:1;min-height:0}</style>
