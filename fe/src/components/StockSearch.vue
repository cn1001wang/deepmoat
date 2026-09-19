<script setup lang="ts">
import { ref, watch, onBeforeUnmount } from 'vue'
import { searchStocks, type StockSuggestion } from '@/api/research'
const emit = defineEmits<{ select: [stock: StockSuggestion] }>()
const query = ref(''), results = ref<StockSuggestion[]>([]), loading = ref(false), error = ref(''), open = ref(false), selected = ref(0)
let timer: ReturnType<typeof setTimeout> | undefined
let version = 0
watch(query, (value) => {
  clearTimeout(timer)
  const current = ++version
  results.value = []; error.value = ''; selected.value = 0; open.value = true; loading.value = !!value.trim()
  if (!value.trim()) return
  timer = setTimeout(async () => {
    try { const res = await searchStocks(value.trim()); if (current === version) results.value = res.data }
    catch { if (current === version) error.value = '搜索失败，请检查服务后重试' }
    finally { if (current === version) loading.value = false }
  }, 180)
})
function choose(stock?: StockSuggestion) { if (stock) { open.value = false; emit('select', stock) } }
function move(delta: number) { if (results.value.length) selected.value = (selected.value + delta + results.value.length) % results.value.length }
onBeforeUnmount(() => { clearTimeout(timer); version++ })
</script>
<template>
  <div class="stock-search">
    <label class="search-label" for="stock-query">搜索股票</label>
    <input id="stock-query" v-model="query" role="combobox" autocomplete="off" placeholder="输入股票名称、代码或拼音，如 茅台 / 600519" :aria-expanded="open && !!query" aria-controls="stock-options" :aria-activedescendant="results.length && open ? `stock-option-${selected}` : undefined" @focus="open = true" @keydown.down.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.enter.prevent="choose(results[selected])" @keydown.esc="open = false" @blur="open = false">
    <div v-if="open && query.trim()" id="stock-options" class="suggestions" role="listbox">
      <p v-if="loading" role="status">搜索中…</p><p v-else-if="error" role="alert">{{ error }}</p><p v-else-if="!results.length">没有找到匹配股票，请换个关键词</p>
      <button v-for="(stock, i) in results" :id="`stock-option-${i}`" :key="stock.tsCode" role="option" :aria-selected="i === selected" :class="{ selected: i === selected }" @mousedown.prevent @click="choose(stock)"><strong>{{ stock.name }}</strong><span>{{ stock.tsCode }}</span><small>{{ stock.industry }}</small></button>
    </div>
  </div>
</template>
<style scoped>
.stock-search{position:relative;width:100%;max-width:780px}.search-label{display:block;font-size:14px;color:#52606d;margin-bottom:10px}.stock-search input{box-sizing:border-box;width:100%;padding:20px 24px;border:1px solid #cbd5e1;border-radius:14px;background:white;font-size:17px;outline:none}.stock-search input:focus{border-color:#0f766e;box-shadow:0 0 0 4px #0f766e12}.suggestions{position:absolute;z-index:20;top:100%;margin-top:8px;width:100%;background:white;border:1px solid #e2e8f0;border-radius:14px;box-shadow:0 20px 45px #102a4320;overflow:hidden}.suggestions p{padding:12px 20px;color:#64748b}.suggestions button{width:100%;display:flex;gap:16px;align-items:center;text-align:left;border:0;background:white;padding:15px 20px;cursor:pointer;font-size:15px}.suggestions button.selected,.suggestions button:hover{background:#edf7f5}.suggestions span{font-family:monospace;color:#64748b}.suggestions small{margin-left:auto;color:#64748b}@media(max-width:600px){.stock-search input{font-size:14px;padding:18px 12px}.suggestions small{display:none}}
</style>
