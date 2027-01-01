<template>
  <div>
    <h2>日志导出</h2>
    <div class="hint">将认证日志导出为 CSV 文件（UTF-8，Excel 可直接打开）。</div>

    <el-card shadow="never" style="max-width: 640px">
      <el-form label-position="top">
        <el-form-item label="时间范围">
          <el-radio-group v-model="range">
            <el-radio-button value="24h">过去 24 小时</el-radio-button>
            <el-radio-button value="7d">过去 7 天</el-radio-button>
            <el-radio-button value="30d">过去 30 天</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-button type="primary" :loading="exporting" @click="doExport">
          <el-icon style="margin-right: 4px"><Download /></el-icon>
          导出 CSV
        </el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import { exportAuthLogs, type LogExportRange } from '@/api/system'

const range = ref<LogExportRange>('7d')
const exporting = ref(false)

async function doExport() {
  exporting.value = true
  try {
    const res = await exportAuthLogs(range.value)
    const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `auth-logs-${range.value}-${new Date().toISOString().slice(0, 10)}.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch {
    // handled by interceptor
  } finally {
    exporting.value = false
  }
}
</script>

<style scoped>
.hint {
  color: #909399;
  font-size: 13px;
  margin-bottom: 16px;
}
</style>
