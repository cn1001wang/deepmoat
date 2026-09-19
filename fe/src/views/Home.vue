<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import StockSearch from '@/components/StockSearch.vue'
import type { StockSuggestion } from '@/api/research'
const router = useRouter()
const recent = ref<StockSuggestion[]>([])
try { recent.value = JSON.parse(localStorage.getItem('research-recent') || '[]').slice(0, 8) } catch {}
function select(stock: StockSuggestion) {
  recent.value = [stock, ...recent.value.filter(s => s.tsCode !== stock.tsCode)].slice(0, 8)
  try { localStorage.setItem('research-recent', JSON.stringify(recent.value)) } catch {}
  router.push(`/stock/${encodeURIComponent(stock.tsCode)}`)
}
const steps = [
  { title: '搜 · 找到研究对象', text: '带着 Agent 给你的代码回来，直接打开公司与已有报告。' },
  { title: '看 · 理解企业质量', text: '先排雷，再串起三表、成长、护城河与资本配置。' },
  { title: '比 · 校准判断', text: '把同业放在同一口径下，比较盈利、现金流与估值。' },
  { title: '算 · 检验价格假设', text: '用情景和安全边际表达不确定性，记录能推翻结论的证据。' },
]
</script>
<template>
  <main class="home">
    <nav class="top"><router-link to="/" class="brand">DeepMoat <small>研究工作台</small></router-link><div><router-link to="/methodology">我的方法论</router-link><router-link to="/sync">数据同步</router-link></div></nav>
    <section class="hero"><p class="eyebrow">知价值之本，行投资之真</p><h1>从一家公司开始，<br>把判断建立在证据上。</h1><p class="subtitle">搜索股票，阅读报告，验证你的投资假设。</p><StockSearch @select="select"/><div class="recent" v-if="recent.length"><span>最近研究</span><button v-for="s in recent" :key="s.tsCode" @click="select(s)">{{ s.name }} <small>{{ s.tsCode.split('.')[0] }}</small></button></div></section>
    <section class="workflow"><article v-for="(step, i) in steps" :key="step.title"><span class="number">0{{ i + 1 }}</span><h2>{{ step.title }}</h2><p>{{ step.text }}</p></article></section>
    <section class="entry"><div><h2>你的研究体系，可以继续生长。</h2><p>投资体系 v2 是主线。每个指标都要回答一个问题，每个结论都要留下验证条件。</p><router-link to="/methodology" class="primary">打开我的方法论 →</router-link></div><div class="links"><router-link to="/compare">同业比较 <span>统一财报日期与样本</span></router-link><router-link to="/StockList">股票列表 <span>浏览全市场与已有备注</span></router-link><router-link to="/Industry">行业分类 <span>从商业模式寻找同类</span></router-link><router-link to="/screener">辅助筛选 <span>按需使用策略模板</span></router-link></div></section>
  </main>
</template>
<style scoped>
.home{max-width:1200px;margin:auto;padding:28px 40px 70px;color:#102a43}.top{display:flex;justify-content:space-between;align-items:center;gap:20px}.top a{text-decoration:none;color:#334e68}.brand{font-size:24px;font-weight:800}.brand small{font-size:12px;font-weight:400;margin-left:12px}.top div{display:flex;gap:24px}.hero{padding:80px 0 60px}.eyebrow{color:#0f766e;letter-spacing:.14em;font-size:13px}.hero h1{font-size:clamp(32px,5vw,56px);letter-spacing:-.04em;line-height:1.25;margin:20px 0}.subtitle{font-size:17px;color:#64748b;margin-bottom:32px}.recent{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:22px;font-size:13px;color:#64748b}.recent button{border:1px solid #e2e8f0;background:white;border-radius:8px;padding:8px 12px;cursor:pointer}.recent small{color:#64748b}.workflow{display:grid;grid-template-columns:repeat(4,1fr);gap:24px;border-top:1px solid #dbe4ee;padding:32px 0}.number{color:#0f766e;font-family:monospace;font-size:14px}.workflow h2{font-size:17px}.workflow p,.entry p{font-size:14px;color:#64748b;line-height:1.8}.entry{margin-top:26px;background:#eef5f3;padding:32px;border-radius:18px;display:grid;grid-template-columns:1.2fr 1fr;gap:48px}.entry h2{font-size:24px}.primary{display:inline-block;background:#0f766e;color:white;padding:12px 18px;border-radius:9px;text-decoration:none;margin-top:12px}.links{display:grid;grid-template-columns:1fr 1fr;gap:18px}.links a{background:white;padding:20px;border-radius:12px;color:#102a43;text-decoration:none}.links span{display:block;color:#64748b;font-size:12px;margin-top:10px}@media(max-width:760px){.home{padding:20px}.brand small{display:none}.top div{gap:12px;font-size:13px}.hero{padding:45px 0}.workflow{grid-template-columns:1fr 1fr}.entry{grid-template-columns:1fr;padding:22px;gap:24px}}@media(max-width:420px){.links,.workflow{grid-template-columns:1fr}}
</style>
