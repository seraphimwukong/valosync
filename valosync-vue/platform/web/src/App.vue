<template>
  <el-config-provider :locale="elLocale">
    <RouterView />
    <MissingKeysPanel v-if="isDev" />
  </el-config-provider>
</template>

<script setup lang="ts">
  import zhCn from 'element-plus/es/locale/lang/zh-cn'
  import en from 'element-plus/es/locale/lang/en'
  import MissingKeysPanel from '@/components/MissingKeysPanel.vue'

  const { locale } = useI18n()
  const isDev = import.meta.env.DEV
  const elLocale = computed(() => (locale.value === 'en-US' ? en : zhCn))
</script>
