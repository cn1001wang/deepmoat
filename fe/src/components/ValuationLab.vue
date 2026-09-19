<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import type { FinanceCardResponse } from '@/api/finance'
import { getDailyBasic } from '@/api/finance'
import { earningsScenarios, validAssumptions } from '@/utils/valuation'
const props = defineProps<{ data: FinanceCardResponse | null }>()
const profit = ref<number|null>(null), shares = ref<number|null>(null), price = ref<number|null>(null), growth = ref(5), pe = ref(20), discount = ref(10), payout = ref(50), margin = ref(25), priceDate = ref(''), error = ref('')
const annual = computed(() => props.data?.financeSeries.filter(p=>p.period.endsWith('-12-31')).at(-1))
let version = 0
watch(() => props.data, async data => {
  const current = ++version
  profit.value = annual.value?.netProfit != null ? annual.value.netProfit/1e8 : null
  shares.value = null; price.value = null; priceDate.value = ''; error.value = ''
  if (!data) return
  const d = new Date(), today = `${d.getFullYear()}${String(d.getMonth()+1).padStart(2,'0')}${String(d.getDate()).padStart(2,'0')}`
  try { const res = await getDailyBasic({tsCode:data.tsCode,tradeDate:today}); if(current !== version) return; const latest=res.data[0]; shares.value=latest?.totalShare!=null ? latest.totalShare/10000 : null; price.value=latest?.close ?? null; priceDate.value=latest?.tradeDate || '' }
  catch { if(current===version) error.value='行情/股本缺失，可手动填入；请核对单位与日期' }
}, { immediate:true })
const assumptions = computed(() => ({
  profit: Number(profit.value), shares: Number(shares.value), price: Number(price.value),
  growth: Number(growth.value), pe: Number(pe.value), discount: Number(discount.value),
  payout: Number(payout.value), margin: Number(margin.value),
}))
const valid = computed(() => validAssumptions(assumptions.value))
const scenarios = computed(() => earningsScenarios(assumptions.value))
</script>
<template><section id="valuation-lab" class="lab"><h2>算 · 盈利情景估值</h2><p>以完整年报盈利为起点，计算未来 5 年分红现值 + 第 5 年盈利 × 退出 PE 的现值。用于检验增长与估值假设；这是盈利情景模型。亏损、强周期、金融企业需另选模型。</p><p>盈利报告期：{{ annual?.period || '缺失' }} · 行情/股本日期：{{ priceDate || '缺失，需手动核实' }}。金额单位：亿元；股本单位：亿股。{{ error }}</p><div class="inputs"><label>归母净利润（亿元）<input v-model.number="profit" type="number" step="0.1"></label><label>总股本（亿股）<input v-model.number="shares" type="number" step="0.01"></label><label>参考股价（元）<input v-model.number="price" type="number" step="0.1"></label><label>年增长率（%，−50 至 50）<input v-model.number="growth" type="number" min="-50" max="50"></label><label>退出 PE（1 至 100）<input v-model.number="pe" type="number" min="1" max="100"></label><label>股权折现率（%，大于 0）<input v-model.number="discount" type="number" min="0.1" max="50" step="0.5"></label><label>分红率（%，0 至 100）<input v-model.number="payout" type="number" min="0" max="100"></label><label>安全边际（%，0 至 80）<input v-model.number="margin" type="number" min="0" max="80"></label></div><p v-if="!valid">请补齐正数盈利、股本、股价，并检查参数范围。</p><div v-else class="scenarios"><article v-for="s in scenarios" :key="s.name"><h3>{{ s.name }}</h3><p>增长 {{ s.g.toFixed(1) }}% · 退出 PE {{ s.m.toFixed(1) }}</p><strong>{{ s.value.toFixed(2) }} 元/股</strong><p>安全边际参考值 {{ s.reference.toFixed(2) }} 元</p><p>相对参考价差 {{ s.gap.toFixed(1) }}%</p></article></div><p>假设：股本不变、净利润可持续、分红有现金支持。模型未单独处理净债务、稀释、回购及非经常损益，结果应与现金流估值及同业交叉核实。</p></section></template>
<style scoped>.lab{margin:32px 0;background:white;padding:28px;border:1px solid #dbe4ee;border-radius:16px}.lab h2{font-size:22px}.lab p{font-size:13px;color:#64748b;line-height:1.8}.inputs{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin:24px 0}label{font-size:13px;color:#334e68}input{box-sizing:border-box;width:100%;margin-top:8px;border:1px solid #cbd5e1;padding:12px;border-radius:8px;font-size:16px}.scenarios{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.scenarios article{background:#edf7f5;border-radius:12px;padding:20px}.scenarios strong{font-size:24px;color:#0f766e}@media(max-width:700px){.inputs{grid-template-columns:1fr 1fr}.scenarios{grid-template-columns:1fr}.lab{padding:20px}}</style>
