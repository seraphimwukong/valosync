<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '64px' : '220px'" class="layout__aside">
      <div class="layout__logo">{{ collapsed ? 'VS' : t('common.appTitle') }}</div>
      <el-menu
        :default-active="route.path"
        :collapse="collapsed"
        router
        background-color="#001529"
        text-color="#c0c4cc"
        active-text-color="#fff"
      >
        <el-menu-item index="/home">
          <el-icon><component :is="icon('HomeFilled')" /></el-icon>
          <template #title>{{ t('common.home') }}</template>
        </el-menu-item>
        <el-sub-menu v-for="m in menus" :key="m.path" :index="m.path">
          <template #title>
            <el-icon><component :is="icon(m.meta?.icon)" /></el-icon>
            <span>{{ t(m.meta?.title ?? '') }}</span>
          </template>
          <el-menu-item
            v-for="c in visibleChildren(m)"
            :key="c.path"
            :index="`${m.path}/${c.path}`"
          >
            {{ t(c.meta?.title ?? '') }}
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="layout__header">
        <el-button text @click="collapsed = !collapsed">
          <el-icon><component :is="icon(collapsed ? 'Expand' : 'Fold')" /></el-icon>
        </el-button>
        <div class="layout__right">
          <el-select :model-value="locale" size="small" style="width: 110px" @change="onLocale">
            <el-option label="简体中文" value="zh-CN" />
            <el-option label="English" value="en-US" />
          </el-select>
          <el-button text @click="logout">{{ t('common.logout') }}</el-button>
        </div>
      </el-header>
      <el-main class="layout__main">
        <RouterView />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
  import * as Icons from '@element-plus/icons-vue'
  import type { Component } from 'vue'
  import type { RouteRecordRaw } from 'vue-router'
  import type { SupportLocale } from '@packages/i18n'
  import { menuRoutes } from '@/router'
  import { setLocale } from '@/i18n'
  import { baseSystem } from '@/modules'

  defineOptions({ name: 'BasicLayout' })

  const { t, locale } = useI18n()
  const route = useRoute()
  const router = useRouter()
  const appStore = useAppStore()
  const { hasPermi } = usePermission()
  const collapsed = ref(false)

  const icon = (name?: unknown): Component =>
    (Icons as Record<string, Component>)[String(name)] ?? Icons.Menu
  const visibleChildren = (r: RouteRecordRaw) =>
    (r.children ?? []).filter(
      (c) => !c.meta?.hidden && (!c.meta?.permission || hasPermi(c.meta.permission))
    )
  const menus = computed(() =>
    menuRoutes.filter((r) => !r.meta?.hidden && visibleChildren(r).length)
  )

  const onLocale = (l: SupportLocale) => {
    setLocale(l)
    appStore.setLocale(l)
  }

  async function logout() {
    await baseSystem.signOut()
    await router.push('/login')
  }
</script>

<style scoped>
  .layout {
    height: 100vh;
  }
  .layout__aside {
    background: #001529;
    transition: width 0.2s;
    overflow-x: hidden;
  }
  .layout__aside :deep(.el-menu) {
    border-right: none;
  }
  .layout__logo {
    height: 56px;
    line-height: 56px;
    color: #fff;
    font-weight: 600;
    text-align: center;
    white-space: nowrap;
  }
  .layout__header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #fff;
    border-bottom: 1px solid #ebeef5;
  }
  .layout__right {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .layout__main {
    background: #f0f2f5;
  }
</style>
