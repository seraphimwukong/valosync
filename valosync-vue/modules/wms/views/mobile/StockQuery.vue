<template>
  <view class="page">
    <view class="card">
      <text class="title">{{ t('wms.mobile.stock') }}</text>
      <text class="desc">{{ t('wms.placeholder') }}</text>
    </view>
  </view>
</template>

<script setup lang="ts">
  /** 移动端：库存查询（骨架页，只用 uni 组件 view/text/button） */
  defineOptions({ name: 'StockQuery' })
  defineProps<{ query?: Record<string, string | undefined> }>()

  const { t } = useI18n()
</script>

<style scoped>
  .page {
    padding: 24rpx;
  }
  .card {
    display: flex;
    flex-direction: column;
    gap: 12rpx;
    padding: 32rpx;
    background: #fff;
    border-radius: 16rpx;
  }
  .title {
    font-size: 32rpx;
    font-weight: 600;
  }
  .desc {
    font-size: 26rpx;
    color: #909399;
  }
</style>
