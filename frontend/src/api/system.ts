import axios from 'axios'
import apiClient from './index'

export interface BrandingInfo {
  welcome_text: string
  has_logo: boolean
  logo_version: number
}

export type LogExportRange = '24h' | '7d' | '30d'

/** Admin: read current branding settings. */
export function getBranding() {
  return apiClient.get<BrandingInfo>('/system/branding')
}

/** Admin: update the login-page welcome text. */
export function updateWelcome(welcome_text: string) {
  return apiClient.put<BrandingInfo>('/system/branding/welcome', { welcome_text })
}

/** Admin: upload a new logo image. */
export function uploadLogo(file: File) {
  const fd = new FormData()
  fd.append('file', file)
  // Override the instance default JSON content-type; axios then keeps the
  // FormData intact and the browser fills in the multipart boundary.
  return apiClient.post<BrandingInfo>('/system/branding/logo', fd, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

/** Admin: remove the logo (revert to default). */
export function deleteLogo() {
  return apiClient.delete<BrandingInfo>('/system/branding/logo')
}

/** Admin: export auth logs as a CSV blob for the given window. */
export function exportAuthLogs(range: LogExportRange) {
  return apiClient.get('/logs/auth/export', { params: { range }, responseType: 'blob' })
}

/**
 * Public (no-auth) branding info used by the login page. Served from /branding,
 * outside the /api/v1 base, so it uses a bare axios call.
 */
export function getPublicBranding() {
  return axios.get<BrandingInfo>('/branding/settings')
}

/* ── SMS gateway ── */

export interface SmsConfig {
  enabled: boolean
  endpoint: string
  has_appcode: boolean
  content_template: string
  code_length: number
  code_ttl_seconds: number
}

export interface SmsConfigUpdate {
  enabled?: boolean
  endpoint?: string
  appcode?: string
  content_template?: string
  code_length?: number
  code_ttl_seconds?: number
}

export interface SmsTestResult {
  ok: boolean
  status: number
  response: string
  error: string
}

export function getSmsConfig() {
  return apiClient.get<SmsConfig>('/system/sms/config')
}

export function updateSmsConfig(data: SmsConfigUpdate) {
  return apiClient.put<SmsConfig>('/system/sms/config', data)
}

export function testSms(mobile: string) {
  return apiClient.post<SmsTestResult>('/system/sms/test', { mobile })
}
