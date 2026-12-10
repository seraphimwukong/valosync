<template>
  <VsPageCard :title="t('common.appTitle')">
    <el-row :gutter="16">
      <el-col v-for="m in cards" :key="m.path" :xs="24" :sm="12" :md="8" :lg="6">
        <el-card shadow="hover" class="card" @click="router.push(m.path)">
          <strong>{{ t(m.title) }}</strong>
          <p class="muted">{{ m.path }}</p>
        </el-card>
      </el-col>
    </el-row>
    <p class="muted">env: {{ env }} · {{ buildTime }}</p>
  </VsPageCard>
</template>

<script setup lang="ts">
  import { menuRoutes } from '@/router'

  defineOptions({ name: 'HomePage' })

  const { t } = useI18n()
  const router = useRouter()
  const env = __APP_ENV__
  const buildTime = __APP_BUILD_TIME__
  const cards = menuRoutes.map((r) => ({ path: r.path, title: String(r.meta?.title ?? '') }))
</script>

<style scoped>
  .card {
    margin-bottom: 16px;
    cursor: pointer;
  }
  .muted {
    color: #909399;
    font-size: 12px;
  }
</style>
