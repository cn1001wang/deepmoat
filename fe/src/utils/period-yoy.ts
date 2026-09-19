export function periodYoy(periods: string[], values: Array<number | null>): Array<number | null> {
  const byPeriod = new Map(periods.map((period, i) => [period, values[i]]))
  return periods.map((period, i) => {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(period)) return null
    const previous = byPeriod.get(`${Number(period.slice(0, 4)) - 1}${period.slice(4)}`)
    const value = values[i]
    if (value == null || previous == null || previous === 0 || !Number.isFinite(value) || !Number.isFinite(previous)) return null
    return Number((((value - previous) / Math.abs(previous)) * 100).toFixed(1))
  })
}
