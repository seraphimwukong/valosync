<template>
  <el-result icon="warning" title="404" sub-title="Page not found">
    <template #extra>
      <el-button type="primary" @click="router.push('/')">{{ t('common.home') }}</el-button>
    </template>
  </el-result>
</template>

<script setup lang="ts">
  defineOptions({ name: 'NotFound' })

  const { t } = useI18n()
  const router = useRouter()
</script>
