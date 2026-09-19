export interface EarningsAssumptions {
  profit: number; shares: number; price: number; growth: number
  pe: number; discount: number; payout: number; margin: number
}
export function validAssumptions(a: EarningsAssumptions): boolean {
  return Object.values(a).every(Number.isFinite)
    && a.profit > 0 && a.shares > 0 && a.price > 0
    && a.growth >= -50 && a.growth <= 50 && a.pe > 0 && a.pe <= 100
    && a.discount > 0 && a.discount <= 50 && a.payout >= 0 && a.payout <= 100
    && a.margin >= 0 && a.margin <= 80
}
export function earningsScenarios(a: EarningsAssumptions) {
  if (!validAssumptions(a)) return []
  const eps = a.profit / a.shares, rate = a.discount / 100
  return [
    { name: '悲观', g: a.growth - 5, m: a.pe * 0.75 },
    { name: '基准', g: a.growth, m: a.pe },
    { name: '乐观', g: a.growth + 5, m: a.pe * 1.25 },
  ].map(s => {
    let pv = 0
    for (let year = 1; year <= 5; year++) {
      pv += eps * (1 + s.g / 100) ** year * (a.payout / 100) / (1 + rate) ** year
    }
    pv += eps * (1 + s.g / 100) ** 5 * s.m / (1 + rate) ** 5
    return { ...s, value: pv, reference: pv * (1 - a.margin / 100), gap: ((pv - a.price) / a.price) * 100 }
  })
}
