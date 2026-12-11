// GET /go/furmag: the FurMag debut-issue print ad's link (QR + printed cds.maxdraco.com/furmag,
// which cds.maxdraco.com/_redirects sends here). Max 2026-12-11: "it should route through us and
// then the discogs store so we know it hit us first".
//
// Records the hit server-side, then 302s to the Discogs store. Server-side on purpose: the
// beacon only reports when a tab is hidden, after a page has been read, and a page that forwards
// at once is never read. The row has the same shape a beacon view of the old landing page had
// (kind view, host cds.maxdraco.com, path /furmag/), so the ad's existing count keeps working;
// target names where it was sent. Same privacy as the beacon: no IP, no user agent, no ID, only
// Cloudflare's country code and mobile|desktop. Reading the request the browser already sent
// reads nothing from the device, so unlike the beacon script this needs no country gate.
//
// The redirect never waits on, or fails because of, the database: a scan always reaches the store.
import { deviceClass, splitReferrer } from '../api/b.js'

export const STORE = 'https://www.discogs.com/seller/MaxDraco/profile'
const PER_MINUTE = 300

export function hitRow ({ country, ua, referer, now }) {
  const [refHost, refPath] = splitReferrer(referer || '')
  return {
    at: now,
    kind: 'view',
    cont: 0,
    host: 'cds.maxdraco.com',
    path: '/furmag/',
    ref_host: refHost,
    ref_path: refPath,
    tag_ref: 'furmag-ad',
    country: typeof country === 'string' && /^[A-Z0-9]{2}$/.test(country) ? country : null,
    device: deviceClass(ua),
    target: 'www.discogs.com/seller/MaxDraco/profile'
  }
}

const COLS = ['at', 'kind', 'cont', 'host', 'path', 'ref_host', 'ref_path', 'tag_ref', 'country', 'device', 'target']

async function record (db, row) {
  const recent = await db.prepare('SELECT COUNT(*) AS n FROM events WHERE at > ?').bind(row.at - 60).first()
  if (recent && recent.n >= PER_MINUTE) {
    await db.prepare('UPDATE dropped SET n = n + 1 WHERE id = 1').run()
    return
  }
  await db.prepare('INSERT INTO events (' + COLS.join(', ') + ') VALUES (' + COLS.map(() => '?').join(', ') + ')')
    .bind(...COLS.map(c => row[c] ?? null)).run()
}

export async function onRequestGet ({ request, env, waitUntil }) {
  const row = hitRow({
    country: request.cf && request.cf.country,
    ua: request.headers.get('User-Agent'),
    referer: request.headers.get('Referer'),
    now: Math.floor(Date.now() / 1000)
  })
  if (env && env.BEACON) {
    const p = record(env.BEACON, row).catch(() => {})
    if (waitUntil) waitUntil(p); else await p
  }
  return new Response(null, { status: 302, headers: { Location: STORE, 'Cache-Control': 'no-store' } })
}
