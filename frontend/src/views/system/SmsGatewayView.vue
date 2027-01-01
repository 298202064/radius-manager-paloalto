<template>
  <div>
    <h2>短信网关</h2>
    <div class="hint">
      配置云短信服务（阿里云云市场 · AppCode 认证），用于短信方式的 MFA。
      需先在阿里云完成<strong>企业备案/认证</strong>后购买并获取 AppCode。
    </div>

    <el-card shadow="never" style="max-width: 720px">
      <el-form label-position="top" :disabled="loading">
        <el-form-item label="启用短信网关">
          <el-switch v-model="form.enabled" />
        </el-form-item>

        <el-form-item label="API 地址">
          <el-input v-model="form.endpoint" placeholder="https://zwp.market.alicloudapi.com/sms/sendv2" />
        </el-form-item>

        <el-form-item label="AppCode">
          <el-input
            v-model="form.appcode"
            type="password"
            show-password
            :placeholder="info.has_appcode ? '已配置（留空则不修改）' : '请输入 AppCode'"
          />
        </el-form-item>

        <el-form-item label="短信内容模板">
          <el-input
            v-model="form.content_template"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
            placeholder="必须包含 {code} 占位符，例如：【签名】您的验证码是{code}。如非本人操作，请忽略本短信"
          />
          <div class="sub-hint">
            <code>{code}</code> 会被替换为随机验证码。签名（如 <code>【智能云】</code>）需写在模板内并与服务商报备一致。
          </div>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="验证码位数">
              <el-input-number v-model="form.code_length" :min="4" :max="8" style="width: 100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="验证码有效期（秒）">
              <el-input-number v-model="form.code_ttl_seconds" :min="60" :max="1800" :step="30" style="width: 100%" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-button type="primary" :loading="saving" @click="save">保存配置</el-button>
      </el-form>
    </el-card>

    <el-card shadow="never" style="max-width: 720px; margin-top: 16px">
      <template #header><span>测试发送</span></template>
      <div class="sub-hint" style="margin-bottom: 12px">
        向指定手机号发送一条随机验证码短信，并显示服务商的原始返回，用于验证配置是否可用。
      </div>
      <el-form label-position="top" :inline="true">
        <el-form-item label="手机号">
          <el-input v-model="testMobile" placeholder="接收验证码的手机号" style="width: 240px" />
        </el-form-item>
        <el-form-item label="&nbsp;">
          <el-button type="success" :loading="testing" @click="doTest">测试发送</el-button>
        </el-form-item>
      </el-form>

      <div v-if="testResult" class="test-result">
        <el-tag :type="testResult.ok ? 'success' : 'danger'" effect="dark">
          HTTP {{ testResult.status }} · {{ testResult.ok ? '已发送（看返回确认）' : '失败' }}
        </el-tag>
        <span v-if="testResult.error" class="test-error">{{ testResult.error }}</span>
        <pre class="raw-response">{{ testResult.response || '(无响应体)' }}</pre>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getSmsConfig,
  updateSmsConfig,
  testSms,
  type SmsConfig,
  type SmsTestResult,
} from '@/api/system'

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)

const info = reactive<SmsConfig>({
  enabled: false,
  endpoint: '',
  has_appcode: false,
  content_template: '',
  code_length: 6,
  code_ttl_seconds: 300,
})

const form = reactive({
  enabled: false,
  endpoint: '',
  appcode: '',
  content_template: '',
  code_length: 6,
  code_ttl_seconds: 300,
})

const testMobile = ref('')
const testResult = ref<SmsTestResult | null>(null)

function applyInfo(d: SmsConfig) {
  info.enabled = d.enabled
  info.endpoint = d.endpoint
  info.has_appcode = d.has_appcode
  info.content_template = d.content_template
  info.code_length = d.code_length
  info.code_ttl_seconds = d.code_ttl_seconds
  form.enabled = d.enabled
  form.endpoint = d.endpoint
  form.appcode = ''
  form.content_template = d.content_template
  form.code_length = d.code_length
  form.code_ttl_seconds = d.code_ttl_seconds
}

async function load() {
  loading.value = true
  try {
    const res = await getSmsConfig()
    applyInfo(res.data)
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!form.content_template.includes('{code}')) {
    ElMessage.error('内容模板必须包含 {code} 占位符')
    return
  }
  saving.value = true
  try {
    const res = await updateSmsConfig({
      enabled: form.enabled,
      endpoint: form.endpoint,
      appcode: form.appcode || undefined,
      content_template: form.content_template,
      code_length: form.code_length,
      code_ttl_seconds: form.code_ttl_seconds,
    })
    applyInfo(res.data)
    ElMessage.success('配置已保存')
  } finally {
    saving.value = false
  }
}

async function doTest() {
  if (!testMobile.value.trim()) {
    ElMessage.error('请输入手机号')
    return
  }
  testing.value = true
  testResult.value = null
  try {
    const res = await testSms(testMobile.value.trim())
    testResult.value = res.data
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.hint {
  color: #909399;
  font-size: 13px;
  margin-bottom: 16px;
  line-height: 1.6;
}
.sub-hint {
  color: #909399;
  font-size: 12px;
  line-height: 1.6;
  margin-top: 4px;
}
.test-result {
  margin-top: 12px;
}
.test-error {
  color: #f56c6c;
  margin-left: 10px;
  font-size: 13px;
}
.raw-response {
  margin-top: 10px;
  padding: 12px;
  background: #f5f7fa;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 260px;
  overflow: auto;
}
</style>
