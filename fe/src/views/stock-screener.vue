<script setup lang="ts">
import type { ScreenerMeta, ScreenerParams, ScreenerStock } from '@/api/screener'
import { computed, ref } from 'vue'
import { runScreener } from '@/api/screener'

const strategies = [
  { name: '稳健价值型', note: '现金流可靠、资产安全，价格低于历史常态', params: { min_roe: 10, max_debt_ratio: 60, min_cashflow_ratio: 0.8, min_dividend_yield: 2 } },
  { name: '高质量成长型', note: '高资本回报叠加可持续增长，不为增长牺牲现金', params: { min_roe: 15, max_debt_ratio: 60, min_cashflow_ratio: 0.8 } },
  { name: '高股息低估值型', note: '分红由经营现金流覆盖，避免把高股息误作安全', params: { min_dividend_yield: 3, max_debt_ratio: 70 } },
  { name: '困境反转型', note: '只观察已有修复证据且能熬过低谷的公司', params: { max_debt_ratio: 70 } },
]
const selectedStrategy = ref(strategies[0].name)
const params = ref<ScreenerParams>({ ...strategies[0].params })
const loading = ref(false), error = ref('')
const results = ref<ScreenerStock[]>([]), meta = ref<ScreenerMeta | null>(null)
const selected = computed(() => strategies.find(item => item.name === selectedStrategy.value) || strategies[0])

function chooseStrategy(name: string) {
  selectedStrategy.value = name
  params.value = { ...strategies.find(item => item.name === name)!.params }
}
async function handleRun() {
  loading.value = true; error.value = ''
  try { const res = await runScreener(selectedStrategy.value, params.value, 5); results.value = res.data.stocks; meta.value = res.data.meta }
  catch (err: any) { error.value = err?.response?.data?.message || err?.message || '筛选失败，请检查数据服务' }
  finally { loading.value = false }
}
function grade(score: number) {
  if (score >= 80) return { code: 'A', label: '重点研究', tone: '#0f766e' }
  if (score >= 65) return { code: 'B', label: '观察', tone: '#2563eb' }
  if (score >= 50) return { code: 'C', label: '高风险观察', tone: '#b45309' }
  return { code: 'D', label: '暂不建议', tone: '#b42318' }
}
</script>

<template>
  <main class="screener">
    <nav><router-link to="/">← 研究首页</router-link><router-link to="/StockList">全市场列表</router-link></nav>
    <header><p class="eyebrow">OBSERVATION POOL</p><h1>从排雷开始，建立观察池</h1><p>筛选只负责缩小研究范围，不代替个股研究。流程固定为：排除致命风险 → 筛好生意 → 质量评分 → 回到工作台验证。</p></header>
    <section class="flow"><article><b>01</b><span>排雷</span><small>ST、现金流、负债与审计风险</small></article><article><b>02</b><span>好生意</span><small>资本回报、成长与现金含量</small></article><article><b>03</b><span>估值约束</span><small>不把便宜误判为价值</small></article><article><b>04</b><span>观察池</span><small>分层研究，不给买卖指令</small></article></section>
    <section class="strategy-panel">
      <div class="strategy-list"><button v-for="item in strategies" :key="item.name" :class="{ active: selectedStrategy === item.name }" @click="chooseStrategy(item.name)"><b>{{ item.name }}</b><span>{{ item.note }}</span></button></div>
      <aside><p class="eyebrow">当前模板</p><h2>{{ selected.name }}</h2><p>{{ selected.note }}</p><div class="params"><label>最低 ROE (%)<input v-model.number="params.min_roe" type="number"></label><label>最高负债率 (%)<input v-model.number="params.max_debt_ratio" type="number"></label><label>最低现金流 / 利润<input v-model.number="params.min_cashflow_ratio" type="number" step="0.1"></label><label>最低股息率 (%)<input v-model.number="params.min_dividend_yield" type="number" step="0.5"></label></div><button class="run" :disabled="loading" @click="handleRun">{{ loading ? '正在检查全市场…' : '生成观察池 →' }}</button></aside>
    </section>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <section v-if="meta" class="results"><div class="result-head"><div><p class="eyebrow">筛选结果</p><h2>{{ meta.strategy }}观察池</h2></div><div class="stats"><span>全市场 <b>{{ meta.total }}</b></span><span>排雷剔除 <b>{{ meta.eliminated }}</b></span><span>进入观察 <b>{{ meta.passed }}</b></span></div></div><div v-if="results.length" class="table-wrap"><table><thead><tr><th>排名</th><th>公司</th><th>分类</th><th>ROE 均值</th><th>负债率</th><th>现金流 / 利润</th><th>风险提示</th><th></th></tr></thead><tbody><tr v-for="(stock, index) in results" :key="stock.tsCode"><td>{{ index + 1 }}</td><td><b>{{ stock.name }}</b><small>{{ stock.tsCode }} · {{ stock.industry || '行业待补' }}</small></td><td><span class="grade" :style="{ color: grade(stock.score).tone, borderColor: grade(stock.score).tone }">{{ grade(stock.score).code }} · {{ grade(stock.score).label }}</span><small>质量分 {{ stock.score }}</small></td><td>{{ stock.avgRoe }}%</td><td>{{ stock.debtRatio == null ? '缺失' : `${stock.debtRatio}%` }}</td><td>{{ stock.cashflowRatio == null ? '缺失' : stock.cashflowRatio.toFixed(2) }}</td><td><span v-if="!stock.risks.length" class="muted">未发现已覆盖风险</span><span v-for="risk in stock.risks" v-else :key="risk.type" class="risk">{{ risk.detail }}</span></td><td><router-link :to="`/stock/${stock.tsCode}`">进入工作台 →</router-link></td></tr></tbody></table></div><div v-else class="empty">当前参数下没有候选。可适度调整阈值，但不要绕过排雷条件。</div></section>
    <section v-else class="empty"><b>先选择与你研究目标一致的模板</b><p>结果会说明筛掉多少公司，并将候选按“重点研究 / 观察 / 高风险观察 / 暂不建议”分层。</p></section>
  </main>
</template>

<style scoped>
.screener{max-width:1440px;margin:auto;padding:28px 36px 70px;color:#102a43;background:#f8fafc;min-height:100vh;box-sizing:border-box}nav{display:flex;justify-content:space-between}a{color:#0f766e;text-decoration:none}header{padding:56px 0 34px;max-width:820px}header h1{font-size:clamp(34px,5vw,58px);letter-spacing:-.045em;margin:12px 0}header>p:last-child{color:#52606d;line-height:1.8}.eyebrow{margin:0;color:#0f766e;font-size:12px;font-weight:800;letter-spacing:.14em}.flow{display:grid;grid-template-columns:repeat(4,1fr);background:#102a43;color:white;border-radius:18px;overflow:hidden}.flow article{padding:22px;border-right:1px solid #334e68;display:grid;gap:6px}.flow b{color:#5eead4}.flow span{font-size:18px;font-weight:700}.flow small{color:#b8c7d4;line-height:1.5}.strategy-panel{display:grid;grid-template-columns:1.25fr .75fr;gap:22px;margin-top:24px}.strategy-list{display:grid;grid-template-columns:1fr 1fr;gap:14px}.strategy-list button{background:white;border:1px solid #dbe4ee;border-radius:16px;padding:22px;text-align:left;color:#102a43;cursor:pointer}.strategy-list button.active{border:2px solid #0f766e;background:#edf8f5}.strategy-list b,.strategy-list span{display:block}.strategy-list span,aside>p{color:#64748b;line-height:1.6;margin-top:8px}aside{background:white;border:1px solid #dbe4ee;border-radius:18px;padding:24px}aside h2{margin:8px 0}.params{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:18px 0}.params label{font-size:12px;color:#52606d}.params input{display:block;width:100%;box-sizing:border-box;margin-top:6px;padding:9px;border:1px solid #cbd5e1;border-radius:7px}.run{width:100%;padding:13px;border:0;border-radius:9px;background:#0f766e;color:white;font-weight:700;cursor:pointer}.run:disabled{opacity:.55}.error{padding:14px;background:#fff4f2;color:#b42318;border-radius:10px}.results,.empty{margin-top:28px;background:white;border:1px solid #dbe4ee;border-radius:18px;padding:24px}.result-head{display:flex;justify-content:space-between;align-items:end;gap:20px}.result-head h2{margin:7px 0 0}.stats{display:flex;gap:22px;color:#64748b}.stats b{color:#102a43}.table-wrap{overflow:auto;margin-top:20px}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:14px 12px;border-top:1px solid #e2e8f0;vertical-align:top}td small{display:block;color:#64748b;margin-top:5px}.grade{display:inline-block;border:1px solid;border-radius:999px;padding:3px 8px;font-weight:700}.risk{display:block;color:#b45309;margin-bottom:4px}.muted,.empty{color:#64748b}.empty{text-align:center;line-height:1.7}@media(max-width:900px){.screener{padding:20px}.flow,.strategy-list{grid-template-columns:1fr 1fr}.strategy-panel{grid-template-columns:1fr}.result-head{align-items:start;flex-direction:column}.stats{flex-wrap:wrap}}@media(max-width:560px){.flow,.strategy-list,.params{grid-template-columns:1fr}}
</style>
