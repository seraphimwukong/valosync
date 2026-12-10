<template>
  <VsPageCard :title="t('baseSystem.menu.dict')">
    <el-alert :title="t('baseSystem.placeholder')" type="info" :closable="false" show-icon />
  </VsPageCard>
</template>

<script setup lang="ts">
  defineOptions({ name: 'DictList' })

  const { t } = useI18n()
</script>
