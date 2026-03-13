<script setup lang="ts">
// 专注页：控制开始/结束专注，并展示专注纯度结果
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  NCard,
  NForm,
  NFormItem,
  NInput,
  NInputNumber,
  NSelect,
  NSpace,
  NButton,
  NAlert,
  NProgress,
  NStatistic,
  NGrid,
  NGi
} from 'naive-ui'
import { useLocalStorage } from '@vueuse/core'
import { startFocus, endFocus } from '../api/focus'
import { useApiBaseUrl } from '../api/client'
import { formatDuration, formatPercent } from '../utils/format'
import type { FocusEndResponse } from '../api/types'

const baseUrl = useApiBaseUrl()

// 表单字段，使用 localStorage 记住上次输入
const taskName = useLocalStorage<string>('tt_focus_task_name', '深度工作')
const minutes = useLocalStorage<number>('tt_focus_minutes', 25)
const targetApps = useLocalStorage<string[]>('tt_focus_target_apps', ['Code.exe', 'chrome.exe'])

//暂存下拉可选项
const appOptions = ref<{ label: string, value: string }[]>([])

async function fetchAppOptions() {
  try{
    const res = await fetch(`${baseUrl.value}/api/appdata/all`).then(r=>r.json())
    appOptions.value=res.map((app:any)=>{
      const label = app.display_name ? `${app.display_name} (${app.app_name})`:app.app_name
      return{
        label:label,
        value:app.app_name
      }
    })

  }
  catch(e){
    console.error('获取软件列表选项失败', e)
  }
}
onMounted(()=>{
  fetchAppOptions()
})
// 通用状态
const loading = ref(false)
const error = ref<string | null>(null)

// 当前专注 session 信息
const sessionId = ref<number | null>(null)
const startedAt = ref<number | null>(null)
const plannedSeconds = computed(() => Math.max(1, Math.floor((minutes.value || 0) * 60)))
// 剩余秒数，主要用于 UI 展示
const remainingSeconds = ref<number>(0)
// 计时器 id
const tick = ref<number | null>(null)

// 结束后的后端返回结果
const result = ref<FocusEndResponse | null>(null)

// 是否处于专注进行中
const running = computed(() => sessionId.value !== null && startedAt.value !== null)

// 已用时间 = 当前时间 - 开始时间
const elapsedSeconds = ref<number>(0)

// 进度条百分比（0~100）
const progress = computed(() => {
  const total = plannedSeconds.value
  if (!running.value) return 0
  return Math.floor(Math.min(100, Math.max(0, (elapsedSeconds.value / total) * 100)))
})

// 清除定时器
function clearTimer() {
  if (tick.value) window.clearInterval(tick.value)
  tick.value = null
}

// 启动本地倒计时（到 0 后自动调用 stop(true)）
function startTimer() {
  clearTimer()
  remainingSeconds.value = plannedSeconds.value
  elapsedSeconds.value=0
  tick.value = window.setInterval(async () => {
    if (!running.value || !startedAt.value) return

    elapsedSeconds.value = Math.floor((Date.now() - startedAt.value) / 1000)

    remainingSeconds.value = Math.max(0, plannedSeconds.value - elapsedSeconds.value)
    if (remainingSeconds.value <= 0) {
      await stop(true)
    }
  }, 500)
}

// 点击「开始专注」
async function start() {
  loading.value = true
  error.value = null
  result.value = null
  try {
    const res = await startFocus(
      {
        task_name: taskName.value.trim() || '专注任务',
        planned_duration: plannedSeconds.value,
        target_apps: (targetApps.value || []).filter(Boolean)
      },
      baseUrl.value
    )
    sessionId.value = res.session_id
    startedAt.value = Date.now()
    startTimer()
  } catch (e: any) {
    error.value = e?.message || '开始失败'
  } finally {
    loading.value = false
  }
}

// 点击「放弃」或「提前完成」，isCompleted = true 表示成功完成
async function stop(isCompleted: boolean) {
  if (!sessionId.value) return
  loading.value = true
  error.value = null
  try {
    const res = await endFocus(
      {
        session_id: sessionId.value,
        is_completed: isCompleted
      },
      baseUrl.value
    )
    result.value = res
  } catch (e: any) {
    error.value = e?.message || '结束失败'
  } finally {
    loading.value = false
    sessionId.value = null
    startedAt.value = null
    remainingSeconds.value = 0
    elapsedSeconds.value=0
    clearTimer()
  }
}

// 页面销毁时记得清理定时器
onBeforeUnmount(clearTimer)
</script>

<template>
  <div class="wrap">
    <n-grid :x-gap="12" :y-gap="12" :cols="12">
      <n-gi :span="7">
        <n-card title="专注模式" size="large">
          <n-alert v-if="error" type="error" :bordered="false" style="margin-bottom: 12px">
            {{ error }}。请确认后端已启动，并在“设置”里检查 BaseURL。
          </n-alert>

          <n-form label-placement="left" label-width="110">
            <n-form-item label="任务名称">
              <n-input v-model:value="taskName" :disabled="running || loading" placeholder="例如：写论文 / 代码重构" />
            </n-form-item>
            <n-form-item label="时长（分钟）">
              <n-input-number v-model:value="minutes" :disabled="running || loading" :min="1" :max="180" />
            </n-form-item>
            <n-form-item label="允许应用白名单">
              <n-select
              v-model:value="targetApps"
              multiple
              filterable
              tag
              placeholder="请输入"
              :options="appOptions"
              :disabled="running || loading"
              ></n-select>
            </n-form-item>
            <n-form-item>
              <n-space>
                <n-button v-if="!running" type="primary" :loading="loading" @click="start">开始专注</n-button>
                <n-button v-else type="warning" :loading="loading" @click="stop(false)">放弃</n-button>
                <n-button v-if="running" type="success" :loading="loading" @click="stop(true)">提前完成</n-button>
              </n-space>
            </n-form-item>
          </n-form>
        </n-card>
      </n-gi>

      <n-gi :span="5">
        <n-card title="计时与进度" size="large">
          <n-space vertical size="large">
            <div>
              <div class="kpi-title">剩余时间</div>
              <div class="kpi-value">{{ running ? formatDuration(remainingSeconds) : '—' }}</div>
            </div>
            <n-progress type="circle" :percentage="progress" :stroke-width="10" />
            <n-space justify="space-between">
              <n-statistic label="已用" :value="running ? formatDuration(elapsedSeconds) : '—'" />
              <n-statistic label="计划" :value="formatDuration(plannedSeconds)" />
            </n-space>
          </n-space>
        </n-card>
      </n-gi>

      <n-gi :span="12">
        <n-card title="结果" size="large">
          <n-alert v-if="!result" type="info" :bordered="false">
            结束后会在这里显示专注纯度（统计专注时间内焦点在白名单应用中的时间占比）。
          </n-alert>
          <div v-else class="result">
            <n-grid :cols="12" :x-gap="12" :y-gap="12">
              <n-gi :span="3">
                <n-statistic label="纯度" :value="formatPercent(result.focus_percentage)" />
              </n-gi>
              <n-gi :span="3">
                <n-statistic label="实际时长" :value="formatDuration(result.actual_duration_seconds)" />
              </n-gi>
              <n-gi :span="3">
                <n-statistic label="有效专注" :value="formatDuration(result.focused_time_seconds)" />
              </n-gi>
              <n-gi :span="3">
                <n-statistic label="Session ID" :value="String(result.session_id)" />
              </n-gi>
            </n-grid>
            <div style="margin-top: 10px; opacity: 0.85">{{ result.message }}</div>
          </div>
        </n-card>
      </n-gi>
    </n-grid>
  </div>
</template>

<style scoped>
.wrap {
  width: 100%;
}
.kpi-title {
  opacity: 0.7;
  font-size: 12px;
}
.kpi-value {
  font-size: 34px;
  font-weight: 800;
  letter-spacing: 0.3px;
  margin-top: 2px;
}
.result {
  min-height: 90px;
}
</style>



