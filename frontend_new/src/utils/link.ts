export interface CleanResult {
  success: boolean
  cleanedUrl?: string
  error?: string
}

/**
 * 通过后端 API 解析淘宝短链接为闲鱼商品链接
 */
async function resolveShortLink(url: string): Promise<CleanResult> {
  try {
    const resp = await fetch(
      `/api/utils/resolve-link?url=${encodeURIComponent(url)}`,
      { signal: AbortSignal.timeout(15000) }
    )
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: `HTTP ${resp.status}` }))
      return { success: false, error: err.detail || `解析失败: HTTP ${resp.status}` }
    }
    const data = await resp.json()
    if (data.success && data.resolvedUrl) {
      return { success: true, cleanedUrl: data.resolvedUrl }
    }
    return { success: false, error: data.detail || '解析失败' }
  } catch (e: any) {
    if (e.name === 'TimeoutError' || e.name === 'AbortError') {
      return { success: false, error: '解析超时，请检查网络或稍后重试' }
    }
    return { success: false, error: `请求失败: ${e.message}` }
  }
}

/**
 * 清洗单个闲鱼链接
 * 支持格式：
 *   - https://www.goofish.com/item?id=xxx
 *   - https://h5.m.goofish.com/item?itemId=xxx
 *   - https://m.tb.cn/xxx  淘宝短链接（通过后端API解析）
 */
export async function cleanGoofishLink(url: string): Promise<CleanResult> {
  if (!url || !url.trim()) {
    return { success: false, error: '链接不能为空' }
  }

  let cleaned = url.trim()

  // 确保是 http(s) 开头
  if (!/^https?:\/\//i.test(cleaned)) {
    cleaned = `https://${cleaned}`
  }

  try {
    const u = new URL(cleaned)

    // 淘宝短链接 → 通过后端 API 解析
    if (/m\.tb\.cn$/i.test(u.hostname)) {
      return await resolveShortLink(cleaned)
    }

    // goofish 域名 → 标准化
    if (/goofish\.com$/i.test(u.hostname) || /gofish\.com$/i.test(u.hostname)) {
      // 提取 itemId
      let itemId = u.searchParams.get('id') || u.searchParams.get('itemId')
      if (itemId) {
        return { success: true, cleanedUrl: `https://www.goofish.com/item?id=${itemId}` }
      }
      return { success: true, cleanedUrl: u.href }
    }

    return { success: false, error: `非闲鱼域名: ${u.hostname}` }
  } catch {
    return { success: false, error: '链接格式不正确' }
  }
}

/**
 * 批量清洗链接
 */
export async function batchCleanGoofishLinks(urls: string[]): Promise<CleanResult[]> {
  // 先筛选出需要 API 解析的短链接
  const results: CleanResult[] = []
  for (const url of urls) {
    results.push(await cleanGoofishLink(url))
  }
  return results
}
