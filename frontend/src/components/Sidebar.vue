<template>
  <div class="sidebar-wrapper">
    <div class="logo">
      <img v-if="branding.has_logo" :src="logoSrc" class="logo-img" alt="logo" />
      <template v-else>
        <span v-if="!isCollapsed" class="logo-text">RADIUS 管理</span>
        <span v-else class="logo-text-small">R</span>
      </template>
    </div>
    <el-menu
      :default-active="activeMenu"
      :collapse="isCollapsed"
      background-color="#304156"
      text-color="#bfcbd9"
      active-text-color="#409EFF"
      router
    >
      <el-menu-item index="/dashboard">
        <el-icon><DataAnalysis /></el-icon>
        <span>仪表盘</span>
      </el-menu-item>

      <el-menu-item index="/users" v-if="authStore.isAdmin">
        <el-icon><User /></el-icon>
        <span>用户管理</span>
      </el-menu-item>

      <el-menu-item index="/nas-clients" v-if="authStore.isAdmin">
        <el-icon><Monitor /></el-icon>
        <span>NAS客户端</span>
      </el-menu-item>

      <el-menu-item index="/gateways" v-if="authStore.isAdmin">
        <el-icon><Connection /></el-icon>
        <span>只读网关</span>
      </el-menu-item>

      <el-menu-item index="/ldap" v-if="authStore.isAdmin">
        <el-icon><Link /></el-icon>
        <span>只读LDAP</span>
      </el-menu-item>

      <el-menu-item index="/dynamic-lists" v-if="authStore.isAdmin">
        <el-icon><List /></el-icon>
        <span>动态列表</span>
      </el-menu-item>

      <el-menu-item index="/logs/auth" v-if="authStore.isAdmin">
        <el-icon><Document /></el-icon>
        <span>认证日志</span>
      </el-menu-item>

      <el-menu-item index="/logs/online" v-if="authStore.isAdmin">
        <el-icon><Connection /></el-icon>
        <span>在线用户</span>
      </el-menu-item>

      <el-sub-menu index="system" v-if="authStore.isAdmin">
        <template #title>
          <el-icon><Setting /></el-icon>
          <span>系统管理</span>
        </template>
        <el-menu-item index="/system/logo">
          <el-icon><Picture /></el-icon>
          <span>上传徽标</span>
        </el-menu-item>
        <el-menu-item index="/system/login-page">
          <el-icon><Monitor /></el-icon>
          <span>登录页面</span>
        </el-menu-item>
        <el-menu-item index="/system/log-export">
          <el-icon><Download /></el-icon>
          <span>日志导出</span>
        </el-menu-item>
        <el-menu-item index="/system/sms">
          <el-icon><Message /></el-icon>
          <span>短信网关</span>
        </el-menu-item>
      </el-sub-menu>

      <el-sub-menu index="self">
        <template #title>
          <el-icon><Tools /></el-icon>
          <span>自助服务</span>
        </template>
        <el-menu-item index="/self/password">
          <el-icon><Edit /></el-icon>
          <span>修改密码</span>
        </el-menu-item>
        <el-menu-item index="/self/otp">
          <el-icon><Key /></el-icon>
          <span>OTP管理</span>
        </el-menu-item>
      </el-sub-menu>
    </el-menu>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/store/auth'
import { getPublicBranding, type BrandingInfo } from '@/api/system'

defineProps<{ isCollapsed: boolean }>()

const route = useRoute()
const authStore = useAuthStore()

const activeMenu = computed(() => route.path)

const branding = reactive<BrandingInfo>({ welcome_text: '', has_logo: false, logo_version: 0 })
const logoSrc = computed(() => `/branding/logo?v=${branding.logo_version}`)

onMounted(async () => {
  try {
    const res = await getPublicBranding()
    branding.has_logo = res.data.has_logo
    branding.logo_version = res.data.logo_version
  } catch {
    // branding is optional; ignore failures
  }
})
</script>

<style scoped>
.sidebar-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
}
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: bold;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}
.logo-text-small {
  font-size: 22px;
}
.logo-img {
  max-height: 56px;
  max-width: 240px;
  object-fit: contain;
}
.el-menu {
  border-right: none;
}
</style>
