import assert from 'node:assert/strict'
import { test } from 'node:test'
import { earningsScenarios } from '../src/utils/valuation.ts'
const defaults = { profit: 10, shares: 1, price: 150, growth: 0, pe: 20, discount: 10, payout: 50, margin: 25 }
test('discount dividends and terminal earnings, preserve price gap arithmetic', () => {
  const base = earningsScenarios(defaults)[1]
  const expected = [1,2,3,4,5].reduce((sum, year) => sum + 5 / 1.1**year, 0) + 200/1.1**5
  assert.ok(Math.abs(base.value - expected) < 1e-9)
  assert.ok(Math.abs(base.reference - expected * .75) < 1e-9)
  assert.ok(Math.abs(base.gap - (expected - 150) / 150 * 100) < 1e-9)
  assert.ok(base.gap < 0)
})
test('scenarios bracket the base and invalid inputs produce no value', () => {
  const results = earningsScenarios(defaults)
  assert.ok(results[0].value < results[1].value && results[1].value < results[2].value)
  for (const change of [{ shares:0 },{ price:0 },{ profit:-1 },{ discount:0 },{ growth:NaN },{ payout:101 },{ margin:81 }]) {
    assert.deepEqual(earningsScenarios({...defaults,...change}), [])
  }
})

import { periodYoy } from '../src/utils/period-yoy.ts'
test('quarterly cumulative figures compare the same quarter last year, never the preceding quarter', () => {
  assert.deepEqual(periodYoy(['2024-03-31','2024-06-30','2025-03-31','2025-06-30'], [100,150,130,175]), [null,null,30,16.7])
  assert.deepEqual(periodYoy(['2023-12-31','2025-12-31'], [100,200]), [null,null])
  assert.deepEqual(periodYoy(['2024-12-31','2025-12-31'], [0,10]), [null,null])
})
