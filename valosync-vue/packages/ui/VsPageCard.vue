<template>
  <section class="vs-page-card">
    <header v-if="title || $slots.extra" class="vs-page-card__header">
      <h3 class="vs-page-card__title">{{ title }}</h3>
      <div class="vs-page-card__extra"><slot name="extra" /></div>
    </header>
    <div class="vs-page-card__body"><slot /></div>
  </section>
</template>

<script setup lang="ts">
  defineOptions({ name: 'VsPageCard' })
  defineProps<{ title?: string }>()
</script>

<style scoped>
  .vs-page-card {
    background: var(--vs-card-bg, #fff);
    border-radius: 8px;
    padding: 16px 20px;
    box-shadow: 0 1px 4px rgb(0 0 0 / 6%);
  }
  .vs-page-card__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;
  }
  .vs-page-card__title {
    margin: 0;
    font-size: 16px;
    font-weight: 600;
  }
</style>
