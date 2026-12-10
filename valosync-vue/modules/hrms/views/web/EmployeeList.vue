<template>
  <VsPageCard :title="t('hrms.menu.employee')">
    <el-alert :title="t('hrms.placeholder')" type="info" :closable="false" show-icon />
    <el-table v-loading="loading" :data="rows" class="mt-16" :empty-text="t('common.empty')">
      <el-table-column type="index" width="60" />
      <el-table-column prop="name" label="Name" />
    </el-table>
  </VsPageCard>
</template>

<script setup lang="ts">
  /** 员工管理（骨架页）。ref / useI18n 由 auto-import 提供 */
  import { getEmployeePage } from '@modules/hrms/api'

  defineOptions({ name: 'EmployeeList' })

  const { t } = useI18n()
  const loading = ref(false)
  const rows = ref<Record<string, unknown>[]>([])

  onMounted(async () => {
    loading.value = true
    try {
      rows.value = (await getEmployeePage({ pageNo: 1, pageSize: 10 })).list
    } catch {
      rows.value = []
    } finally {
      loading.value = false
    }
  })
</script>

<style scoped>
  .mt-16 {
    margin-top: 16px;
  }
</style>
