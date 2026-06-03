import http from './http'
import type { AnalysisResponse } from './types'

/**
 * 获取分析数据
 * @param refresh 是否强制刷新（跳过缓存）
 */
export function fetchAnalysis(refresh = false): Promise<AnalysisResponse> {
  return http.get('/analysis', { params: { refresh: refresh || undefined } })
}

/**
 * 获取原始数据（导出用）
 */
export function fetchRaw(): Promise<any> {
  return http.get('/analysis/raw')
}

/**
 * 导入分析数据
 */
export function importAnalyze(payload: any): Promise<AnalysisResponse> {
  return http.post('/analysis/import', payload)
}
