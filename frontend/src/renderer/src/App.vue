<script setup lang="ts">
// 应用壳：左侧菜单 + 顶部栏 + 中间内容区
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NConfigProvider, NLayout, NLayoutSider, NLayoutHeader, NLayoutContent, NMenu, NButton } from 'naive-ui'
import type { MenuOption } from 'naive-ui'

// 路由实例
const router = useRouter()
const route = useRoute()

// 侧边栏是否折叠
const collapsed = ref(false)
// 当前激活的菜单 key（和路由 name 对应）
const activeKey = ref<string>('dashboard')

// 监听路由变化，自动更新激活菜单
watch(
  () => route.name,
  (name) => {
    if (typeof name === 'string') activeKey.value = name
  },
  { immediate: true }
)

// 左侧菜单项配置
const menuOptions = computed<MenuOption[]>(() => [
  {
    label: '仪表盘',
    key: 'dashboard'
  },
  {
    label: '专注模式',
    key: 'focus'
  },
  {
    label: '设置',
    key: 'settings'
  }
])

// 点击菜单时，按路由 name 跳转
function onMenuUpdate(key: string) {
  router.push({ name: key as any })
}
</script>

<template>
  <n-config-provider>
    <n-layout position="absolute" has-sider class="app-root">
      <!-- 左侧菜单栏 -->
      <n-layout-sider
        bordered
        collapse-mode="width"
        :collapsed-width="64"
        :width="240"
        :collapsed="collapsed"
        class="sider"
      >
        <div class="brand">
          <div class="brand-dot" />
          <div v-if="!collapsed" class="brand-title">TimeTracker</div>
        </div>
        <n-menu :value="activeKey" :options="menuOptions" @update:value="onMenuUpdate" />
      </n-layout-sider>

      <!-- 右侧主区域：顶部 + 内容 -->
      <n-layout>
        <n-layout-header bordered class="header">
          <div class="header-left">
            <n-button quaternary size="small" @click="collapsed = !collapsed">菜单</n-button>
          </div>
          <div class="header-right">
            <span class="header-subtitle">专注与统计，一屏搞定</span>
          </div>
        </n-layout-header>
        <n-layout-content class="content">
          <!-- 子路由页面渲染入口 -->
          <router-view v-slot="{ Component }">
            <keep-alive>
              <component :is="Component" />
            </keep-alive>
          </router-view>
        </n-layout-content>
      </n-layout>
    </n-layout>
  </n-config-provider>
</template>

<style scoped>
.app-root {
  height: 100vh;
}

.sider {
  padding: 14px 10px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 10px 16px 10px;
}

.brand-dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background: linear-gradient(135deg, #18a058 0%, #36ad6a 45%, #70c0e8 100%);
  box-shadow: 0 0 0 4px rgba(24, 160, 88, 0.15);
}

.brand-title {
  font-weight: 800;
  letter-spacing: 0.2px;
  font-size: 16px;
}

.header {
  height: 56px;
  padding: 0 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-subtitle {
  opacity: 0.75;
  font-size: 13px;
}

.content {
  height: calc(100vh - 56px);
  overflow: auto;
  padding: 18px;
}
</style>
