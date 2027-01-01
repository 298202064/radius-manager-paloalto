<template>
  <div>
    <h2>登录页面设置</h2>
    <div class="hint">设置登录页显示的欢迎词，会展示在登录框上方。留空则不显示。</div>

    <el-card shadow="never" style="max-width: 640px">
      <el-form label-position="top">
        <el-form-item label="欢迎词">
          <el-input
            v-model="welcome"
            type="textarea"
            :rows="4"
            maxlength="500"
            show-word-limit
            placeholder="例如：欢迎使用 XX 公司认证系统"
          />
        </el-form-item>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getBranding, updateWelcome } from '@/api/system'

const welcome = ref('')
const saving = ref(false)

async function load() {
  try {
    const res = await getBranding()
    welcome.value = res.data.welcome_text
  } catch {
    // handled by interceptor
  }
}

async function save() {
  saving.value = true
  try {
    await updateWelcome(welcome.value)
    ElMessage.success('欢迎词已保存')
  } finally {
    saving.value = false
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
</style>
