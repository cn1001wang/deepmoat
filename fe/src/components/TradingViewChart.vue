<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps<{ tsCode: string }>()
const container = ref<HTMLElement | null>(null)
const range = ref<'5D' | '6M' | '1Y' | '5Y'>('1Y')
const ranges = [
  { value: '5D', label: '5日', interval: '15' },
  { value: '6M', label: '日K', interval: 'D' },
  { value: '1Y', label: '周K', interval: 'W' },
  { value: '5Y', label: '月K', interval: 'M' },
] as const

const symbol = computed(() => {
  const [code, suffix] = props.tsCode.toUpperCase().split('.')
  if (suffix === 'SH') return `SSE:${code}`
  if (suffix === 'SZ') return `SZSE:${code}`
  if (suffix === 'BJ') return `BSE:${code}`
  return code
})

function render() {
  if (!container.value) return
  container.value.innerHTML = ''
  const widget = document.createElement('div')
  widget.className = 'tradingview-widget-container__widget'
  widget.style.height = '100%'
  widget.style.width = '100%'
  container.value.appendChild(widget)
  const selected = ranges.find(item => item.value === range.value)!
  const script = document.createElement('script')
  script.src = 'https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js'
  script.async = true
  script.textContent = JSON.stringify({
    autosize: true,
    symbol: symbol.value,
    interval: selected.interval,
    range: selected.value,
    timezone: 'Asia/Shanghai',
    theme: 'light',
    style: '1',
    locale: 'zh_CN',
    backgroundColor: '#ffffff',
    gridColor: 'rgba(226, 232, 240, 0.7)',
    hide_side_toolbar: true,
    allow_symbol_change: false,
    calendar: false,
    support_host: 'https://www.tradingview.com',
  })
  container.value.appendChild(script)
}

watch([symbol, range], async () => { await nextTick(); render() }, { immediate: true })
onBeforeUnmount(() => { if (container.value) container.value.innerHTML = '' })
</script>

<template>
  <section class="market-chart">
    <div class="chart-toolbar">
      <div><b>价格与成交</b><small>第三方行情 · TradingView</small></div>
      <div class="range-tabs"><button v-for="item in ranges" :key="item.value" :class="{ active: range === item.value }" @click="range = item.value">{{ item.label }}</button></div>
    </div>
    <div ref="container" class="tradingview-widget-container chart-host" />
    <p>行情仅用于观察价格位置与市场反应，不代替基本面判断。不同平台的复权和行情延迟口径可能不同。</p>
  </section>
</template>

<style scoped>
.market-chart{min-width:0;background:#fff;border:1px solid #e2e8f0;border-radius:20px;padding:20px;overflow:hidden}.chart-toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:14px}.chart-toolbar>div:first-child{display:grid;gap:4px}.chart-toolbar b{font-size:18px}.chart-toolbar small,.market-chart p{color:#64748b}.range-tabs{display:flex;gap:6px}.range-tabs button{border:1px solid #cbd5e1;background:#fff;color:#334e68;border-radius:7px;padding:7px 12px;cursor:pointer}.range-tabs button.active{background:#102a43;color:#fff;border-color:#102a43}.chart-host{height:440px!important;max-height:440px;min-height:0;overflow:hidden}.chart-host :deep(.tradingview-widget-container__widget),.chart-host :deep(iframe){display:block!important;width:100%!important;height:100%!important;max-height:440px!important}.market-chart p{font-size:12px;margin:12px 0 0;line-height:1.6}@media(max-width:680px){.chart-toolbar{align-items:flex-start;flex-direction:column}.chart-host{height:360px!important;max-height:360px}.chart-host :deep(.tradingview-widget-container__widget),.chart-host :deep(iframe){max-height:360px!important}}
</style>
