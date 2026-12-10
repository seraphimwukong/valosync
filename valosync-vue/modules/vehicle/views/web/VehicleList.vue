<!-- 本页 ref/computed/useDict 未手动 import，由 auto-import 提供 -->
<template>
  <VsPageCard :title="t('vehicle.menu.list')">
    <template #extra>
      <el-tooltip :content="t('vehicle.noPermission')" :disabled="canAdd">
        <el-button type="primary" :disabled="!canAdd">{{ t('common.add') }}</el-button>
      </el-tooltip>
    </template>

    <el-alert :title="t('vehicle.autoImportTip')" type="success" :closable="false" show-icon />
    <el-alert
      v-if="usingMock"
      :title="t('common.apiFallback')"
      type="warning"
      :closable="false"
      class="mt-12"
      show-icon
    />

    <el-form :inline="true" :model="query" class="mt-16" @submit.prevent="search">
      <el-form-item :label="t('vehicle.field.plateNo')">
        <el-input v-model="query.plateNo" clearable />
      </el-form-item>
      <el-form-item :label="t('vehicle.field.status')">
        <el-select v-model="query.status" clearable style="width: 140px">
          <el-option v-for="o in statusOptions" :key="o.value" :label="o.label" :value="o.value" />
        </el-select>
      </el-form-item>
      <el-form-item>
        <el-button type="primary" native-type="submit">{{ t('common.search') }}</el-button>
        <el-button @click="reset">{{ t('common.reset') }}</el-button>
      </el-form-item>
    </el-form>

    <el-table v-loading="loading" :data="filtered" border>
      <el-table-column prop="plateNo" :label="t('vehicle.field.plateNo')" width="120" />
      <el-table-column prop="model" :label="t('vehicle.field.model')" />
      <el-table-column :label="t('vehicle.field.status')" width="100">
        <template #default="{ row }">
          <el-tag :type="dictTagType(row.status)">{{ labelOf(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="driver" :label="t('vehicle.field.driver')" width="100" />
      <el-table-column
        prop="mileage"
        :label="t('vehicle.field.mileage')"
        width="120"
        align="right"
      />
      <el-table-column prop="companyName" :label="t('vehicle.field.companyName')" />
      <el-table-column :label="t('vehicle.field.updatedAt')" width="180">
        <template #default="{ row }">{{ formatDate(row.updatedAt, 'YYYY-MM-DD HH:mm') }}</template>
      </el-table-column>
    </el-table>

    <div class="footer">
      <span class="muted">{{ tenantText }}</span>
      <el-pagination
        v-model:current-page="query.pageNo"
        :page-size="query.pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="load"
      />
    </div>
  </VsPageCard>
</template>

<script setup lang="ts">
  /**
   * 车辆台账（示例闭环 · Web 列表）
   * - 数据：api-client.get('/vehicle/info/page')，dev 下接口不通回退示例数据
   * - 免导入演示：ref / reactive / computed / onMounted（vue）、useI18n → t（vue-i18n）、
   *   useDict / usePermission（@packages/hooks）、useAppStore（@packages/stores）、formatDate（@packages/utils）
   *   均未手动 import，由 unplugin-auto-import 提供（类型见 types/auto-imports.d.ts）
   */
  import {
    getVehiclePage,
    MOCK_VEHICLES,
    VEHICLE_STATUS_DICT,
    type Vehicle,
    type VehicleQuery,
  } from '@modules/vehicle/api'

  defineOptions({ name: 'VehicleList' })

  const { t } = useI18n()
  const appStore = useAppStore()
  const { hasPermi } = usePermission()
  const { options: statusOptions, labelOf, itemOf } = useDict('vehicle_status', VEHICLE_STATUS_DICT)

  const loading = ref(false)
  const usingMock = ref(false)
  const rows = ref<Vehicle[]>([])
  const total = ref(0)
  const query = reactive<VehicleQuery>({ pageNo: 1, pageSize: 10, plateNo: '', status: undefined })

  const canAdd = computed(() => hasPermi('vehicle:info:add'))
  const tenantText = computed(() => `companyId: ${appStore.tenant.companyId ?? '-'}`)
  // 示例数据时在前端过滤；真实接口时由后端过滤
  const filtered = computed(() =>
    usingMock.value
      ? rows.value.filter(
          (r) =>
            (!query.plateNo || r.plateNo.includes(query.plateNo)) &&
            (!query.status || r.status === query.status)
        )
      : rows.value
  )
  const dictTagType = (v: unknown) =>
    itemOf(v)?.type as 'success' | 'primary' | 'warning' | undefined

  async function load() {
    loading.value = true
    try {
      const page = await getVehiclePage({ ...query })
      rows.value = page.list
      total.value = page.total
      usingMock.value = false
    } catch {
      if (!import.meta.env.DEV) throw new Error('vehicle page load failed')
      rows.value = MOCK_VEHICLES
      total.value = MOCK_VEHICLES.length
      usingMock.value = true
    } finally {
      loading.value = false
    }
  }

  const search = () => {
    query.pageNo = 1
    void load()
  }
  const reset = () => {
    query.plateNo = ''
    query.status = undefined
    search()
  }

  onMounted(load)
</script>

<style scoped>
  .mt-12 {
    margin-top: 12px;
  }
  .mt-16 {
    margin-top: 16px;
  }
  .footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-top: 16px;
  }
  .muted {
    color: #909399;
    font-size: 12px;
  }
</style>
