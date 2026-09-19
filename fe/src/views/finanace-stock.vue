<script setup lang="ts">
import type { FinanceCardPoint, FinanceCardResponse } from '@/api/finance'
import { computed, ref, watch } from 'vue'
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
  return point.totalLiab / point.totalAssets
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
    <section class="hero-panel">
      <div class="hero-copy">
        <p class="eyebrow">Stock Workspace</p>
        <h1>{{ stockName }}</h1>
        <p class="hero-meta">{{ stockMeta }}</p>
        <p class="hero-desc">
          按投资体系依次完成排雷、三表验证、成长与护城河判断，最后才谈估值。每一步都要留下可验证或推翻结论的证据。
        </p>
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
.entry-section {
  margin-top: 22px;
  padding: 22px;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid rgba(148, 163, 184, 0.2);
  border-radius: 24px;
  box-shadow: 0 22px 45px rgba(15, 23, 42, 0.06);
}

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

@media (max-width: 1180px) {
  .hero-panel {
    grid-template-columns: 1fr;
  }

  .snapshot-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 860px) {
  .stock-workspace {
    padding: 18px 14px 28px;
  }

  .hero-panel,
  .state-card,
  .notice-panel,
  .table-panel,
  .entry-section {
    padding: 18px;
    border-radius: 20px;
  }

  .hero-stats,
  .snapshot-grid,
  .entry-grid {
    grid-template-columns: 1fr;
  }

  .section-heading {
    flex-direction: column;
    align-items: start;
  }
}
</style>
