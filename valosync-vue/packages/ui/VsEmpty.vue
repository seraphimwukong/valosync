<template>
  <div class="vs-empty">
    <div class="vs-empty__icon">∅</div>
    <p class="vs-empty__text">{{ text }}</p>
  </div>
</template>

<script setup lang="ts">
  defineOptions({ name: 'VsEmpty' })
  withDefaults(defineProps<{ text?: string }>(), { text: 'No data' })
</script>

<style scoped>
  .vs-empty {
    padding: 40px 0;
    text-align: center;
    color: #999;
  }
  .vs-empty__icon {
    font-size: 32px;
  }
</style>
