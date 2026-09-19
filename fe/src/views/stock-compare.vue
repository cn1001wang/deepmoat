<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import StockSearch from '@/components/StockSearch.vue'
import { getFinanceCard, type FinanceCardResponse, type FinanceCardPoint } from '@/api/finance'
import type { StockSuggestion } from '@/api/research'
const route = useRoute()
const cards = ref<FinanceCardResponse[]>([]), pending = ref<string[]>([]), error = ref(''), period = ref('')
const commonPeriods = computed(() => {
  if (!cards.value.length) return []
  return cards.value[0]!.financeSeries.filter(p=>p.period.endsWith('-12-31') && cards.value.every(c=>c.financeSeries.some(s=>s.period===p.period))).map(p=>p.period).sort().reverse()
})
const resolvedPeriod = computed(() => commonPeriods.value.includes(period.value) ? period.value : commonPeriods.value[0])
const rows = computed(() => cards.value.map(c=>({code:c.tsCode,name:c.stock?.name || c.tsCode,industry:c.industry?.l3Name || c.stock?.industry,point:c.financeSeries.find(p=>p.period===resolvedPeriod.value),latestPrice:c.valuationSeries.at(-1)})))
function number(v: number|null|undefined, percent=false) { return v==null ? '缺失' : `${(percent?v:v/1e8).toFixed(2)}${percent?'%':' 亿'}` }
function cashRatio(p?: FinanceCardPoint) { return p?.operatingCashFlow!=null && p.nIncome!=null && p.nIncome>0 ? `${(p.operatingCashFlow/p.nIncome).toFixed(2)} 倍` : '不适用/缺失' }
async function add(stock: StockSuggestion) {
  if(cards.value.some(c=>c.tsCode===stock.tsCode)||pending.value.includes(stock.tsCode)) return
  if(cards.value.length+pending.value.length>=5) {error.value='最多同时比较 5 家公司';return}
  pending.value.push(stock.tsCode);error.value=''
  try{const res=await getFinanceCard(stock.tsCode,10);cards.value.push(res.data)} catch{error.value=`${stock.name} 加载失败，请重试`} finally{pending.value=pending.value.filter(c=>c!==stock.tsCode)}
}
onMounted(()=>{const codes=String(route.query.codes || '').split(',').filter(c=>/^\d{6}\.(SH|SZ|BJ)$/.test(c)).slice(0,5);codes.forEach(code=>add({tsCode:code,name:code}))})
</script>
<template><main class="compare"><router-link to="/">← 研究首页</router-link><h1>比 · 同业交叉验证</h1><p>选择最多 5 家公司，财务指标统一到共同年报期。比较业务结构相近的公司，异常值回到年报核实。</p><StockSearch @select="add"/><p v-if="pending.length">加载中：{{ pending.join('、') }}</p><p v-if="error" role="alert">{{ error }}</p><div class="chips"><button v-for="card in cards" :key="card.tsCode" @click="cards=cards.filter(c=>c.tsCode!==card.tsCode)">{{ card.stock?.name || card.tsCode }} ×</button></div><label v-if="commonPeriods.length">共同财报期 <select v-model="period"><option value="">最新共同年报</option><option v-for="p in commonPeriods" :key="p" :value="p">{{ p }}</option></select></label><p v-if="cards.length && !commonPeriods.length">没有共同的完整年报期，暂不展示财务比较，请补齐数据或更换公司。</p><div v-if="resolvedPeriod" class="table-wrap"><table><thead><tr><th>指标 · {{ resolvedPeriod }}</th><th v-for="r in rows" :key="r.code"><router-link :to="`/stock/${r.code}`">{{ r.name }}</router-link><small>{{ r.code }} · {{ r.industry }}</small></th></tr></thead><tbody><tr><th>营业收入</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.revenue) }}</td></tr><tr><th>归母净利润</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.netProfit) }}</td></tr><tr><th>毛利率</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.grossMargin,true) }}</td></tr><tr><th>净利率</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.netProfitMargin,true) }}</td></tr><tr><th>ROE</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.roe,true) }}</td></tr><tr><th>经营现金流</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.operatingCashFlow) }}</td></tr><tr><th>实际自由现金流</th><td v-for="r in rows" :key="r.code">{{ number(r.point?.actualFreeCashFlow) }}</td></tr><tr><th>经营现金流 / 合并净利润</th><td v-for="r in rows" :key="r.code">{{ cashRatio(r.point) }}</td></tr></tbody></table></div><section v-if="cards.length"><h2>估值参考 · 分别标明交易日期</h2><p>以下为每家公司本地最近交易日，日期可能不同；先同步到同一交易日，再用于横向估值判断。</p><ul><li v-for="r in rows" :key="r.code">{{ r.name }} · {{ r.latestPrice?.tradeDate || '无行情' }} · PE {{ r.latestPrice?.pe != null && r.latestPrice.pe>0 ? r.latestPrice.pe.toFixed(2) : '不适用/缺失' }} · PB {{ r.latestPrice?.pb?.toFixed(2) || '缺失' }}</li></ul></section><p>比较提示：规模不同不直接排优劣；高 ROE 要结合杠杆，现金转化用多年累计检验。主营构成、审计与行业景气仍需报告和年报支持。</p></main></template>
<style scoped>.compare{max-width:1250px;padding:36px 24px;margin:auto;color:#102a43}a{color:#0f766e}p,li{font-size:14px;color:#64748b;line-height:1.9}.chips{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}.chips button,select{padding:10px;background:white;border:1px solid #cbd5e1;border-radius:8px}.chips button{cursor:pointer}.table-wrap{overflow:auto;margin-top:24px;background:white;border:1px solid #dbe4ee;border-radius:12px}table{border-collapse:collapse;width:100%;min-width:600px}th,td{padding:18px;text-align:left;border-bottom:1px solid #e2e8f0;font-size:14px}thead{background:#eef5f3}small{display:block;color:#64748b;margin-top:8px;font-weight:400}section{margin-top:28px}</style>
