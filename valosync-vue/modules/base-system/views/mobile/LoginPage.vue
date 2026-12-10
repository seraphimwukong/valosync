<template>
  <view class="login">
    <text class="login__title">{{ t('common.appTitle') }}</text>
    <view class="login__field">
      <text class="login__label">{{ t('baseSystem.login.username') }}</text>
      <input v-model="form.username" class="login__input" />
    </view>
    <view class="login__field">
      <text class="login__label">{{ t('baseSystem.login.password') }}</text>
      <input v-model="form.password" class="login__input" password />
    </view>
    <button class="login__btn" :loading="loading" @click="onSubmit">
      {{ t('baseSystem.login.submit') }}
    </button>
  </view>
</template>

<script setup lang="ts">
  /** 移动端登录页（uni 组件 view/text/input/button） */
  import { HttpError } from '@packages/api-client'
  import { signIn } from '@modules/base-system/session'

  defineOptions({ name: 'LoginPage' })
  defineProps<{ query?: Record<string, string | undefined> }>()

  const { t } = useI18n()
  const loading = ref(false)
  const form = reactive({ username: 'admin', password: '' })

  async function onSubmit() {
    if (!form.username || !form.password) {
      uni.showToast({ title: t('baseSystem.login.required'), icon: 'none' })
      return
    }
    loading.value = true
    try {
      const { mocked } = await signIn({ ...form }, import.meta.env.DEV)
      uni.showToast({
        title: t(mocked ? 'baseSystem.login.devMock' : 'baseSystem.login.success'),
        icon: 'none',
      })
      uni.reLaunch({ url: '/pages/index/index' })
    } catch (e) {
      // HttpError 已由 api-client 的 onError 提示；其余异常（如存储/加密失败）在这里兜底
      if (!(e instanceof HttpError))
        uni.showToast({ title: (e as Error)?.message || String(e), icon: 'none' })
    } finally {
      loading.value = false
    }
  }
</script>

<style scoped>
  .login {
    display: flex;
    flex-direction: column;
    gap: 32rpx;
    min-height: 100vh;
    padding: 160rpx 48rpx 0;
    background: #f5f7fa;
    box-sizing: border-box;
  }
  .login__title {
    margin-bottom: 48rpx;
    font-size: 44rpx;
    font-weight: 600;
    text-align: center;
  }
  .login__field {
    display: flex;
    flex-direction: column;
    gap: 12rpx;
  }
  .login__label {
    font-size: 26rpx;
    color: #606266;
  }
  .login__input {
    height: 88rpx;
    padding: 0 24rpx;
    background: #fff;
    border-radius: 12rpx;
  }
  .login__btn {
    margin-top: 32rpx;
    color: #fff;
    background: #1f3a68;
  }
</style>
