<script setup lang="ts">
// 仪表盘：展示 today / week / month 的使用统计
import { computed, h, onMounted, ref } from 'vue'
import { NCard, NDataTable, NGrid, NGi, NSelect, NSpin, NAlert, NSpace, NButton, NTag, NModal, NForm, NFormItem, NInput } from 'naive-ui'
import type { DataTableColumns } from 'naive-ui'
import type { StatsRow } from '../api/types'
import { getStats, type StatsRange } from '../api/stats'
import { useApiBaseUrl } from '../api/client'
import { formatDuration } from '../utils/format'

import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, PieChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'

use([CanvasRenderer, BarChart, PieChart, GridComponent, LegendComponent, TooltipComponent])

const baseUrl = useApiBaseUrl()

// 当前统计范围：today / week / month
const range = ref<StatsRange>('today')

// 加载状态和错误消息
const loading = ref(false)
const error = ref<string | null>(null)

// 表格原始数据
const rows = ref<StatsRow[]>([])

const rangeOptions = [
  { label: '今天', value: 'today' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' }
]

// 表格列定义
const customNameMap=ref<Record<string ,string>>({})//名称自定义部分逻辑
const showEditModal = ref(false)
const saving = ref(false)
const editForm = ref({
  app_name:'',
  display_name:"",
  category:""
})

// 点击表格“自定义”按钮时触发
const openEditModal = (row: StatsRow) => {
  editForm.value.app_name = row.app_name
  // 别名优先级：用户自定义 > 代码自动美化
  editForm.value.display_name = customNameMap.value[row.app_name] || formatAppName(row.app_name)
  editForm.value.category = row.category || '未分类'
  showEditModal.value = true
}

// 提交保存到后端
const saveAppData = async () => {
  saving.value = true
  try {
    await fetch(`${baseUrl.value}/api/appdata/update`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(editForm.value)
    })
    showEditModal.value = false
    await refresh() // 保存成功后重新拉取全部数据，图表会瞬间更新！
  } catch (e) {
    console.error('保存失败', e)
  } finally {
    saving.value = false
  }
}

const columns: DataTableColumns<StatsRow> = [
  { 
    title: '原始进程',
   key: 'app_name',
    width: 260,
     ellipsis: { tooltip: true } 
  },
  {
    title: '自定义名称 ',
    key:'display_name',
    width:180,
    render: (row) => {
      // 直接调用我们之前写好的名称美化函数，它会自动提取用户自定义的别名
      const prettyName = formatAppName(row.app_name)
      // 如果别名和原始进程名一样，为了美观，我们把它变淡一点
      if (prettyName === row.app_name.replace(/\.exe$/i, '')) {
        return h('span', { style: 'color: #999' }, prettyName)
      }
      return h('span', { style: 'font-weight: bold; color: #18a058' }, prettyName)
    }
  },
  {
    title: '分类',
    key: 'category',
    width: 140,
    render: (row) =>
      row.category
        ? h(NTag, { size: 'small', type: 'info' }, { default: () => row.category })
        : h('span', null, '-')
  },
  {
    title: '使用时长',
    key: 'total_seconds',
    sorter: 'default',
    render: (row) => formatDuration(row.total_seconds)
  },
  {
    title: '操作',
    key: 'actions',
    width: 90,
    render: (row) => {
      return h(
        NButton,
        {
          size: 'small',
          secondary: true,
          type: 'primary',
          onClick: () => openEditModal(row) // 唤出弹窗
        },
        { default: () => '自定义' }
      )
    }
  }
]

const formatAppName = (rawName: string) => {
  if (!rawName) return '未知'
  if (rawName === '其他') return rawName

  if(customNameMap.value[rawName]){
    return customNameMap.value[rawName]
  }

  let cleanName = rawName.replace(/\.exe$/i, '')

  if(cleanName.length>=15){
    return cleanName.slice(0,10)+"..."
  }

  return cleanName
}

//刷新统计数据
async function refresh() {
  loading.value = true
  error.value = null
  try {
    const [statsRes, distRes,appDataRes] = await Promise.all([
      getStats(range.value, baseUrl.value),
      fetch(`${baseUrl.value}/api/stats/hourly_distribution`).then(res => res.json()),
      fetch(`${baseUrl.value}/api/appdata/all`).then(res=>res.json())
    ])

    rows.value = statsRes
    
    const nameMap:Record<string,string>={}
    appDataRes.forEach((item:any)=>{
      if(item.display_name){
        nameMap[item.app_name]=item.display_name
      }
    })
    customNameMap.value=nameMap

    if (range.value === 'today') {
      hourlyDistData.value = distRes
      // 从数据中提取出所有出现过的软件名 (去重)
      const apps = new Set<string>()
      distRes.forEach((hourData: any) => {
        Object.keys(hourData).forEach(key => {
          if (key !== 'hour') apps.add(key)
        })
      })
      activeApps.value = Array.from(apps)
    } else {
      hourlyDistData.value = []
      activeApps.value = []
    }
  } catch (e: any) {
    error.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

// 组件挂载时自动加载一次
onMounted(refresh)

// 取前 8 个应用，做柱状图
const topApps = computed(() => rows.value.slice(0, 8))

const barOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  grid: { left: 50, right: 20, top: 20, bottom: 40 },
  xAxis: {
    type: 'category',
    data: topApps.value.map((r) => formatAppName(r.app_name)),
    axisLabel: { rotate: 22 }
  },
  yAxis: { type: 'value' },
  series: [
    {
      type: 'bar',
      data: topApps.value.map((r) => Math.round(r.total_seconds / 60)),
      itemStyle: { borderRadius: [8, 8, 0, 0] }
    }
  ]
}))

const categoryAgg = computed(() => {
  const map = new Map<string, number>()
  for (const r of rows.value) {
    map.set(r.category || '未分类', (map.get(r.category || '未分类') || 0) + (r.total_seconds || 0))
  }
  const arr = Array.from(map.entries()).map(([name, seconds]) => ({ name, value: seconds }))
  arr.sort((a, b) => b.value - a.value)
  return arr.slice(0, 10)
})

const pieOption = computed(() => ({
  tooltip: {
    trigger: 'item',
    formatter: (p: any) => `${p.name}<br/>${formatDuration(p.value)}`
  },
  legend: { top: 'bottom' },
  series: [
    {
      type: 'pie',
      radius: ['45%', '72%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 8, borderColor: 'rgba(0,0,0,0)', borderWidth: 2 },
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold' } },
      data: categoryAgg.value
    }
  ]
}))
//今日小时可视化统计
// 存放 24 小时分布数据
const hourlyDistData = ref<any[]>([])
// 提取出今天用过的所有软件名字（用于图表生成）
const activeApps = ref<string[]>([])
// 24小时堆叠柱状图配置
const stackedBarOption = computed(() => {
  if (!hourlyDistData.value || hourlyDistData.value.length === 0) return {}

  const processedData: any[] = []
  const appSet = new Set<string>()

  hourlyDistData.value.forEach(hourItem => {
    const newHourItem: any = { hour: hourItem.hour }
    
    // 🌟 1. 提取并清洗名字：合并可能因为大小写或不同后缀导致的同名软件
    const cleanAppsMap = new Map<string, number>()
    Object.keys(hourItem).forEach(key => {
      if (key !== 'hour') {
        const prettyName = formatAppName(key)
        cleanAppsMap.set(prettyName, (cleanAppsMap.get(prettyName) || 0) + (hourItem[key] as number))
      }
    })
    
    const apps = Array.from(cleanAppsMap.entries()).map(([name, value]) => ({ name, value }))
    apps.sort((a, b) => b.value - a.value)
    
    const top3 = apps.slice(0, 3)
    const others = apps.slice(3)
    
    top3.forEach(app => {
      newHourItem[app.name] = app.value
      appSet.add(app.name)
    })
    
    const othersSum = others.reduce((sum, app) => sum + app.value, 0)
    if (othersSum > 0) {
      newHourItem['其他'] = Number(othersSum.toFixed(2))
      appSet.add('其他')
    }
    processedData.push(newHourItem)
  })

  const appsArray = Array.from(appSet).filter(app => app !== '其他')
  if (appSet.has('其他')) appsArray.push('其他')

  const series = appsArray.map(app => ({
    name: app,
    type: 'bar',
    stack: 'total',
    emphasis: { focus: 'series' },
    itemStyle: app === '其他' ? { color: '#e5e7eb' } : undefined, // 给其他分配更淡的灰色
    data: processedData.map(item => item[app] || 0)
  }))

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: any[]) => {
        let tip = `<div style="font-weight:bold;margin-bottom:6px;padding-bottom:4px;border-bottom:1px solid rgba(255,255,255,0.2)">${params[0].axisValue}</div>`
        const validParams = params.filter(p => p.value > 0).sort((a, b) => b.value - a.value)
        if (validParams.length === 0) return tip + '<span style="color:#999">无活动记录</span>'
        
        validParams.forEach(p => {
          tip += `<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:4px;">
                    <div>${p.marker} ${p.seriesName}</div>
                    <div style="font-weight:bold">${p.value} <span style="font-size:12px;font-weight:normal">分钟</span></div>
                  </div>`
        })
        return tip
      }
    },
    // 🌟 2. 图例 UI 终极优化
    legend: { 
      show: true, 
      type: 'scroll',       // 如果图例太多，开启左右滚动
      top: 0,
      width: '85%',         // 限制最大宽度，防止挤占两边
      icon: 'circle',
      itemWidth: 10,        // 图标改小一点更精致
      itemHeight: 10,
      textStyle: { 
        fontSize: 12,
        color: '#666'
      },
      // 核心：强制格式化超长文本，超过 10 个字符就变 ...
      formatter: (name: string) => {
        return name.length > 10 ? name.slice(0, 10) + '...' : name;
      }
    },
    grid: { left: 45, right: 20, top: 40, bottom: 20 },
    xAxis: {
      type: 'category',
      data: processedData.map(item => item.hour),
      axisLabel: { color: '#888' },
      axisLine: { lineStyle: { color: '#eee' } }
    },
    yAxis: {
      type: 'value',
      name: '分钟',
      nameTextStyle: { color: '#888', padding: [0, 25, 0, 0] }, // 微调 Y 轴名字的位置
      max: 60,
      interval: 15,
      splitLine: { lineStyle: { type: 'dashed', color: '#f0f0f0' } }, // 把背景网格变成虚线，更现代
      axisLabel: { color: '#888' }
    },
    series: series
  }
})
</script>

<template>
  <div class="wrap">
    <n-space justify="space-between" align="center" style="margin-bottom: 12px">
      <n-space align="center">
        <n-select v-model:value="range"  :options="rangeOptions"  style="width: 160px"  @update:value="refresh" />
        <n-button @click="refresh">刷新</n-button>
      </n-space>
    </n-space>

    <n-alert v-if="error" type="error" :bordered="false" style="margin-bottom: 12px">
      {{ error }}。请确认后端已启动，并在“设置”中检查 BaseURL。
    </n-alert>

    <n-grid :x-gap="12" :y-gap="12" :cols="12">
      <n-gi :span="7">
        <n-card title="应用使用排行" size="large">
          <n-spin :show="loading">
            <v-chart class="chart" :option="barOption" autoresize />
          </n-spin>
        </n-card>
      </n-gi>

      <n-gi :span="5">
        <n-card title="分类占比（Top 10）" size="large">
          <n-spin :show="loading">
            <v-chart class="chart" :option="pieOption" autoresize />
          </n-spin>
        </n-card>
      </n-gi>

      <n-gi :span="12" v-show="range === 'today'">
        <n-card title="今日 24 小时软件使用分布" size="large">
          <n-spin :show="loading">
            <v-chart class="chart" :option="stackedBarOption" autoresize />
          </n-spin>
        </n-card>
      </n-gi>

      <n-gi :span="12">
        <n-card title="明细" size="large">
          <n-data-table :columns="columns" :data="rows" :loading="loading" :pagination="{ pageSize: 10 }" />
        </n-card>
      </n-gi>
    </n-grid>

    <n-modal v-model:show="showEditModal">
      <n-card
        style="width: 420px"
        title="自定义软件识别规则"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <n-form :model="editForm" label-placement="left" label-width="90">
          <n-form-item label="原始进程">
            <n-tag type="default" :bordered="false">{{ editForm.app_name }}</n-tag>
          </n-form-item>
          
          <n-form-item label="显示别名">
            <n-input v-model:value="editForm.display_name" placeholder="例如: 英雄联盟 / 哔哩哔哩" />
          </n-form-item>
          
          <n-form-item label="所属分类">
            <n-input v-model:value="editForm.category" placeholder="例如: 游戏 / 学习 / 娱乐" />
          </n-form-item>
        </n-form>
        
        <template #footer>
          <n-space justify="end">
            <n-button @click="showEditModal = false">取消</n-button>
            <n-button type="primary" :loading="saving" @click="saveAppData">保存规则</n-button>
          </n-space>
        </template>
      </n-card>
    </n-modal>
  </div>
</template>

<style scoped>
.wrap {
  width: 100%;
}
.chart {
  height: 320px;
}
.hint {
  opacity: 0.7;
  font-size: 12px;
}
</style>


