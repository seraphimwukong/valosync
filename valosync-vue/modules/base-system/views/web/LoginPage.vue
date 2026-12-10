<template>
  <div class="login">
    <el-card class="login__card" shadow="always">
      <h2 class="login__title">{{ t('common.appTitle') }}</h2>
      <el-form :model="form" label-position="top" @submit.prevent="onSubmit">
        <el-form-item :label="t('baseSystem.login.tenant')">
          <el-input v-model="form.tenantName" />
        </el-form-item>
        <el-form-item :label="t('baseSystem.login.username')">
          <el-input v-model="form.username" autocomplete="username" />
        </el-form-item>
        <el-form-item :label="t('baseSystem.login.password')">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            autocomplete="current-password"
          />
        </el-form-item>
        <el-button type="primary" native-type="submit" :loading="loading" class="login__btn">
          {{ t('baseSystem.login.submit') }}
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
  /** Web 登录页：ref / reactive / useI18n / useRouter 由 auto-import 提供 */
  import { ElMessage } from 'element-plus'
  import { HttpError } from '@packages/api-client'
  import { signIn } from '@modules/base-system/session'

  defineOptions({ name: 'LoginPage' })

  const { t } = useI18n()
  const router = useRouter()
  const route = useRoute()
  const loading = ref(false)
  const form = reactive({ tenantName: '', username: 'admin', password: '' })

  async function onSubmit() {
    if (!form.username || !form.password) return ElMessage.warning(t('baseSystem.login.required'))
    loading.value = true
    try {
      // 生产环境：password 需先用后端公钥 rsaOaepEncrypt(password, publicKey) 加密（见 @packages/utils）
      const { mocked } = await signIn({ ...form }, import.meta.env.DEV)
      ElMessage.success(t(mocked ? 'baseSystem.login.devMock' : 'baseSystem.login.success'))
      await router.replace((route.query.redirect as string) || '/')
    } catch (e) {
      // HttpError 已由 api-client 的 onError 弹过提示；其余异常（如存储/加密失败）在这里兜底，避免“点了没反应”
      if (!(e instanceof HttpError)) ElMessage.error((e as Error)?.message || String(e))
    } finally {
      loading.value = false
    }
  }
</script>

<style scoped>
  .login {
    display: flex;
    align-items: center;
    justify-content: center;
    min-height: 100vh;
    background: linear-gradient(135deg, #1f3a68, #3a7bd5);
  }
  .login__card {
    width: 380px;
  }
  .login__title {
    margin: 0 0 24px;
    text-align: center;
  }
  .login__btn {
    width: 100%;
  }
</style>
