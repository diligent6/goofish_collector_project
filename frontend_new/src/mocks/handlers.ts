import { http, HttpResponse, delay } from 'msw'
import { genId, state } from './seed'
import type { CollectTask, ItemAnalyticsRow, ItemHistory } from '@/api/types'

function startTask(kind: 'shop' | 'item', targetId: string): CollectTask {
  const taskId = genId('task_')
  state.tasks.set(taskId, { status: 'queued', progress: 0, targetKind: kind, targetId })

  // simulate progression
  let progress = 0
  const tick = () => {
    const t = state.tasks.get(taskId)
    if (!t) return
    progress += 25
    if (progress >= 100) {
      t.status = 'success'
      t.progress = 100
      t.message = '采集完成'
      // mark target link as success
      const list = kind === 'shop' ? state.shopLinks : state.itemLinks
      const link = list.find((x) => x.id === targetId)
      if (link) {
        link.lastStatus = 'success'
        link.lastRunAt = new Date().toISOString()
      }
    } else {
      t.status = 'running'
      t.progress = progress
      t.message = `采集中 ${progress}%`
      setTimeout(tick, 600)
    }
  }
  setTimeout(tick, 400)

  // mark target link as running immediately
  const list = kind === 'shop' ? state.shopLinks : state.itemLinks
  const link = list.find((x) => x.id === targetId)
  if (link) {
    link.lastStatus = 'running'
  }

  return { taskId, status: 'queued', progress: 0 }
}

export const handlers = [
  // ---------- shop links ----------
  http.get('/api/collect/shops', async () => {
    await delay(120)
    return HttpResponse.json({ items: state.shopLinks })
  }),

  http.post('/api/collect/shops', async ({ request }) => {
    const body = (await request.json()) as { url: string; note?: string }
    const link = {
      id: genId('s_'),
      url: body.url,
      note: body.note,
      lastRunAt: null,
      lastStatus: 'idle' as const,
      createdAt: new Date().toISOString(),
    }
    state.shopLinks.unshift(link)
    return HttpResponse.json(link, { status: 201 })
  }),

  http.patch('/api/collect/shops/:id', async ({ params, request }) => {
    const { id } = params as { id: string }
    const body = (await request.json()) as { url?: string; note?: string }
    const link = state.shopLinks.find((x) => x.id === id)
    if (!link) return HttpResponse.json({ detail: '链接不存在' }, { status: 404 })
    if (body.url !== undefined) link.url = body.url
    if (body.note !== undefined) link.note = body.note
    return HttpResponse.json(link)
  }),

  http.delete('/api/collect/shops/:id', ({ params }) => {
    const { id } = params as { id: string }
    state.shopLinks = state.shopLinks.filter((x) => x.id !== id)
    return HttpResponse.json({ ok: true })
  }),

  http.post('/api/collect/shops/:id/run', ({ params }) => {
    const { id } = params as { id: string }
    const link = state.shopLinks.find((x) => x.id === id)
    if (!link) return HttpResponse.json({ detail: '链接不存在' }, { status: 404 })
    return HttpResponse.json(startTask('shop', id))
  }),

  // ---------- item links ----------
  http.get('/api/collect/items', async () => {
    await delay(120)
    return HttpResponse.json({ items: state.itemLinks })
  }),

  http.post('/api/collect/items', async ({ request }) => {
    const body = (await request.json()) as { url: string; note?: string }
    const link = {
      id: genId('i_'),
      url: body.url,
      note: body.note,
      lastRunAt: null,
      lastStatus: 'idle' as const,
      createdAt: new Date().toISOString(),
    }
    state.itemLinks.unshift(link)
    return HttpResponse.json(link, { status: 201 })
  }),

  http.patch('/api/collect/items/:id', async ({ params, request }) => {
    const { id } = params as { id: string }
    const body = (await request.json()) as { url?: string; note?: string }
    const link = state.itemLinks.find((x) => x.id === id)
    if (!link) return HttpResponse.json({ detail: '链接不存在' }, { status: 404 })
    if (body.url !== undefined) link.url = body.url
    if (body.note !== undefined) link.note = body.note
    return HttpResponse.json(link)
  }),

  http.delete('/api/collect/items/:id', ({ params }) => {
    const { id } = params as { id: string }
    state.itemLinks = state.itemLinks.filter((x) => x.id !== id)
    return HttpResponse.json({ ok: true })
  }),

  http.post('/api/collect/items/:id/run', ({ params }) => {
    const { id } = params as { id: string }
    const link = state.itemLinks.find((x) => x.id === id)
    if (!link) return HttpResponse.json({ detail: '链接不存在' }, { status: 404 })
    return HttpResponse.json(startTask('item', id))
  }),

  // ---------- task polling ----------
  http.get('/api/collect/tasks/:id', ({ params }) => {
    const { id } = params as { id: string }
    const t = state.tasks.get(id)
    if (!t) return HttpResponse.json({ detail: '任务不存在' }, { status: 404 })
    return HttpResponse.json({ taskId: id, status: t.status, progress: t.progress, message: t.message })
  }),

  // ---------- item analytics ----------
  http.get('/api/analytics/items', ({ request }) => {
    const url = new URL(request.url)
    const sort = url.searchParams.get('sort') || 'wantDelta'
    const keyword = url.searchParams.get('keyword') || ''
    const limit = Number(url.searchParams.get('limit') || 50)

    let rows: ItemAnalyticsRow[] = state.itemAnalytics
    if (keyword) {
      const kw = keyword.toLowerCase()
      rows = rows.filter(
        (r) => r.title.toLowerCase().includes(kw) || r.shopName.toLowerCase().includes(kw),
      )
    }
    rows = [...rows].sort((a, b) => {
      const key = sort as keyof ItemAnalyticsRow
      const va = Number(a[key]) || 0
      const vb = Number(b[key]) || 0
      return vb - va
    })
    return HttpResponse.json({ items: rows.slice(0, limit) })
  }),

  http.get('/api/analytics/items/:itemId/history', ({ params }) => {
    const { itemId } = params as { itemId: string }
    const row = state.itemAnalytics.find((r) => r.itemId === itemId)
    const records = Array.from({ length: 14 }).map((_, i) => {
      const d = new Date(Date.now() - (13 - i) * 86400_000)
      const want = (row?.wantCount || 50) - (13 - i) * 2 + Math.floor(Math.random() * 5)
      const view = (row?.viewCount || 500) - (13 - i) * 30 + Math.floor(Math.random() * 50)
      return {
        capturedAt: d.toISOString(),
        capturedAtDisplay: `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`,
        wantCount: Math.max(0, want),
        viewCount: Math.max(0, view),
        wantDelta: i === 0 ? 0 : Math.floor(Math.random() * 8) - 1,
        viewDelta: i === 0 ? 0 : Math.floor(Math.random() * 80) - 5,
        inquiryRate: view > 0 ? want / view : null,
        inquiryRateDisplay: view > 0 ? ((want / view) * 100).toFixed(2) + '%' : '-',
        inquiryRateDelta: i === 0 ? null : Math.round((Math.random() * 0.02 - 0.01) * 10000) / 10000,
      }
    })
    const history: ItemHistory = {
      itemId,
      title: row?.title || '未知商品',
      itemUrl: row?.itemUrl || '',
      latestWant: row?.wantCount || 0,
      latestView: row?.viewCount || 0,
      records,
    }
    return HttpResponse.json(history)
  }),
]
