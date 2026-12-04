// Schickt fällige TestTrack-Mitteilungen. Läuft alle 5 Min. per GitHub Action (.github/workflows/push.yml).
// Secrets: FIREBASE_SA (Service-Account-JSON aus Firebase), VAPID_PRIVATE (privater Schlüssel zu PUSH_PUB in index.html).
import { dueFor } from './logic.mjs';
const PUB = 'BH7MeZXOvr3CKw3OT_fonOh_5E35hzzrwhz8r_xL1OmVTjFFh2hY5GiNhOHKIv2_gHInXlnf0F53ez76bZTS-Hw';
if (!process.env.FIREBASE_SA || !process.env.VAPID_PRIVATE) { console.log('Secrets fehlen noch – nichts zu tun.'); process.exit(0); }
const { default: admin } = await import('firebase-admin');
const { default: webpush } = await import('web-push');
admin.initializeApp({ credential: admin.credential.cert(JSON.parse(process.env.FIREBASE_SA)) });
const db = admin.firestore();
webpush.setVapidDetails('https://tom1-maxy.github.io/TestTrack/', PUB, process.env.VAPID_PRIVATE.trim());
const now = Date.now();
const snap = await db.collectionGroup('push').get();
const users = {};
snap.forEach(d => { const p = d.ref.parent.path; (users[p] = users[p] || []).push({ id: d.id, data: d.data(), ref: d.ref }); });
let total = 0;
for (const [path, docs] of Object.entries(users)) {
  const { due, subs, sent } = dueFor(docs, now);
  if (!due.length) continue;
  if (!subs.length) { due.forEach(i => sent[i.id] = now); await db.doc(path + '/state').set({ sent }); continue; }
  for (const it of due) {
    const payload = JSON.stringify({ title: it.title, body: it.body, tag: it.tag || it.id, url: './' });
    for (const s of subs) {
      try { await webpush.sendNotification(s.sub, payload, { TTL: 3600, urgency: 'high' }); total++; }
      catch (e) {
        console.log('Fehler', s.id, e.statusCode || e.message);
        if (e.statusCode === 404 || e.statusCode === 410) { await db.doc(path + '/' + s.id).delete().catch(() => {}); }
      }
    }
    sent[it.id] = now;
  }
  await db.doc(path + '/state').set({ sent, last: now });
}
console.log('Gesendet:', total);
process.exit(0);
