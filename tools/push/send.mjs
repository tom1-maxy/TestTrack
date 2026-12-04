// Schickt fällige TestTrack-Mitteilungen. Läuft alle 5 Min. per GitHub Action (.github/workflows/push.yml).
// Secret: FIREBASE_SA (Service-Account-JSON aus Firebase). Die VAPID-Schlüssel erzeugt der Sender selbst (server/vapid, für Apps nicht lesbar)
// und legt den öffentlichen Teil jedem Konto in users/{uid}/push/vapid ab.
import { dueFor } from './logic.mjs';
if (!process.env.FIREBASE_SA) { console.log('Secrets fehlen noch – nichts zu tun.'); process.exit(0); }
const { default: admin } = await import('firebase-admin');
const { default: webpush } = await import('web-push');
admin.initializeApp({ credential: admin.credential.cert(JSON.parse(process.env.FIREBASE_SA)) });
const db = admin.firestore();
const vref = db.doc('server/vapid');
let v = (await vref.get()).data();
if (!v || !v.pub || !v.priv) { const k = webpush.generateVAPIDKeys(); v = { pub: k.publicKey, priv: k.privateKey, t: Date.now() }; await vref.set(v); console.log('Neue VAPID-Schlüssel erzeugt'); }
webpush.setVapidDetails('https://tom1-maxy.github.io/TestTrack/', v.pub, v.priv);
const now = Date.now();
const snap = await db.collectionGroup('push').get();
const users = {};
snap.forEach(d => { const p = d.ref.parent.path; (users[p] = users[p] || []).push({ id: d.id, data: d.data(), ref: d.ref }); });
// jedem Konto den öffentlichen Schlüssel bereitlegen (damit sich Geräte anmelden können)
const have = new Set(Object.entries(users).filter(([, ds]) => ds.some(d => d.id === 'vapid' && d.data.pub === v.pub)).map(([p]) => p));
let pageToken;
do { const r = await admin.auth().listUsers(1000, pageToken); for (const u of r.users) { const p = 'users/' + u.uid + '/push'; if (!have.has(p)) await db.doc(p + '/vapid').set({ pub: v.pub }); } pageToken = r.pageToken; } while (pageToken);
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
