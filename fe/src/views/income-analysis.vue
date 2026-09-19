<script setup lang="ts">
import StockCard from './stock-card.vue'
defineProps<{ tscode: string }>()
</script>
<template><StockCard :key="tscode" :tscode="tscode" /></template>
