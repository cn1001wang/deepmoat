<script setup lang="ts">
import type { FinanceCardPoint, FinanceCardResponse } from '@/api/finance'
import { computed, ref, watch } from 'vue'
import BusinessComposition from '@/components/BusinessComposition.vue'
import TradingViewChart from '@/components/TradingViewChart.vue'
import TsCodeTable from '@/components/TsCodeTable.vue'
import { getFinanceCard } from '@/api/finance'

const props = defineProps<{ tscode: string }>()

const loading = ref(false)
const error = ref('')
const cardData = ref<FinanceCardResponse | null>(null)

interface AnalysisEntry {
  key: string
  title: string
  subtitle: string
  route: string
  accent: string
  count: string
  highlights: string[]
}

const analysisEntries = computed<AnalysisEntry[]>(() => [
  {
    key: 'risk',
    title: '先排雷',
    subtitle: '先回答能不能活下来，再讨论增长和价格。检查杠杆、偿债和资产质量。',
    route: `/stock/${encodeURIComponent(props.tscode)}/balance`,
    accent: '#c2410c',
    count: '01 · 生存底线',
    highlights: ['有息负债与现金覆盖', '商誉及资产质量', '极端年份承压能力'],
  },
  {
    key: 'income',
    title: '再看好生意',
    subtitle: '从十年趋势判断利润来自哪里、增长是否可持续、资本回报是否真实。',
    route: `/stock/${encodeURIComponent(props.tscode)}/income`,
    accent: '#0284c7',
    count: '02 · 盈利与成长',
    highlights: ['营收与扣非净利', 'ROE / ROIC 持续性', '毛利率与费用率'],
  },
  {
    key: 'cashflow',
    title: '用现金验证',
    subtitle: '利润表可以讲故事，现金流更接近真相；检验利润含金量和再投资需求。',
    route: `/stock/${encodeURIComponent(props.tscode)}/cashflow`,
    accent: '#059669',
    count: '03 · 现金流质量',
    highlights: ['OCF / 净利润', '自由现金流', '收现比与资本开支'],
  },
  {
    key: 'ai-valuation',
    title: '最后谈价格',
    subtitle: '在质量判断之后做多模型估值，写清假设、安全边际和证伪条件。',
    route: `/stock/${encodeURIComponent(props.tscode)}/ai-valuation`,
    accent: '#7c3aed',
    count: '04 · 估值与跟踪',
    highlights: ['多情景估值', '当前价隐含预期', '结论失效条件'],
  },
])

const sortedSeries = computed(() => [...(cardData.value?.financeSeries ?? [])])
const latestPoint = computed(() => sortedSeries.value.at(-1) ?? null)
const latestValuation = computed(() => cardData.value?.valuationSeries.at(-1) ?? null)
const latestAnnualPoint = computed(() => {
  const annual = [...sortedSeries.value].reverse().find(point => point.period.endsWith('-12-31'))
  return annual ?? latestPoint.value
})
const annualPoints = computed(() => sortedSeries.value.filter(point => point.period.endsWith('-12-31')).slice(-5))

type SignalLevel = 'danger' | 'warning' | 'normal' | 'missing'
interface RiskSignal { title: string; level: SignalLevel; label: string; finding: string; evidence: string; route: string }
function signal(level: SignalLevel, title: string, finding: string, evidence: string, route: string): RiskSignal {
  return { level, title, finding, evidence, route, label: { danger: '严重风险', warning: '需要关注', normal: '状态正常', missing: '数据不足' }[level] }
}
const riskSignals = computed<RiskSignal[]>(() => {
  const point = latestAnnualPoint.value
  const balanceRoute = `/stock/${encodeURIComponent(props.tscode)}/balance`
  const cashRoute = `/stock/${encodeURIComponent(props.tscode)}/cashflow`
  const incomeRoute = `/stock/${encodeURIComponent(props.tscode)}/income`
  const leverage = calcLeverage(point)
  const coverage = calcCashDebtCoverage(point)
  const equity = point?.parentEquity
  const goodwillRatio = point?.goodwill != null && equity && equity > 0 ? point.goodwill / equity * 100 : null
  const ocf = annualPoints.value.reduce((sum, row) => sum + (row.operatingCashFlow || 0), 0)
  const profit = annualPoints.value.reduce((sum, row) => sum + (row.netProfit || 0), 0)
  const cashProfit = profit > 0 ? ocf / profit : null
  const recentFcf = annualPoints.value.slice(-2).map(row => row.actualFreeCashFlow).filter((value): value is number => value != null)
  return [
    leverage == null ? signal('missing', '资产负债', '缺少资产或负债数据', '无法计算资产负债率', balanceRoute) : leverage >= 70 ? signal('danger', '资产负债', '杠杆处于高风险区间', `资产负债率 ${leverage.toFixed(1)}%，警戒线 70%`, balanceRoute) : leverage >= 60 ? signal('warning', '资产负债', '杠杆需要结合行业核实', `资产负债率 ${leverage.toFixed(1)}%，关注线 60%`, balanceRoute) : signal('normal', '资产负债', '暂未发现高杠杆风险', `资产负债率 ${leverage.toFixed(1)}%`, balanceRoute),
    coverage == null ? (point?.interestBearingDebt === 0 ? signal('normal', '短债覆盖', '未发现有息债务压力', '有息债务为 0 或接近 0', balanceRoute) : signal('missing', '短债覆盖', '现金或有息债务数据不足', '无法计算现金覆盖倍数', balanceRoute)) : coverage < 1 ? signal('danger', '短债覆盖', '现金不能覆盖有息债务', `现金/有息债务 ${coverage.toFixed(2)} 倍`, balanceRoute) : coverage < 1.5 ? signal('warning', '短债覆盖', '现金覆盖倍数偏低', `现金/有息债务 ${coverage.toFixed(2)} 倍，健康线 1.5 倍`, balanceRoute) : signal('normal', '短债覆盖', '现金覆盖能力较好', `现金/有息债务 ${coverage.toFixed(2)} 倍`, balanceRoute),
    cashProfit == null ? signal('missing', '利润现金含量', '五年累计口径无法计算', '净利润非正或现金流数据不足', cashRoute) : cashProfit < 0.6 ? signal('danger', '利润现金含量', '利润转化为现金的能力较差', `近五年 OCF/净利润 ${cashProfit.toFixed(2)}，警戒线 0.60`, cashRoute) : cashProfit < 0.8 ? signal('warning', '利润现金含量', '现金含量低于健康线', `近五年 OCF/净利润 ${cashProfit.toFixed(2)}，健康线 0.80`, cashRoute) : signal('normal', '利润现金含量', '利润有较好的现金支撑', `近五年 OCF/净利润 ${cashProfit.toFixed(2)}`, cashRoute),
    goodwillRatio == null ? signal('missing', '商誉风险', '净资产或商誉口径不足', '无法计算商誉/净资产', balanceRoute) : goodwillRatio > 30 ? signal('danger', '商誉风险', '商誉减值可能显著影响净资产', `商誉/归母净资产 ${goodwillRatio.toFixed(1)}%`, balanceRoute) : goodwillRatio > 20 ? signal('warning', '商誉风险', '商誉占比较高', `商誉/归母净资产 ${goodwillRatio.toFixed(1)}%`, balanceRoute) : signal('normal', '商誉风险', '商誉占比处于较低水平', `商誉/归母净资产 ${goodwillRatio.toFixed(1)}%`, balanceRoute),
    point?.netProfit == null ? signal('missing', '持续盈利', '归母净利润数据不足', '无法判断最新年度盈利', incomeRoute) : point.netProfit <= 0 ? signal('danger', '持续盈利', '最新年度归母净利润为负', `${point.period} 归母净利润 ${formatBillion(point.netProfit)}`, incomeRoute) : signal('normal', '持续盈利', '最新年度保持盈利', `${point.period} 归母净利润 ${formatBillion(point.netProfit)}`, incomeRoute),
    recentFcf.length < 2 ? signal('missing', '自由现金流', '连续年度数据不足', '至少需要两个完整年度', cashRoute) : recentFcf.every(value => value < 0) ? signal('danger', '自由现金流', '自由现金流连续两年为负', recentFcf.map(value => formatBillion(value)).join('、'), cashRoute) : recentFcf.at(-1)! < 0 ? signal('warning', '自由现金流', '最新年度自由现金流为负', formatBillion(recentFcf.at(-1)), cashRoute) : signal('normal', '自由现金流', '最新年度自由现金流为正', formatBillion(recentFcf.at(-1)), cashRoute),
  ]
})
const signalSummary = computed(() => ({ danger: riskSignals.value.filter(item => item.level === 'danger').length, warning: riskSignals.value.filter(item => item.level === 'warning').length, missing: riskSignals.value.filter(item => item.level === 'missing').length }))

const stockName = computed(() => cardData.value?.stock?.name || props.tscode)
const stockMeta = computed(() =>
  [
    props.tscode,
    cardData.value?.industry?.l3Name || cardData.value?.stock?.industry || '',
    cardData.value?.stock?.area || '',
    cardData.value?.stock?.market || '',
  ].filter(Boolean).join(' · '),
)

const heroStats = computed(() => [
  {
    label: latestValuation.value?.tradeDate ? `收盘价(${latestValuation.value.tradeDate})` : '收盘价',
    value: formatDecimal(latestValuation.value?.close, 2, '--'),
  },
  {
    label: 'PE(TTM)',
    value: formatDecimal(latestValuation.value?.pe, 1, '--'),
  },
  {
    label: 'PB',
    value: formatDecimal(latestValuation.value?.pb, 2, '--'),
  },
  {
    label: '最新财报期',
    value: latestPoint.value?.period || '--',
  },
])

const snapshotCards = computed(() => [
  {
    label: latestAnnualPoint.value?.period ? `${latestAnnualPoint.value.period.slice(0, 4)} 营收` : '营收',
    value: formatBillion(latestAnnualPoint.value?.revenue),
    tone: '#2563eb',
  },
  {
    label: latestAnnualPoint.value?.period ? `${latestAnnualPoint.value.period.slice(0, 4)} 归母净利` : '归母净利',
    value: formatBillion(latestAnnualPoint.value?.netProfit),
    tone: '#059669',
  },
  {
    label: 'ROE',
    value: formatPercent(latestAnnualPoint.value?.roe),
    tone: '#7c3aed',
  },
  {
    label: '经营现金流',
    value: formatBillion(latestAnnualPoint.value?.operatingCashFlow),
    tone: '#0284c7',
  },
  {
    label: '资产负债率',
    value: formatPercent(calcLeverage(latestAnnualPoint.value)),
    tone: '#c2410c',
  },
  {
    label: '现金/有息债务',
    value: formatRatio(calcCashDebtCoverage(latestAnnualPoint.value)),
    tone: '#0f766e',
  },
])

const missingModules = computed(() => cardData.value?.missingModules ?? [])
const externalTools = computed(() => {
  const [code, suffix = ''] = props.tscode.toUpperCase().split('.')
  const market = suffix === 'SH' ? 'sh' : suffix === 'SZ' ? 'sz' : 'bj'
  const xqMarket = suffix === 'SH' ? 'SH' : suffix === 'SZ' ? 'SZ' : 'BJ'
  return [
    { name: '新浪杜邦分析', desc: '成熟杜邦拆解工具', url: `https://vip.stock.finance.sina.com.cn/corp/go.php/vFD_DupontAnalysis/stockid/${code}/displaytype/10.phtml` },
    { name: '东方财富行情', desc: '行情、F10 与公告', url: `https://quote.eastmoney.com/${market}${code}.html` },
    { name: '雪球', desc: '行情与社区讨论', url: `https://xueqiu.com/S/${xqMarket}${code}` },
    { name: '同花顺', desc: '行情与公司资料', url: `https://stockpage.10jqka.com.cn/${code}/` },
    { name: '巨潮资讯', desc: '法定披露与公告原文', url: `https://www.cninfo.com.cn/new/disclosure/stock?stockCode=${code}` },
  ]
})

watch(
  () => props.tscode,
  async () => {
    await loadData()
  },
  { immediate: true },
)

async function loadData() {
  loading.value = true
  error.value = ''
  cardData.value = null
  try {
    const res = await getFinanceCard(props.tscode, 10)
    cardData.value = res.data
  } catch (err: any) {
    error.value = err?.response?.data?.message || err?.message || '加载个股分析页失败'
  } finally {
    loading.value = false
  }
}

function calcLeverage(point: FinanceCardPoint | null) {
  if (!point?.totalAssets || point.totalLiab == null)
    return null
  if (point.totalAssets === 0)
    return null
  return point.totalLiab / point.totalAssets * 100
}

function calcCashDebtCoverage(point: FinanceCardPoint | null) {
  if (!point?.interestBearingDebt || point.moneyCap == null)
    return null
  if (point.interestBearingDebt === 0)
    return null
  return point.moneyCap / point.interestBearingDebt
}

function formatBillion(value: number | null | undefined) {
  if (value == null)
    return '--'
  return `${(value / 1e8).toFixed(1)} 亿`
}

function formatDecimal(value: number | null | undefined, digits = 2, fallback = '--') {
  if (value == null || Number.isNaN(value))
    return fallback
  return value.toFixed(digits)
}

function formatPercent(value: number | null | undefined) {
  if (value == null)
    return '--'
  return `${value.toFixed(1)}%`
}

function formatRatio(value: number | null | undefined) {
  if (value == null)
    return '--'
  return `${value.toFixed(2)}x`
}
</script>

<template>
  <div class="stock-workspace">
    <nav class="workspace-nav"><router-link to="/">DeepMoat</router-link><div><router-link to="/StockList">股票列表</router-link><router-link to="/screener">观察池</router-link><router-link to="/compare">同业比较</router-link></div></nav>
    <section class="hero-panel">
      <div class="hero-copy">
        <p class="eyebrow">Stock Workspace</p>
        <h1>{{ stockName }}</h1>
        <p class="hero-meta">{{ stockMeta }}</p>
        <p class="hero-desc">
          按投资体系依次完成排雷、三表验证、成长与护城河判断，最后才谈估值。每一步都要留下可验证或推翻结论的证据。
        </p>
        <div class="diagnosis-summary"><b v-if="signalSummary.danger">{{ signalSummary.danger }} 项严重风险</b><span v-if="signalSummary.warning">{{ signalSummary.warning }} 项需要关注</span><small v-if="signalSummary.missing">{{ signalSummary.missing }} 项数据不足</small><em v-if="!signalSummary.danger && !signalSummary.warning">暂未发现已覆盖指标中的明显异常</em></div>
      </div>
      <div class="hero-stats">
        <div
          v-for="stat in heroStats"
          :key="stat.label"
          class="hero-stat"
        >
          <span>{{ stat.label }}</span>
          <strong>{{ stat.value }}</strong>
        </div>
      </div>
    </section>

    <div v-if="loading" class="state-card">正在加载个股工作台...</div>
    <div v-else-if="error" class="state-card state-error">{{ error }}</div>

    <template v-else>
      <section class="diagnosis-panel">
        <div class="section-heading"><div><p class="section-kicker">QUICK DIAGNOSIS</p><h2>第一眼风险诊断</h2></div><p class="section-copy">大红表示必须优先核实，大绿表示当前数据未触发阈值；点击卡片查看计算依据和完整趋势。</p></div>
        <div class="signal-grid">
          <router-link v-for="item in riskSignals" :key="item.title" :to="item.route" class="signal-card" :class="`signal-${item.level}`">
            <div class="signal-head"><span class="signal-dot" /><b>{{ item.label }}</b><small>{{ item.title }}</small></div>
            <h3>{{ item.finding }}</h3><p>{{ item.evidence }}</p><span class="signal-more">查看证据 →</span>
          </router-link>
        </div>
      </section>

      <section class="snapshot-grid">
        <article
          v-for="card in snapshotCards"
          :key="card.label"
          class="snapshot-card"
          :style="{ '--tone': card.tone }"
        >
          <span>{{ card.label }}</span>
          <strong>{{ card.value }}</strong>
        </article>
      </section>

      <section class="research-grid">
        <BusinessComposition :rows="cardData?.mainBusinessSeries || []" />
        <TradingViewChart :ts-code="tscode" />
      </section>

      <section class="entry-section">
        <div class="section-heading">
          <div>
            <p class="section-kicker">研究路径</p>
            <h2>按顺序回答四个问题</h2>
          </div>
          <p class="section-copy">
            不从某一张表直接下结论。先排除致命风险，再确认赚钱质量，最后用价格校准判断。
          </p>
        </div>

        <div class="entry-grid">
          <router-link
            v-for="entry in analysisEntries"
            :key="entry.key"
            :to="entry.route"
            class="entry-card"
            :style="{ '--accent': entry.accent }"
          >
            <div class="entry-top">
              <div>
                <p class="entry-count">{{ entry.count }}</p>
                <h3>{{ entry.title }}</h3>
              </div>
              <span class="entry-arrow">→</span>
            </div>
            <p class="entry-subtitle">{{ entry.subtitle }}</p>
            <ul class="entry-highlights">
              <li v-for="highlight in entry.highlights" :key="highlight">{{ highlight }}</li>
            </ul>
          </router-link>
        </div>
      </section>

      <section class="toolbox-panel">
        <div class="section-heading"><div><p class="section-kicker">RESEARCH TOOLBOX</p><h2>外部研究工具箱</h2></div><p class="section-copy">成熟工具直接跳转，链接携带当前股票代码并在新标签页打开。第三方数据需与财报原文交叉验证。</p></div>
        <div class="tool-grid"><a v-for="tool in externalTools" :key="tool.name" :href="tool.url" target="_blank" rel="noopener noreferrer"><b>{{ tool.name }}</b><span>{{ tool.desc }}</span><em>打开 ↗</em></a></div>
      </section>

      <section v-if="missingModules.length" class="notice-panel">
        <p class="section-kicker">数据提醒</p>
        <h2>当前有部分模块缺失</h2>
        <p>这些页面仍可访问，但部分图表可能出现空值。缺失标识: {{ missingModules.join('、') }}</p>
      </section>

      <details class="table-panel">
        <summary><span><b>原始财务指标</b><small>核对口径、编辑备注与标签</small></span><span>展开明细 ↓</span></summary>
        <TsCodeTable :tscode="tscode" />
      </details>
    </template>
  </div>
</template>

<style scoped lang="scss">
.stock-workspace {
  min-height: 100vh;
  padding: 28px 24px 40px;
  background:
    radial-gradient(circle at top left, rgba(14, 165, 233, 0.16), transparent 24%),
    radial-gradient(circle at top right, rgba(16, 185, 129, 0.12), transparent 22%),
    linear-gradient(180deg, #f7fafc 0%, #eef4f8 100%);
}

.workspace-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  max-width: 1540px;
  margin: 0 auto 16px;

  a { color: #334e68; font-weight: 700; text-decoration: none; }
  > div { display: flex; gap: 22px; }
}

.hero-panel {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(320px, 1fr);
  gap: 24px;
  margin-bottom: 20px;
  padding: 28px;
  color: white;
  background:
    radial-gradient(circle at top right, rgba(45, 212, 191, 0.24), transparent 30%),
    linear-gradient(135deg, #102a43 0%, #0f4c81 58%, #136f8a 100%);
  border-radius: 28px;
  box-shadow: 0 28px 60px rgba(16, 42, 67, 0.22);
}

.eyebrow,
.section-kicker {
  margin: 0 0 8px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.hero-copy {
  h1 {
    margin: 0;
    font-size: clamp(32px, 4vw, 44px);
    line-height: 1.05;
  }
}

.hero-meta {
  margin: 12px 0 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.78);
}

.hero-desc {
  max-width: 760px;
  margin: 18px 0 0;
  font-size: 15px;
  line-height: 1.75;
  color: rgba(255, 255, 255, 0.88);
}

.diagnosis-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 18px;

  b, span, small, em { padding: 7px 11px; border-radius: 999px; background: #fff; font-size: 12px; font-style: normal; }
  b { color: #ee2500; }
  span { color: #b45309; }
  small { color: #667085; }
  em { color: #093; }
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.hero-stat {
  padding: 16px 18px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 18px;
  backdrop-filter: blur(14px);

  span {
    display: block;
    font-size: 12px;
    color: rgba(255, 255, 255, 0.72);
  }

  strong {
    display: block;
    margin-top: 10px;
    font-size: 24px;
    line-height: 1.1;
  }
}

.state-card,
.notice-panel,
.table-panel,
.entry-section,
.diagnosis-panel,
.toolbox-panel {
  margin-top: 22px;
  padding: 22px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 24px;
  box-shadow: 0 22px 45px rgba(15, 23, 42, 0.06);
}

.signal-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.signal-card {
  --signal: #667085;
  display: block;
  min-height: 154px;
  padding: 17px;
  color: #102a43;
  text-decoration: none;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-left: 7px solid var(--signal);
  border-radius: 12px;

  h3 { margin: 15px 0 7px; font-size: 17px; }
  p { margin: 0; color: #52606d; font-size: 13px; line-height: 1.55; }
}

.signal-danger { --signal: #ee2500; }
.signal-warning { --signal: #e69f00; }
.signal-normal { --signal: #093; }
.signal-missing { --signal: #667085; }

.signal-head {
  display: flex;
  align-items: center;
  gap: 8px;

  b { color: var(--signal); }
  small { margin-left: auto; color: #64748b; }
}

.signal-dot { width: 12px; height: 12px; flex: 0 0 12px; border-radius: 50%; background: var(--signal); }
.signal-more { display: block; margin-top: 14px; color: var(--signal); font-size: 12px; font-weight: 700; }

.state-error {
  color: #b42318;
  background: #fff4f2;
  border-color: #fecdca;
}

.table-panel summary {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  align-items: center;
  cursor: pointer;
  color: #102a43;

  span:first-child { display: grid; gap: 5px; }
  b { font-size: 18px; }
  small { color: #64748b; }
}

.table-panel[open] summary { margin-bottom: 20px; }

.snapshot-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 14px;
  margin-top: 22px;
}

.research-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 18px;
  margin-top: 22px;
}

.snapshot-card {
  padding: 18px;
  background: white;
  border: 1px solid color-mix(in srgb, var(--tone) 16%, #dbe4ee);
  border-radius: 18px;
  box-shadow: 0 16px 30px rgba(15, 23, 42, 0.05);

  span {
    display: block;
    font-size: 12px;
    color: #52606d;
  }

  strong {
    display: block;
    margin-top: 12px;
    font-size: 24px;
    line-height: 1.1;
    color: var(--tone);
  }
}

.section-heading {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: end;
  margin-bottom: 18px;

  h2 {
    margin: 0;
    font-size: 26px;
    color: #102a43;
  }
}

.section-copy {
  max-width: 520px;
  margin: 0;
  font-size: 14px;
  line-height: 1.7;
  color: #52606d;
}

.entry-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.entry-card {
  display: block;
  padding: 20px;
  text-decoration: none;
  color: #102a43;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.92)),
    linear-gradient(135deg, color-mix(in srgb, var(--accent) 16%, white), white);
  border: 1px solid color-mix(in srgb, var(--accent) 18%, #dbe4ee);
  border-radius: 20px;
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease;

  &:hover {
    transform: translateY(-3px);
    box-shadow: 0 18px 32px rgba(15, 23, 42, 0.08);
  }
}

.entry-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: start;

  h3 {
    margin: 6px 0 0;
    font-size: 22px;
    color: #102a43;
  }
}

.entry-count {
  margin: 0;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--accent);
}

.entry-arrow {
  font-size: 24px;
  color: var(--accent);
}

.entry-subtitle {
  margin: 14px 0 0;
  font-size: 14px;
  line-height: 1.7;
  color: #52606d;
}

.entry-highlights {
  margin: 16px 0 0;
  padding-left: 18px;
  color: #334e68;

  li {
    margin-bottom: 8px;
    line-height: 1.5;
  }
}

.notice-panel {
  p {
    margin: 10px 0 0;
    line-height: 1.7;
    color: #52606d;
  }

  h2 {
    margin: 0;
    font-size: 24px;
    color: #102a43;
  }
}

.tool-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;

  a { display: grid; gap: 7px; min-height: 92px; padding: 15px; color: #102a43; text-decoration: none; background: #fff; border: 1px solid #dbe4ee; border-radius: 12px; }
  a:hover { border-color: #0f766e; transform: translateY(-1px); }
  span { color: #64748b; font-size: 12px; }
  em { color: #0f766e; font-size: 12px; font-style: normal; }
}

@media (max-width: 1180px) {
  .hero-panel {
    grid-template-columns: 1fr;
  }

  .snapshot-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .signal-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tool-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}

@media (max-width: 860px) {
  .stock-workspace {
    padding: 18px 14px 28px;
  }

  .hero-panel,
  .state-card,
  .notice-panel,
  .table-panel,
  .entry-section,
  .diagnosis-panel,
  .toolbox-panel {
    padding: 18px;
    border-radius: 20px;
  }

  .hero-stats,
  .snapshot-grid,
  .entry-grid,
  .signal-grid,
  .research-grid,
  .tool-grid {
    grid-template-columns: 1fr;
  }

  .section-heading {
    flex-direction: column;
    align-items: start;
  }
}
</style>
