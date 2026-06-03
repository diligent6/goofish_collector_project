// API contract types — keep in sync with backend (camelCase, FastAPI Pydantic)

// ---------- Real backend (analysis) ----------

export interface ItemView {
  itemId: string
  itemKey: string | null
  itemUrl: string | null
  title: string
  wantCount: number
  viewCount: number
  isInLatestSnapshot: boolean
}

export interface SnapshotView {
  snapshotId: string
  capturedAt: string
  scanStatus: string
  statusMessage: string | null
  scanLimit: string | null
  detailInterval: number
  itemCount: number
  totalWant: number
  totalView: number
}

export interface ItemHistoryRecord {
  capturedAt: string
  capturedAtDisplay: string
  wantCount: number
  viewCount: number
  wantDelta: number
  viewDelta: number
  inquiryRate: number | null
  inquiryRateDisplay: string
  inquiryRateDelta: number | null
}

export interface ItemHistory {
  itemId: string
  title: string
  itemUrl: string
  latestWant: number
  latestView: number
  records: ItemHistoryRecord[]
}

export interface ShopStats {
  totalWant: number
  totalView: number
  wantDelta: number
  viewDelta: number
  inquiryRate: number
  inquiryRateDelta: number
  onSaleDelta: number
}

export interface ShopView {
  shopKey: string
  shopIdentity: string | null
  shopUrl: string | null
  shopName: string
  shopNameCustomized: boolean
  createdAt: string | null
  createdAtDisplay: string
  updatedAt: string | null
  lastScanAt: string | null
  lastScanDisplay: string
  lastScanStatus: string
  snapshotCount: number
  itemCount: number
  onSaleCount: number
  scanLimit: number | null
  groupId: string | null
  groupName: string
  isCurrentBatch?: boolean
  snapshots: SnapshotView[]
  latestSnapshot: SnapshotView | null
  items: ItemView[]
  itemHistories: Record<string, ItemHistory>
  stats: ShopStats
}

export interface GroupConfig {
  groups: { id: string; name: string }[]
  assignments: Record<string, string>
}

export interface ConfigResponse {
  defaultScanLimit: number
}

export interface AnalysisResponse {
  schemaVersion: number
  exportedAt: string
  exportedAtDisplay: string
  shopCount: number
  totalSnapshots: number
  shops: ShopView[]
  shopGroups: GroupConfig
}

// ---------- Mocked backend (collect / item analytics) ----------

export type CollectStatus = 'idle' | 'queued' | 'running' | 'success' | 'failed'

export interface ShopLink {
  id: string
  url: string
  note?: string
  shopKey?: string
  lastRunAt?: string | null
  lastStatus: CollectStatus
  createdAt: string
}

export interface ItemLink {
  id: string
  url: string
  note?: string
  itemId?: string
  lastRunAt?: string | null
  lastStatus: CollectStatus
  createdAt: string
}

export interface CollectTask {
  taskId: string
  status: CollectStatus
  progress: number
  message?: string
}

export interface ItemAnalyticsRow {
  itemId: string
  title: string
  itemUrl: string
  shopKey: string
  shopName: string
  wantCount: number
  viewCount: number
  wantDelta: number
  viewDelta: number
  inquiryRate: number | null
  inquiryRateDelta: number | null
  lastUpdated: string
  monitorDays?: number
  note?: string
  firstCollectedAt?: string
  isCurrentBatch?: boolean
  isPending?: boolean
  groupId?: number | null
  groupName?: string
}
