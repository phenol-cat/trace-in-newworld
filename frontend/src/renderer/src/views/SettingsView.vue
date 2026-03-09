<script setup lang="ts">
// 设置页：允许用户修改后端 API 地址
import { computed } from 'vue'
import { NCard, NInput, NForm, NFormItem, NButton, NSpace, NAlert } from 'naive-ui'
import { useApiBaseUrl } from '../api/client'

// 与 localStorage 绑定的 baseUrl
const baseUrl = useApiBaseUrl()

// 自动去掉多余的结尾斜杠，保证拼接路径时不会出现 //
const normalized = computed(() => baseUrl.value.trim().replace(/\/+$/, ''))

function apply() {
  baseUrl.value = normalized.value
}

function reset() {
  baseUrl.value = 'http://127.0.0.1:8000'
}
</script>

<template>
  <div class="wrap">
    <n-card title="设置" size="large">
      <n-alert type="info" :bordered="false" style="margin-bottom: 12px">
        默认后端地址是 <code>http://127.0.0.1:8000</code>。如果你把后端跑在别的端口/机器上，在这里改即可（不会改动后端）。
      </n-alert>
      <n-form label-placement="left" label-width="120">
        <n-form-item label="后端 API BaseURL">
          <n-input v-model:value="baseUrl" placeholder="例如 http://127.0.0.1:8000" />
        </n-form-item>
        <n-form-item label="规范化预览">
          <code>{{ normalized || '(空)' }}</code>
        </n-form-item>
        <n-form-item>
          <n-space>
            <n-button type="primary" @click="apply">应用</n-button>
            <n-button @click="reset">恢复默认</n-button>
          </n-space>
        </n-form-item>
      </n-form>
    </n-card>
  </div>
</template>

<style scoped>
.wrap {
  max-width: 920px;
}
</style>



