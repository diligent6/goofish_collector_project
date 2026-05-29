export function formatNumber(num) {
  const n = Number(num)
  if (isNaN(n)) return '0'
  return n.toLocaleString()
}

export function formatDelta(value) {
  const v = Number(value) || 0
  return v > 0 ? `↑ +${v}` : v < 0 ? `↓ ${Math.abs(v)}` : '0'
}

export function formatDeltaCell(value) {
  const v = Number(value) || 0
  return v > 0 ? `+${v}` : String(v)
}

export function getDeltaClass(delta) {
  const d = Number(delta) || 0
  return d > 0 ? 'up' : d < 0 ? 'down' : 'flat'
}

export function formatInquiryRate(wantCount, viewCount) {
  const want = Number(wantCount) || 0
  const view = Number(viewCount) || 0
  return view <= 0 ? '-' : ((want / view) * 100).toFixed(2) + '%'
}

export function formatInquiryRateDelta(records) {
  if (!records || records.length < 2) return ''
  const latest = records[records.length - 1]
  const prev = records[records.length - 2]
  if (!prev || prev.viewCount <= 0 || latest.viewCount <= 0) return ''
  const diff = ((latest.wantCount / latest.viewCount) - (prev.wantCount / prev.viewCount)) * 100
  return diff > 0 ? `↑ +${diff.toFixed(2)}%` : `↓ ${diff.toFixed(2)}%`
}

export function getStatusTagClass(status) {
  const map = {
    completed: 'tag-success',
    empty: 'tag-warning',
    page_not_ready: 'tag-warning',
    account_banned: 'tag-danger',
    antiscrap_degraded: 'tag-danger'
  }
  return map[status] || 'tag-default'
}

export function getStatusLabel(status) {
  const map = {
    completed: '已完成',
    empty: '空店铺',
    page_not_ready: '未加载',
    account_banned: '已封禁',
    antiscrap_degraded: '反爬降级'
  }
  return map[status] || status
}
