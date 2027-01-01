<template>
  <div>
    <h2>上传徽标</h2>
    <div class="hint">
      徽标会显示在<strong>登录页</strong>和登录后<strong>左上角</strong>。支持 PNG / JPG / SVG / WEBP，不超过 2MB。
    </div>

    <el-card shadow="never" style="max-width: 640px">
      <div class="preview">
        <div class="preview-label">当前徽标</div>
        <img v-if="info.has_logo" :src="logoSrc" class="logo-img" alt="当前徽标" />
        <span v-else class="no-logo">未设置（使用系统默认）</span>
      </div>

      <el-upload
        :show-file-list="false"
        :before-upload="beforeUpload"
        accept="image/png,image/jpeg,image/svg+xml,image/webp"
      >
        <el-button type="primary" :loading="uploading">
          <el-icon style="margin-right: 4px"><Upload /></el-icon>
          选择并上传徽标
        </el-button>
      </el-upload>

      <el-button
        v-if="info.has_logo"
        style="margin-left: 12px"
        :loading="deleting"
        @click="remove"
      >
        恢复默认
      </el-button>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadRawFile } from 'element-plus'
import { Upload } from '@element-plus/icons-vue'
import { getBranding, uploadLogo, deleteLogo, type BrandingInfo } from '@/api/system'

const info = reactive<BrandingInfo>({ welcome_text: '', has_logo: false, logo_version: 0 })
const uploading = ref(false)
const deleting = ref(false)

const logoSrc = computed(() => `/branding/logo?v=${info.logo_version}`)

function apply(data: BrandingInfo) {
  info.welcome_text = data.welcome_text
  info.has_logo = data.has_logo
  info.logo_version = data.logo_version
}

async function load() {
  try {
    const res = await getBranding()
    apply(res.data)
  } catch {
    // handled by interceptor
  }
}

async function beforeUpload(file: UploadRawFile) {
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.error('徽标文件不能超过 2MB')
    return false
  }
  uploading.value = true
  try {
    const res = await uploadLogo(file)
    apply(res.data)
    ElMessage.success('徽标已更新')
  } finally {
    uploading.value = false
  }
  // Return false so el-upload does not perform its own request.
  return false
}

async function remove() {
  deleting.value = true
  try {
    const res = await deleteLogo()
    apply(res.data)
    ElMessage.success('已恢复默认徽标')
  } finally {
    deleting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.hint {
  color: #909399;
  font-size: 13px;
  margin-bottom: 16px;
}
.preview {
  margin-bottom: 16px;
}
.preview-label {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
}
.logo-img {
  max-height: 64px;
  max-width: 240px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 8px;
  background: #fff;
}
.no-logo {
  color: #909399;
}
</style>
