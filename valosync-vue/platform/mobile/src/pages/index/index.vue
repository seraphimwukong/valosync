<template>
  <view class="home">
    <view class="home__header">
      <text class="home__title">{{ t('common.appTitle') }}</text>
      <text class="home__lang" @click="toggleLocale">{{ locale === 'zh-CN' ? 'EN' : '中' }}</text>
    </view>
    <view class="grid">
      <view v-for="e in entries" :key="e.url" class="grid__item" @click="go(e.url)">
        <text class="grid__text">{{ e.title }}</text>
      </view>
    </view>
    <button v-if="token.isLogin" class="home__logout" @click="logout">
      {{ t('common.logout') }}
    </button>
  </view>
</template>

<script setup lang="ts">
  /** 移动端首页：入口由各模块 mobileRoutes 聚合 */
  import { onShow } from '@dcloudio/uni-app'
  import { useTokenStore } from '@packages/stores'
  import { baseSystem, mobileModules } from '@/modules'
  import { setLocale } from '@/i18n'

  const { t, locale } = useI18n()
  const token = useTokenStore()

  const entries = computed(() =>
    mobileModules
      .filter((m) => m.name !== 'base-system')
      .flatMap((m) =>
        m.mobileRoutes
          .filter((r) => r.path !== 'detail')
          .map((r) => ({
            url: `/pages/${m.name}/${r.path}`,
            title: String(r.style?.navigationBarTitleText ?? r.path),
          }))
      )
  )

  onShow(async () => {
    await token.restore()
    if (!token.isLogin) return uni.reLaunch({ url: '/pages/base-system/login' })
    await baseSystem.ensureAuth().catch(() => undefined)
  })

  const go = (url: string) => uni.navigateTo({ url })
  const toggleLocale = () => setLocale(locale.value === 'zh-CN' ? 'en-US' : 'zh-CN')
  const logout = async () => {
    await baseSystem.signOut()
    uni.reLaunch({ url: '/pages/base-system/login' })
  }
</script>

<style scoped>
  .home {
    padding: 32rpx;
  }
  .home__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 32rpx;
  }
  .home__title {
    font-size: 40rpx;
    font-weight: 600;
  }
  .home__lang {
    padding: 8rpx 20rpx;
    color: #1f3a68;
    border: 1px solid #1f3a68;
    border-radius: 24rpx;
  }
  .grid {
    display: flex;
    flex-wrap: wrap;
    gap: 24rpx;
  }
  .grid__item {
    display: flex;
    align-items: center;
    justify-content: center;
    width: calc(50% - 12rpx);
    height: 160rpx;
    background: #fff;
    border-radius: 16rpx;
    box-shadow: 0 2rpx 8rpx rgb(0 0 0 / 6%);
  }
  .grid__text {
    font-size: 30rpx;
  }
  .home__logout {
    margin-top: 48rpx;
  }
</style>
