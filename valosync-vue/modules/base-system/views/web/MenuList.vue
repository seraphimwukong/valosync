<template>
  <VsPageCard :title="t('baseSystem.menu.menu')">
    <el-alert :title="t('baseSystem.placeholder')" type="info" :closable="false" show-icon />
  </VsPageCard>
</template>

<script setup lang="ts">
  defineOptions({ name: 'MenuList' })

  const { t } = useI18n()
</script>
