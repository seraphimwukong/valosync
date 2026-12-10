<template>
  <VsPageCard :title="t('baseSystem.menu.user')">
    <el-alert :title="t('baseSystem.placeholder')" type="info" :closable="false" show-icon />
  </VsPageCard>
</template>

<script setup lang="ts">
  defineOptions({ name: 'UserList' })

  const { t } = useI18n()
</script>
