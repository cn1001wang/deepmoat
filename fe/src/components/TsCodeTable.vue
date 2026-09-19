<script setup lang="ts">
import { AllCommunityModule, ModuleRegistry } from 'ag-grid-community'
ModuleRegistry.registerModules([AllCommunityModule])
import type {
  ColDef,
  ColGroupDef,
  GridReadyEvent,
  ICellRendererParams,
} from 'ag-grid-community'
import type { FinanceTableRow, IndexMember } from '@/api/finance'
import { AgGridVue } from 'ag-grid-vue3'
import dayjs from 'dayjs'
import quarterOfYear from 'dayjs/plugin/quarterOfYear'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getFinanceTable, getIndexMemberByTsCode, getUserStockData, updateUserStockData, getTagsHistory } from '@/api/finance'
import { ElMessage } from 'element-plus'

const props = defineProps<{ tscode: string }>()
const router = useRouter()

dayjs.extend(quarterOfYear)

// --- 2. 状态变量 -----------------------------------------------------------------

const tsCode = ref('')
const years = ref(6)
const status = ref('')
const loading = ref(false)
const company = ref<IndexMember>()
const remark = ref('')
const tags = ref<string[]>([])
const allTags = ref<string[]>([])
const isEditing = ref(false)
const allPeriods = ref<string[]>([])
const allRows = ref<FinanceTableRow[]>([])
const filterLatestQAndQ4 = ref(true)
const viewPeriods = computed(() => {
  if (!filterLatestQAndQ4.value) {
    return allPeriods.value
  }
  const byYear = new Map<number, string[]>()
  allPeriods.value.forEach((p) => {
    const d = dayjs(p)
    const arr = byYear.get(d.year()) ?? []
    arr.push(p)
    byYear.set(d.year(), arr)
  })
  const years = Array.from(byYear.keys()).sort((a, b) => b - a)
  const latestYear = years[0]
  const result: string[] = []
  years.forEach((y) => {
    const ps = byYear.get(y) ?? []
    const qSorted = ps.sort((a, b) => dayjs(a).quarter() - dayjs(b).quarter())
    if (y === latestYear) {
      result.push(qSorted[qSorted.length - 1])
    }
    else {
      const q4 = qSorted.find(p => dayjs(p).quarter() === 4)
      if (q4)
        result.push(q4)
    }
  })
  return result
})
const viewRows = computed<FinanceTableRow[]>(() => {
  const idxs = viewPeriods.value.map(p => allPeriods.value.indexOf(p))
  return allRows.value.map(r => ({
    ...r,
    values: idxs.map(i => r.values[i]),
  }))
})
// --- 3. 辅助函数和样式逻辑 -------------------------------------------------------

/**
 * 根据指标和原始值确定 AG Grid 单元格的 CSS 类
 * @param key 指标键名 (e.g., 'debt_ratio')
 * @param raw 原始数值
 * @returns CSS 类名 (e.g., 'good', 'ok', 'bad')
 */
function getCellClass(key: string, raw: any): string {
  if (raw === null || raw === undefined || Number.isNaN(raw))
    return ''
  const v = Number(raw)

  if (key === 'debt_ratio') {
    if (v <= 50)
      return 'good'
    if (v <= 70)
      return 'ok'
    return 'bad'
  }
  if (key === 'expense_rate') {
    if (v <= 20)
      return 'good'
    if (v <= 35)
      return 'ok'
    return 'bad'
  }
  if (
    ['gross_margin', 'net_margin', 'operating_profit_margin', 'roe', 'revenue_yoy', 'assets_yoy'].includes(key)
  ) {
    if (v >= 20)
      return 'good'
    if (v >= 5)
      return 'ok'
    return 'bad'
  }
  if (key === 'operating_cash_flow' || key === 'net_increase_in_cash') {
    return v >= 0 ? 'good' : 'bad'
  }
  return ''
}

/**
 * 格式化数值并返回带 HTML 标签的字符串
 * @param v 数值
 * @param unit 单位 (e.g., '%', '亿', '元')
 * @returns 格式化后的字符串（含 HTML span 标签）
 */
function formatValue(v: any, unit: string): string {
  if (v === null || v === undefined) {
    return '<span class="empty">--</span>'
  }

  if (typeof v === 'string') {
    return v
  }

  if (Number.isNaN(v)) {
    return '<span class="empty">--</span>'
  }
  const n = Number(v)
  let formatted: string

  if (unit === '%')
    formatted = `${n.toFixed(2)}%`
  else if (unit === '亿')
    formatted = `${n.toFixed(2)}亿`
  else if (unit === '元')
    formatted = `${n.toFixed(2)}元`
  else formatted = String(n)

  return formatted
}

/**
 * AG Grid 单元格渲染器，用于自定义格式和样式
 */
function metricValueRenderer(params: ICellRendererParams): string {
  // params.colDef.field 即为 periods 数组中的某个年份字符串
  const periodKey = params.colDef!.field as string
  const rowNode = params.data as FinanceTableRow // 获取当前行数据
  const periodIndex = Number(periodKey.split('_')[1])
  const rawValue = rowNode.values[periodIndex]
  const unit = rowNode.unit
  const key = rowNode.key

  // 获取样式类
  const className = getCellClass(key, rawValue)
  // 获取格式化后的值
  const formattedHtml = formatValue(rawValue, unit)

  // 渲染带有样式的 span
  return `<span class="val ${className}">${formattedHtml}</span>`
}

// --- 4. AG Grid 配置 -------------------------------------------------------------

// 默认列定义
const defaultColDef: ColDef = {
  sortable: false, // 禁用排序
  filter: false, // 禁用过滤
  resizable: true, // 允许调整列宽
  // flex: 1, // 灵活调整宽度
  width: 110,
}

// 动态计算列定义
const columnDefs = computed<(ColDef | ColGroupDef)[]>(() => {
  // 1. 评价列 (现在移动到第一列)
  const categoryCol: ColDef = {
    headerName: '评价',
    field: 'category',
    pinned: 'left',
    width: 100,
    cellClass: 'category-cell',
    // --- 核心：单元格合并逻辑 ---
    rowSpan: (params) => {
      const data = viewRows.value
      const index = params.node?.rowIndex ?? 0
      const currentVal = data[index]?.category

      // 如果当前行和上一行相同，则当前行不渲染（被合并）
      if (index > 0 && currentVal === data[index - 1]?.category) {
        return 1
      }

      // 计算向下有多少行是相同的
      let span = 1
      for (let i = index + 1; i < data.length; i++) {
        if (data[i].category === currentVal) {
          span++
        }
        else {
          break
        }
      }
      return span
    },
    cellStyle: (params) => {
      // 样式微调，确保合并后的文字置顶或居中
      return {
        textAlign: 'center',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: '#f9fafb',
        borderRight: '1px solid #e2e8f0',
      }
    },
  }

  // 2. 指标列
  const metricCol: ColDef = {
    headerName: '指标',
    field: 'label',
    pinned: 'left',
    cellClass: 'metric',
    width: 120,
  }

  // 3. 期间列（按年份分组，组内为季度）
  const periodGroups: ColGroupDef[] = []
  const groupMap = new Map<string, ColDef[]>()
  viewPeriods.value.forEach((p, i) => {
    const d = dayjs(p)
    const year = String(d.year())
    const quarterLabel = `Q${d.quarter()}`
    const child: ColDef = {
      headerName: quarterLabel,
      field: `${p}_${i}`,
      cellRenderer: metricValueRenderer,
      cellStyle: { textAlign: 'right' },
      width: 110,
    }
    const children = groupMap.get(year) ?? []
    children.push(child)
    groupMap.set(year, children)
  })
  groupMap.forEach((children, year) => {
    periodGroups.push({ headerName: year, children })
  })

  // 返回新顺序：评价 -> 指标 -> 期间分组
  return [categoryCol, metricCol, ...periodGroups]
})

// Grid Ready 事件（可选，用于 API 访问）
let gridApi: any = null
function onGridReady(params: GridReadyEvent) {
  gridApi = params.api
  // 自动调整第一列（指标列）宽度以适应内容
  // const allColumnIds = params.columnApi.getColumns()?.map(col => col.getColId()) || [];
  // params.columnApi.autoSizeColumns(allColumnIds.slice(0, 1));
}

// --- 5. 数据加载逻辑 -------------------------------------------------------------

async function loadUserData() {
  if (!tsCode.value) return
  try {
    const res = await getUserStockData(tsCode.value)
    remark.value = res.data.remark || ''
    tags.value = res.data.tags || []
    
    const tagsRes = await getTagsHistory()
    allTags.value = tagsRes.data
  } catch (e) {
    console.error(e)
  }
}

async function saveUserData() {
  try {
    await updateUserStockData(tsCode.value, { remark: remark.value, tags: tags.value })
    ElMessage.success('保存成功')
    isEditing.value = false
    // Refresh history
    const tagsRes = await getTagsHistory()
    allTags.value = tagsRes.data
  } catch (e) {
    ElMessage.error('保存失败')
    console.error(e)
  }
}

function openFinanceCard() {
  if (!tsCode.value)
    return
  router.push(`/stock/${encodeURIComponent(tsCode.value)}`)
}

async function load() {
  if (!tsCode.value) {
    status.value = '请输入 ts_code'
    return
  }

  loading.value = true
  status.value = '加载中…'
  allPeriods.value = []
  allRows.value = []

  loadUserData()

  getIndexMemberByTsCode(tsCode.value).then((res) => {
    company.value = res.data
  })
  try {
    const res = await getFinanceTable(tsCode.value, years.value)
    status.value = ''
    allPeriods.value = res.data.periods || []
    allRows.value = res.data.rows || []
  }
  catch (e) {
    status.value = '网络或服务错误'
    console.error(e)
  }
  finally {
    loading.value = false
  }
}

// 组件加载后自动加载数据
watch(() => props.tscode, () => {
  tsCode.value = props.tscode
  load()
}, {
  immediate: true,
})
watch(years, load) // years 变化时重新加载
</script>

<template>
  <div class="detail-container">
    <div class="toolbar">
      <input v-model="tsCode" placeholder="输入 ts_code，如 603259.SH">
      <input v-model.number="years" type="number" min="3" max="10">
      <button :disabled="loading" @click="load">查询</button>
      <button :disabled="loading || !tsCode" @click="openFinanceCard">
        个股工作台
      </button>
      <button :disabled="loading" @click="filterLatestQAndQ4 = !filterLatestQAndQ4">
        {{ filterLatestQAndQ4 ? '显示全部季度' : '仅最新季度+历年Q4' }}
      </button>
      <span>{{ status }}</span>
      <div>
        <b class="mr-2">{{ company?.name || '无' }}</b>
        <span>{{ `${company?.l1Name}/${company?.l2Name}/${company?.l3Name}` }}</span>
      </div>
      <div class="ml-4 flex items-center gap-2">
        <el-input v-model="remark" placeholder="备注" style="width: 200px" @change="saveUserData" />
        <el-select
          v-model="tags"
          multiple
          filterable
          allow-create
          default-first-option
          placeholder="标签"
          style="width: 240px"
          @change="saveUserData"
        >
          <el-option
            v-for="item in allTags"
            :key="item"
            :label="item"
            :value="item"
          />
        </el-select>
      </div>
    </div>

    <div class="table-wrap">
      <AgGridVue
        style="width: 100%; height: 100%;"
        :column-defs="columnDefs"
        :row-data="viewRows"
        :row-height="32"
        :header-height="28"
        :default-col-def="defaultColDef"
        :suppress-row-transform="true"
        :animate-rows="true"
        @grid-ready="onGridReady"
      />
      <!-- <div style="width:600px">
        <img src="@/assets/600132.png" alt="" style="width:100%">
      </div> -->
    </div>
  </div>
</template>

<style scoped>
/* 保持原有的全局样式，但去除与 AG Grid 冲突的表格样式 */
.detail-container {
  margin: 10px auto;
  padding: 0 16px;
  width: 100%;
}

.toolbar {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 10px;
}

input,
button {
  font-size: 14px;
  padding: 8px 10px;
  border-radius: 6px;
  border: 1px solid #d0d5dd;
}

button {
  background: #1677ff;
  color: #fff;
  border: 1px solid #1677ff;
  cursor: pointer;
}

button:disabled {
  background: #9bbcf8;
  border-color: #9bbcf8;
  cursor: not-allowed;
}
.table-wrap{
    height: 800px;
    width: 100%;
    display: flex;
}
</style>
