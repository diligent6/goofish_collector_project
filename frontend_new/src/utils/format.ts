/**
 * 数字格式化：1000 → "1,000"
 */
export function formatNumber(n: number | undefined | null): string {
  if (n == null) return '-'
  return n.toLocaleString('zh-CN')
}

/**
 * 日期时间格式化
 */
export function formatDateTime(dt: string | null | undefined): string {
  if (!dt) return '—'
  try {
    const d = new Date(dt)
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  } catch {
    return dt
  }
}

/**
 * 日期格式化（不含时间）
 */
export function formatDate(dt: string | null | undefined): string {
  if (!dt) return '—'
  try {
    const d = new Date(dt)
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  } catch {
    return dt
  }
}

/** 采集状态中文标签 */
export function statusLabel(status: string | null | undefined): string {
  if (!status) return '未知'
  const map: Record<string, string> = {
    completed: '已采集',
    success: '已完成',
    failed: '失败',
    queued: '排队中',
    running: '采集中',
    idle: '待采集',
    empty: '无数据',
    page_not_ready: '页面异常',
    account_banned: '账号受限',
    antiscrap_degraded: '反爬降级',
    collecting: '采集中',
  }
  return map[status] || status
}

/**
 * delta 的 CSS class：正数 → up, 负数 → down, 零 → flat
 */
export function deltaClass(delta: number | undefined | null): string {
  if (delta == null) return 'flat'
  if (delta > 0) return 'delta up'
  if (delta < 0) return 'delta down'
  return 'delta flat'
}

/**
 * 格式化增量：显示 + / - 前缀
 */
export function formatDelta(delta: number | undefined | null): string {
  if (delta == null) return '-'
  if (delta > 0) return `+${delta}`
  if (delta < 0) return `${delta}`
  return '0'
}

/**
 * 百分数（0.1234 → "12.34%"）
 */
export function formatPercent(rate: number | null | undefined): string {
  if (rate == null) return '-'
  return `${(rate * 100).toFixed(2)}%`
}
