// node --test tools/test_go_furmag.mjs   (FurMag ad link: record the hit, then the Discogs store)
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { hitRow, onRequestGet, STORE } from '../functions/go/furmag.js'

function fakeDb (recentN = 0) {
  const calls = []
  return {
    calls,
    prepare (sql) {
      return {
        bind (...args) { calls.push({ sql, args }); return this },
        first: async () => ({ n: recentN }),
        run: async () => { if (!calls.length || calls.at(-1).sql !== sql) calls.push({ sql, args: [] }) }
      }
    }
  }
}
const req = (h = {}) => new Request('https://maxdraco.com/go/furmag', { headers: { 'User-Agent': 'Mozilla/5.0 (iPhone) Mobile', ...h } })

test('a scan is recorded as a view of the old /furmag/ landing page, then sent to the store', async () => {
  const db = fakeDb()
  const r = new Request(req(), {})
  Object.defineProperty(r, 'cf', { value: { country: 'US' } })
  const res = await onRequestGet({ request: r, env: { BEACON: db } })
  assert.equal(res.status, 302)
  assert.equal(res.headers.get('Location'), STORE)
  assert.equal(res.headers.get('Cache-Control'), 'no-store')
  const ins = db.calls.find(c => c.sql.startsWith('INSERT INTO events'))
  assert.ok(ins, 'the hit was written')
  assert.ok(ins.args.includes('cds.maxdraco.com') && ins.args.includes('/furmag/') && ins.args.includes('view'))
  assert.ok(ins.args.includes('US') && ins.args.includes('mobile'))
})

test('nothing identifying is stored', () => {
  const row = hitRow({ country: 'US', ua: 'Mozilla/5.0 (iPhone) Mobile', referer: 'https://t.co/x?y=1', now: 1 })
  for (const k of Object.keys(row)) assert.ok(!/ip|ua|agent|id/.test(k), k)
  assert.ok(!JSON.stringify(row).includes('iPhone'))
  assert.equal(row.ref_path, '/x')
})

test('the store is reached even when the database is missing or throws', async () => {
  assert.equal((await onRequestGet({ request: req(), env: {} })).status, 302)
  const broken = { prepare () { throw new Error('d1 down') } }
  const res = await onRequestGet({ request: req(), env: { BEACON: broken } })
  assert.equal(res.status, 302)
  assert.equal(res.headers.get('Location'), STORE)
})

test('over the per-minute cap the hit is counted as dropped, not written', async () => {
  const db = fakeDb(300)
  await onRequestGet({ request: req(), env: { BEACON: db } })
  assert.ok(!db.calls.some(c => c.sql.startsWith('INSERT')))
  assert.ok(db.calls.some(c => c.sql.startsWith('UPDATE dropped')))
})
