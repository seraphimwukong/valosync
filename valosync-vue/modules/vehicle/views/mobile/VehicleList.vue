<template>
  <view class="page">
    <view v-for="v in rows" :key="v.id" class="item" @click="open(v.id)">
      <view class="item__row">
        <text class="item__plate">{{ v.plateNo }}</text>
        <text class="item__status">{{ labelOf(v.status) }}</text>
      </view>
      <text class="item__sub">{{ v.model }} · {{ v.driver }}</text>
    </view>
    <text v-if="usingMock" class="tip">{{ t('common.apiFallback') }}</text>
  </view>
</template>

<script setup lang="ts">
  /** 移动端车辆列表（uni 组件），ref / useDict / useI18n 由 auto-import 提供 */
  import {
    getVehiclePage,
    MOCK_VEHICLES,
    VEHICLE_STATUS_DICT,
    type Vehicle,
  } from '@modules/vehicle/api'

  defineOptions({ name: 'VehicleList' })
  defineProps<{ query?: Record<string, string | undefined> }>()

  const { t } = useI18n()
  const { labelOf } = useDict('vehicle_status', VEHICLE_STATUS_DICT)
  const rows = ref<Vehicle[]>([])
  const usingMock = ref(false)

  const open = (id: string) => uni.navigateTo({ url: `/pages/vehicle/detail?id=${id}` })

  onMounted(async () => {
    try {
      rows.value = (await getVehiclePage({ pageNo: 1, pageSize: 20 })).list
    } catch {
      rows.value = MOCK_VEHICLES
      usingMock.value = true
    }
  })
</script>

<style scoped>
  .page {
    padding: 24rpx;
  }
  .item {
    margin-bottom: 20rpx;
    padding: 28rpx;
    background: #fff;
    border-radius: 16rpx;
  }
  .item__row {
    display: flex;
    justify-content: space-between;
  }
  .item__plate {
    font-size: 32rpx;
    font-weight: 600;
  }
  .item__status {
    color: #409eff;
  }
  .item__sub {
    display: block;
    margin-top: 8rpx;
    font-size: 26rpx;
    color: #909399;
  }
  .tip {
    display: block;
    text-align: center;
    font-size: 24rpx;
    color: #e6a23c;
  }
</style>
