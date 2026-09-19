<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { getSyncJobs, launchSync, type SyncJob } from '@/api/research'
const jobs = ref<SyncJob[]>([]), error = ref(''), submitting = ref(false), initialized = ref(false)
const busy = computed(() => submitting.value || jobs.value.some(j => ['starting', 'running'].includes(j.status)))
const labels: Record<string,string> = { starting:'启动中', running:'运行中', completed:'进程已完成', failed:'失败', interrupted:'进程中断' }
let timer: ReturnType<typeof setTimeout> | undefined, stopped = false
async function refresh() {
  clearTimeout(timer)
  try { const res = await getSyncJobs(); jobs.value = res.data; error.value = ''; initialized.value = true }
  catch { error.value = '无法读取同步状态。请确认后端已重启，并通过本机 localhost 访问。' }
  finally { if (!stopped) timer = setTimeout(refresh, busy.value ? 3000 : 15000) }
}
async function launch(mode: 'daily'|'full') {
  submitting.value = true
  try { await launchSync(mode); await refresh() } catch { error.value = '启动失败，请查看错误提示并刷新任务状态' }
  finally { submitting.value = false }
}
onMounted(refresh)
onBeforeUnmount(() => { stopped = true; clearTimeout(timer) })
</script>
<template><main class="sync-page"><router-link to="/">← 研究首页</router-link><h1>数据同步</h1><p>在网页启动已有同步流程，关掉页面后任务仍继续。刷新后可查看任务与日志。</p><div class="modes"><article><h2>日常更新</h2><p>等价于 uv run python -m app.worker.sync --daily。更新最近 7 天 daily_basic，不更新财务三表。</p><button :disabled="busy || !initialized" @click="launch('daily')">启动日常同步</button></article><article><h2>季度全量</h2><p>使用 sync_all.sh 的全部模块、P/D/I 主营类型与单线程默认参数；增量补齐，不执行覆盖删除。</p><button :disabled="busy || !initialized" @click="launch('full')">启动全量同步</button></article></div><p>“进程已完成”表示命令正常退出；原脚本可能记录逐股失败，请结合日志检查数据覆盖。网页任务互斥，命令行任务请避免同时运行。</p><p v-if="error" role="alert" class="error">{{ error }}</p><button @click="refresh">刷新状态</button><p v-if="initialized && !jobs.length">暂无网页同步记录</p><article v-for="job in jobs" :key="job.id" class="job"><h3>{{ job.mode === 'daily' ? '日常同步' : '季度全量' }} · {{ labels[job.status] || job.status }}</h3><p>{{ new Date(job.startedAt).toLocaleString() }} <span v-if="job.finishedAt"> → {{ new Date(job.finishedAt).toLocaleString() }}</span><span v-if="job.exitCode != null"> · 退出码 {{ job.exitCode }}</span></p><details :open="job.status === 'running' || job.status === 'failed'"><summary>查看日志（末尾 24 KB）</summary><pre>{{ job.log || '等待日志输出…' }}</pre></details></article></main></template>
<style scoped>.sync-page{max-width:1100px;padding:32px;margin:auto;color:#102a43}.sync-page a{color:#0f766e}.sync-page p{color:#64748b;line-height:1.8}.modes{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:32px 0}article{background:white;border:1px solid #dbe4ee;border-radius:16px;padding:24px}button{padding:12px 20px;background:#0f766e;color:white;border:0;border-radius:8px;cursor:pointer}button:disabled{opacity:.45;cursor:wait}.job{margin-top:20px}.error{color:#be123c!important}pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:480px;overflow:auto;font-size:12px;background:#102a43;color:#e2e8f0;padding:20px}@media(max-width:700px){.modes{grid-template-columns:1fr}.sync-page{padding:20px}}</style>
