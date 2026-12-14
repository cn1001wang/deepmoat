<script setup lang="ts">
import type { MainBusinessPoint } from '@/api/finance'
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps<{ rows: MainBusinessPoint[] }>()
const chartEl = ref<HTMLElement | null>(null)
const dimension = ref<'P' | 'D' | 'I'>('P')
const mode = ref<'report' | 'history'>('report')
const selectedPeriod = ref('')
let chart: echarts.ECharts | null = null
const dimensions = [{ key: 'P', label: '产品' }, { key: 'D', label: '地区' }, { key: 'I', label: '行业' }] as const
const colors = ['#2563eb', '#7c3aed', '#0891b2', '#e69f00', '#093', '#ee2500', '#64748b', '#14b8a6']

const dimensionRows = computed(() => props.rows.filter(row => row.type === dimension.value))
const periods = computed(() => [...new Set(dimensionRows.value.map(row => row.period))].filter(Boolean).sort())
const currentPeriod = computed(() => selectedPeriod.value || periods.value.at(-1) || '')
const reportRows = computed(() => dimensionRows.value.filter(row => row.period === currentPeriod.value && row.sales != null).sort((a, b) => (b.sales || 0) - (a.sales || 0)))
const hasDimension = (key: string) => props.rows.some(row => row.type === key)

function chooseDimension(key: 'P' | 'D' | 'I') {
  dimension.value = key
  selectedPeriod.value = [...new Set(props.rows.filter(row => row.type === key).map(row => row.period))].sort().at(-1) || ''
}

function chartOption(): echarts.EChartsOption {
  if (mode.value === 'report') {
    return {
      color: colors,
      tooltip: { trigger: 'axis', valueFormatter: value => `${(Number(value) / 1e8).toFixed(2)} 亿` },
      grid: { left: 120, right: 48, top: 16, bottom: 28 },
      xAxis: { type: 'value', position: 'top', axisLabel: { formatter: (value: number) => `${(value / 1e8).toFixed(0)}亿` } },
      yAxis: { type: 'category', data: reportRows.value.map(row => row.item).reverse(), axisLabel: { width: 108, overflow: 'truncate' } },
      series: [{ type: 'bar', data: reportRows.value.map(row => row.sales).reverse(), itemStyle: { color: '#2563eb', borderRadius: [0, 5, 5, 0] }, label: { show: true, position: 'right', formatter: ({ value }: any) => `${(Number(value) / 1e8).toFixed(1)}亿` } }],
    }
  }
  const totals = new Map(periods.value.map(period => [period, dimensionRows.value.filter(row => row.period === period).reduce((sum, row) => sum + (row.sales || 0), 0)]))
  const rankedItems = [...new Set(dimensionRows.value.map(row => row.item))].map(item => ({ item, total: dimensionRows.value.filter(row => row.item === item).reduce((sum, row) => sum + (row.sales || 0), 0) })).sort((a, b) => b.total - a.total).slice(0, 8).map(row => row.item)
  return {
    color: colors,
    tooltip: { trigger: 'axis' },
    legend: { type: 'scroll', bottom: 0 },
    grid: { left: 52, right: 22, top: 46, bottom: 72 },
    xAxis: { type: 'category', position: 'top', boundaryGap: false, data: periods.value.map(periodLabel), axisLabel: { interval: 0, rotate: periods.value.length > 7 ? 35 : 0 } },
    yAxis: { type: 'value', min: 0, max: 100, axisLabel: { formatter: '{value}%' } },
    series: rankedItems.map(item => ({ name: item, type: 'line', smooth: true, symbolSize: 7, data: periods.value.map(period => { const total = totals.get(period) || 0; const value = dimensionRows.value.find(row => row.period === period && row.item === item)?.sales || 0; return total ? Number((value / total * 100).toFixed(2)) : null }) })),
  }
}

function periodLabel(period: string) {
  const [year, month] = period.split('-')
  return month === '03' ? `${year}Q1` : month === '06' ? `${year}H1` : month === '09' ? `${year}Q3` : month === '12' ? `${year}年` : period
}
async function render() { await nextTick(); if (!chartEl.value) return; chart ||= echarts.init(chartEl.value); chart.setOption(chartOption(), true); chart.resize() }
watch(() => props.rows, () => {
  if (!hasDimension(dimension.value)) dimension.value = dimensions.find(item => hasDimension(item.key))?.key || 'P'
  selectedPeriod.value = periods.value.at(-1) || ''
  render()
}, { deep: true, immediate: true })
watch([dimension, mode, selectedPeriod], render)
onBeforeUnmount(() => chart?.dispose())
</script>

<template>
  <section class="composition">
    <div class="heading"><div><p>BUSINESS MIX</p><h2>收入构成</h2><small>{{ currentPeriod ? `${periodLabel(currentPeriod)}报告期` : '数据期缺失' }} · 左侧较早，右侧最新</small></div><div class="view-tabs"><button :class="{ active: mode === 'report' }" @click="mode = 'report'">单期构成</button><button :class="{ active: mode === 'history' }" @click="mode = 'history'">历史趋势</button></div></div>
    <div class="dimension-tabs"><button v-for="item in dimensions" :key="item.key" :disabled="!hasDimension(item.key)" :class="{ active: dimension === item.key }" @click="chooseDimension(item.key)">{{ item.label }}<small v-if="!hasDimension(item.key)">待同步</small></button></div>
    <div v-if="mode === 'report' && periods.length" class="period-line"><button v-for="period in periods" :key="period" :class="{ active: currentPeriod === period }" @click="selectedPeriod = period"><span />{{ periodLabel(period) }}</button></div>
    <div v-if="dimensionRows.length" ref="chartEl" class="chart" />
    <div v-else class="empty">当前维度数据不足，请同步 fina_mainbz 的 {{ dimension }} 类型。</div>
    <div v-if="mode === 'report' && reportRows.length" class="mix-table"><div v-for="(row, index) in reportRows" :key="`${row.type}-${row.item}`"><span><i :style="{ background: colors[index % colors.length] }" />{{ row.item }}</span><b>{{ row.sales == null ? '--' : `${(row.sales / 1e8).toFixed(2)} 亿` }}</b><em>{{ row.profit == null ? '毛利缺失' : `毛利 ${(row.profit / 1e8).toFixed(2)} 亿` }}</em></div></div>
  </section>
</template>

<style scoped>
.composition{min-width:0;background:#fff;border:1px solid #e2e8f0;border-radius:20px;padding:22px;overflow:hidden}.heading{display:flex;justify-content:space-between;align-items:end;gap:18px}.heading p{margin:0;color:#0f766e;font-size:11px;font-weight:800;letter-spacing:.14em}.heading h2{margin:5px 0;font-size:24px}.heading small{color:#64748b}.view-tabs button{border:1px solid #cbd5e1;background:#fff;padding:8px 12px;cursor:pointer}.view-tabs button:first-child{border-radius:8px 0 0 8px}.view-tabs button:last-child{border-radius:0 8px 8px 0}.view-tabs button.active,.dimension-tabs button.active{background:#102a43;color:#fff;border-color:#102a43}.dimension-tabs{display:flex;gap:8px;margin-top:18px}.dimension-tabs button{border:1px solid #cbd5e1;border-radius:999px;background:#fff;padding:8px 18px;cursor:pointer}.dimension-tabs button:disabled{cursor:not-allowed;opacity:.45}.dimension-tabs small{display:block;font-size:9px}.period-line{display:flex;align-items:flex-start;overflow-x:auto;margin:18px 0 0;padding:0 8px 8px}.period-line:before{content:'';position:absolute}.period-line button{position:relative;min-width:72px;padding:18px 7px 4px;border:0;border-top:2px solid #cbd5e1;background:transparent;color:#64748b;cursor:pointer;white-space:nowrap}.period-line span{position:absolute;top:-6px;left:calc(50% - 5px);width:10px;height:10px;border-radius:50%;background:#cbd5e1}.period-line button.active{color:#102a43;font-weight:800;border-top-color:#102a43}.period-line button.active span{background:#102a43}.chart{height:360px;margin-top:8px}.mix-table{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:#e2e8f0;margin-top:12px}.mix-table>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:5px 12px;background:#fff;padding:12px}.mix-table span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.mix-table i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px}.mix-table em{grid-column:1/-1;color:#64748b;font-size:12px;font-style:normal}.empty{padding:70px 20px;text-align:center;color:#64748b}@media(max-width:680px){.heading{align-items:flex-start;flex-direction:column}.mix-table{grid-template-columns:1fr}.dimension-tabs{flex-wrap:wrap}}
</style>
