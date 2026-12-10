<template>
  <VsPageCard :title="t('baseSystem.menu.role')">
    <el-alert :title="t('baseSystem.placeholder')" type="info" :closable="false" show-icon />
  </VsPageCard>
</template>

<script setup lang="ts">
  defineOptions({ name: 'RoleList' })

  const { t } = useI18n()
</script>
