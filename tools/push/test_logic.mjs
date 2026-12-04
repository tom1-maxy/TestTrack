import { dueFor } from './logic.mjs';
const now = Date.parse('2026-12-04T08:00:00+01:00'), m = 60e3;
const docs = [
  { id: 'plan', data: { items: [
    { id: 'a', at: now - 2 * m, title: 'fällig' }, { id: 'b', at: now + 2 * m, title: 'knapp vorher' },
    { id: 'c', at: now + 10 * m, title: 'später' }, { id: 'd', at: now - 120 * m, title: 'zu alt' }, { id: 'e', at: now - 5 * m, title: 'schon gesendet' } ] } },
  { id: 'test', data: { items: [{ id: 'x', at: now, title: 'Test' }] } },
  { id: 'state', data: { sent: { e: now - 4 * m, old: now - 5 * 864e5 } } },
  { id: 'sub_1', data: { sub: { endpoint: 'https://web.push.apple.com/abc', keys: {} } } },
  { id: 'sub_2', data: { sub: {} } } ];
const r = dueFor(docs, now);
const ok = JSON.stringify(r.due.map(i => i.id)) === '["a","x","b"]' && r.subs.length === 1 && !('old' in r.sent) && 'e' in r.sent;
console.log(r.due.map(i => i.id), r.subs.map(s => s.id), Object.keys(r.sent), ok ? 'OK' : 'FEHLER');
process.exit(ok ? 0 : 1);
