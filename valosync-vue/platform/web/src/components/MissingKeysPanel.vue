<template>
  <div v-if="missingKeys.size" class="missing-keys">
    <el-badge :value="missingKeys.size" type="warning">
      <el-button size="small" type="warning" plain @click="open = !open">i18n</el-button>
    </el-badge>
    <ul v-if="open" class="missing-keys__list">
      <li class="missing-keys__title">{{ t('common.missingKeys') }}</li>
      <li v-for="k in missingKeys" :key="k">{{ k }}</li>
    </ul>
  </div>
</template>

<script setup lang="ts">
  /** dev 缺失翻译告警面板（数据源 @packages/i18n 的 missingKeys） */
  import { missingKeys } from '@packages/i18n'

  defineOptions({ name: 'MissingKeysPanel' })

  const { t } = useI18n()
  const open = ref(false)
</script>

<style scoped>
  .missing-keys {
    position: fixed;
    right: 16px;
    bottom: 16px;
    z-index: 3000;
  }
  .missing-keys__list {
    position: absolute;
    right: 0;
    bottom: 40px;
    max-height: 300px;
    width: 320px;
    margin: 0;
    padding: 8px 12px;
    overflow: auto;
    font-size: 12px;
    list-style: none;
    background: #fffbe6;
    border: 1px solid #ffe58f;
    border-radius: 6px;
  }
  .missing-keys__title {
    margin-bottom: 4px;
    font-weight: 600;
  }
</style>
