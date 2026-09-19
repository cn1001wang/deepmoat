import type { Stock } from '@/api/finance'
interface MarketSnapshot { at: number; rows: Stock[] }
function database(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('deepmoat-research-cache', 1)
    req.onupgradeneeded = () => req.result.createObjectStore('snapshots')
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
    req.onblocked = () => reject(new Error('缓存数据库被其他页面占用'))
  })
}
export async function readMarketSnapshot(): Promise<MarketSnapshot | null> {
  const db = await database()
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('snapshots', 'readonly')
      const req = tx.objectStore('snapshots').get('market-v3')
      req.onsuccess = () => { const value = req.result; resolve(value && Date.now() - value.at < 15 * 60 * 1000 ? value : null) }
      req.onerror = () => reject(req.error)
    })
  } finally { db.close() }
}
export async function writeMarketSnapshot(value: MarketSnapshot): Promise<void> {
  const db = await database()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction('snapshots', 'readwrite')
      tx.objectStore('snapshots').put(value, 'market-v3')
      tx.oncomplete = () => resolve()
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error)
    })
  } finally { db.close() }
}
