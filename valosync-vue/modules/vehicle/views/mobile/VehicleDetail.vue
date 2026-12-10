<template>
  <view class="page">
    <view v-if="vehicle" class="card">
      <text class="plate">{{ vehicle.plateNo }}</text>
      <view v-for="f in fields" :key="f.key" class="row">
        <text class="row__label">{{ t(`vehicle.field.${f.key}`) }}</text>
        <text class="row__value">{{ f.value }}</text>
      </view>
    </view>
    <text v-if="usingMock" class="tip">{{ t('common.apiFallback') }}</text>
    <button class="back" @click="back">{{ t('common.back') }}</button>
  </view>
</template>

<script setup lang="ts">
  /**
   * 车辆详情（示例闭环 · Mobile 详情）
   * query.id 由生成的包装页（platform/mobile/src/pages/vehicle/detail.vue）从 onLoad 透传
   */
  import {
    getVehicle,
    MOCK_VEHICLES,
    VEHICLE_STATUS_DICT,
    type Vehicle,
  } from '@modules/vehicle/api'

  defineOptions({ name: 'VehicleDetail' })
  const props = defineProps<{ query?: Record<string, string | undefined> }>()

  const { t } = useI18n()
  const { labelOf } = useDict('vehicle_status', VEHICLE_STATUS_DICT)
  const vehicle = ref<Vehicle>()
  const usingMock = ref(false)

  const fields = computed(() => {
    const v = vehicle.value
    if (!v) return []
    return [
      { key: 'model', value: v.model },
      { key: 'status', value: labelOf(v.status) },
      { key: 'driver', value: v.driver },
      { key: 'mileage', value: v.mileage.toLocaleString() },
      { key: 'companyName', value: v.companyName },
      { key: 'updatedAt', value: formatDate(v.updatedAt, 'YYYY-MM-DD HH:mm') },
    ]
  })

  watch(
    () => props.query?.id,
    async (id) => {
      if (!id) return
      try {
        vehicle.value = await getVehicle(id)
      } catch {
        vehicle.value = MOCK_VEHICLES.find((v) => v.id === id) ?? MOCK_VEHICLES[0]
        usingMock.value = true
      }
    },
    { immediate: true }
  )

  const back = () => uni.navigateBack()
</script>

<style scoped>
  .page {
    padding: 24rpx;
  }
  .card {
    padding: 32rpx;
    background: #fff;
    border-radius: 16rpx;
  }
  .plate {
    display: block;
    margin-bottom: 24rpx;
    font-size: 40rpx;
    font-weight: 700;
  }
  .row {
    display: flex;
    justify-content: space-between;
    padding: 16rpx 0;
    border-bottom: 1px solid #f0f0f0;
  }
  .row__label {
    color: #909399;
  }
  .tip {
    display: block;
    margin-top: 16rpx;
    text-align: center;
    font-size: 24rpx;
    color: #e6a23c;
  }
  .back {
    margin-top: 32rpx;
  }
</style>
