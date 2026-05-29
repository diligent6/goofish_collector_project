const BASE = '/api'

export async function fetchAnalysis(refresh = false) {
  const response = await fetch(`${BASE}/analysis${refresh ? '?refresh=1' : ''}`)
  if (!response.ok) throw new Error('加载失败')
  return await response.json()
}

export async function fetchShopGroups() {
  const response = await fetch(`${BASE}/shop-groups`)
  if (!response.ok) throw new Error('加载失败')
  return await response.json()
}

export async function saveShopGroups(config) {
  const response = await fetch(`${BASE}/shop-groups`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config)
  })
  if (!response.ok) throw new Error('保存失败')
  return await response.json()
}

export async function renameShop(shopKey, shopName) {
  const response = await fetch(`${BASE}/shop-name`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ shopKey, shopName: shopName.trim() })
  })
  if (!response.ok) throw new Error('保存失败')
  return await response.json()
}

export async function exportData(filename = 'goofish_data.json') {
  const response = await fetch(`${BASE}/raw`)
  if (!response.ok) throw new Error('导出失败')
  const data = await response.json()
  return {
    blob: new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
    filename
  }
}

export async function importData(data) {
  if (!data) {
    throw new Error('导入数据不能为空')
  }
  
  let requestData
  if (typeof data === 'string') {
    requestData = data
  } else if (typeof data === 'object') {
    requestData = JSON.stringify(data)
  } else {
    throw new Error('不支持的数据格式')
  }
  
  const response = await fetch(`${BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: requestData
  })
  if (!response.ok) throw new Error('导入失败')
  return await response.json()
}
