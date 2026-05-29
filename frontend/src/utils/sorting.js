export function getLastRecord(itemHistories, itemId) {
  return itemHistories?.[itemId]?.records?.slice(-1)[0] || null
}

export function sortItemsByField(items, field, itemHistories = {}, ascending = false) {
  return [...items].sort((a, b) => {
    let valA, valB

    switch (field) {
      case 'want_delta':
        valA = getLastRecord(itemHistories, a.itemId)?.wantDelta || 0
        valB = getLastRecord(itemHistories, b.itemId)?.wantDelta || 0
        break
      case 'view_delta':
        valA = getLastRecord(itemHistories, a.itemId)?.viewDelta || 0
        valB = getLastRecord(itemHistories, b.itemId)?.viewDelta || 0
        break
      case 'want_count':
        valA = a.wantCount || 0
        valB = b.wantCount || 0
        break
      case 'view_count':
        valA = a.viewCount || 0
        valB = b.viewCount || 0
        break
      case 'inquiry_rate':
        valA = a.viewCount > 0 ? a.wantCount / a.viewCount : 0
        valB = b.viewCount > 0 ? b.wantCount / b.viewCount : 0
        break
      default:
        return 0
    }

    return ascending ? valA - valB : valB - valA
  })
}

export function getFirstItemIdBySort(items, sortField, itemHistories = {}) {
  if (!items || items.length === 0) return null
  const sorted = sortItemsBySortField(items, sortField, itemHistories)
  return sorted[0]?.itemId || null
}

export function sortItemsBySortField(items, sortField, itemHistories = {}) {
  return [...items].sort((a, b) => {
    switch (sortField) {
      case 'want_delta':
        return (getLastRecord(itemHistories, b.itemId)?.wantDelta || 0) -
               (getLastRecord(itemHistories, a.itemId)?.wantDelta || 0)
      case 'view_delta':
        return (getLastRecord(itemHistories, b.itemId)?.viewDelta || 0) -
               (getLastRecord(itemHistories, a.itemId)?.viewDelta || 0)
      case 'want_count':
        return b.wantCount - a.wantCount
      case 'view_count':
        return b.viewCount - a.viewCount
      case 'inquiry_rate':
        const ra = a.viewCount > 0 ? a.wantCount / a.viewCount : 0
        const rb = b.viewCount > 0 ? b.wantCount / b.viewCount : 0
        return rb - ra
      default:
        return (getLastRecord(itemHistories, b.itemId)?.wantDelta || 0) -
               (getLastRecord(itemHistories, a.itemId)?.wantDelta || 0)
    }
  })
}
