<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { getReport, getReports, type ReportEntry } from '@/api/research'
import { renderReport } from '@/utils/reportPreview'

const props = defineProps<{ tscode: string }>()
const reports = ref<ReportEntry[]>([])
const content = ref('')
const format = ref<'markdown' | 'html'>('markdown')
const selected = ref('')
const error = ref('')
const loading = ref(false)
const reading = ref(false)
let version = 0
let contentVersion = 0
const preview = computed(() => renderReport(content.value, format.value))

watch(() => props.tscode, async (code) => {
  const current = ++version
  contentVersion++
  reports.value = []
  content.value = ''
  selected.value = ''
  error.value = ''
  loading.value = true
  reading.value = false
  try {
    const res = await getReports(code)
    if (current === version) reports.value = res.data
  } catch {
    if (current === version) error.value = '报告列表加载失败'
  } finally {
    if (current === version) loading.value = false
  }
}, { immediate: true })

async function read(name: string) {
  const current = ++contentVersion
  const code = props.tscode
  selected.value = name
  content.value = ''
  error.value = ''
  reading.value = true
  try {
    const res = await getReport(code, name)
    if (current === contentVersion && code === props.tscode) {
      content.value = res.data.content
      format.value = res.data.format || (/\.html?$/i.test(name) ? 'html' : 'markdown')
    }
  } catch {
    if (current === contentVersion) error.value = '报告读取失败，请重试'
  } finally {
    if (current === contentVersion) reading.value = false
  }
}
</script>

<template>
  <section class="reports">
    <h2>已有研究报告 <small>{{ reports.length }} 份</small></h2>
    <p v-if="loading">正在查找报告…</p>
    <p v-else-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!reports.length">还没有本地报告。通过 Codex 研究后，按仓库规范保存到 outputs/reports，便会出现在这里。</p>
    <div class="report-list">
      <button v-for="report in reports" :key="report.path" :class="{ active: selected === report.name }" type="button" @click="read(report.name)">
        {{ report.name }}
      </button>
    </div>
    <details v-if="selected" open>
      <summary>{{ selected }}</summary>
      <p v-if="reading" class="preview-status">正在生成预览…</p>
      <article v-else class="report-preview" v-html="preview" />
    </details>
  </section>
</template>

<style scoped>
.reports{padding:24px;background:white;border:1px solid #e2e8f0;border-radius:16px;margin:24px 0}.reports h2{font-size:19px}.reports small{font-size:13px;color:#64748b;margin-left:10px}.reports>p{color:#64748b;font-size:14px;line-height:1.8}.report-list{display:flex;gap:8px;flex-wrap:wrap}.report-list button{border:1px solid #dbe4ee;background:#f8fafc;color:#334e68;padding:10px;border-radius:8px;cursor:pointer;overflow-wrap:anywhere;text-align:left}.report-list button:hover{border-color:#94a3b8;background:#f1f5f9}.report-list .active{border-color:#0f766e;background:#f0fdfa;color:#0f766e}details{margin-top:20px}summary{cursor:pointer;font-weight:650;color:#334155;overflow-wrap:anywhere}.preview-status{padding:24px;color:#64748b;background:#f8fafc}.report-preview{max-height:70vh;margin-top:14px;padding:clamp(18px,3vw,36px);overflow:auto;border:1px solid #e2e8f0;border-radius:12px;background:#fff;color:#334155;font:15px/1.8 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;overflow-wrap:anywhere}.report-preview :deep(h1),.report-preview :deep(h2),.report-preview :deep(h3),.report-preview :deep(h4){color:#0f172a;line-height:1.35}.report-preview :deep(h1){margin:0 0 24px;padding-bottom:12px;border-bottom:1px solid #e2e8f0;font-size:28px}.report-preview :deep(h2){margin:32px 0 14px;font-size:22px}.report-preview :deep(h3){margin:26px 0 12px;font-size:18px}.report-preview :deep(p){margin:0 0 14px}.report-preview :deep(ul),.report-preview :deep(ol){padding-left:24px}.report-preview :deep(li){margin:5px 0}.report-preview :deep(a){color:#0f766e;text-decoration:underline;text-underline-offset:3px}.report-preview :deep(blockquote){margin:18px 0;padding:10px 18px;border-left:4px solid #14b8a6;background:#f0fdfa;color:#475569}.report-preview :deep(pre){padding:16px;overflow:auto;border-radius:8px;background:#0f172a;color:#e2e8f0;font:13px/1.65 ui-monospace,SFMono-Regular,Menlo,monospace}.report-preview :deep(code){padding:2px 5px;border-radius:4px;background:#f1f5f9;color:#be123c;font:0.9em ui-monospace,SFMono-Regular,Menlo,monospace}.report-preview :deep(pre code){padding:0;background:transparent;color:inherit}.report-preview :deep(.table-scroll){margin:18px 0;overflow-x:auto}.report-preview :deep(table){width:100%;border-collapse:collapse;font-size:14px}.report-preview :deep(th),.report-preview :deep(td){padding:9px 12px;border:1px solid #cbd5e1;text-align:left;vertical-align:top}.report-preview :deep(th){background:#f1f5f9;color:#0f172a}.report-preview :deep(tr:nth-child(even) td){background:#f8fafc}.report-preview :deep(img){display:block;max-width:100%;height:auto;margin:18px auto;border-radius:8px}.report-preview :deep(hr){margin:28px 0;border:0;border-top:1px solid #e2e8f0}@media(max-width:640px){.reports{padding:16px}.report-preview{padding:16px;font-size:14px}.report-preview :deep(h1){font-size:23px}}
</style>
