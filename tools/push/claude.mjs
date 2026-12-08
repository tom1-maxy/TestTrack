// «Claude trägt ein»: schreibt Mahlzeiten, die Julian im Chat nennt, direkt in sein TestTrack-Konto.
// Aufruf über .github/workflows/claude.yml (workflow_dispatch). Die Daten kommen VERSCHLÜSSELT (Repo ist öffentlich):
// RSA-OAEP-SHA256 (Schlüsselpaar in Firestore server/claude, für Apps nicht lesbar) + AES-256-GCM. Logs enthalten keine Inhalte.
// mode: key (öffentlichen Schlüssel ausgeben) | check (Zugriff prüfen) | add (Einträge) | del (Einträge per id löschen)
import crypto from 'node:crypto';
import { applyEntries, removeEntries } from './claude_logic.mjs';
if (!process.env.FIREBASE_SA) { console.log('Secret fehlt.'); process.exit(1); }
const { default: admin } = await import('firebase-admin');
admin.initializeApp({ credential: admin.credential.cert(JSON.parse(process.env.FIREBASE_SA)) });
const db = admin.firestore(), mode = process.env.MODE || 'check', PART = 300000;
const kref = db.doc('server/claude');
let K = (await kref.get()).data();
if (!K || !K.pub) { const p = crypto.generateKeyPairSync('rsa', { modulusLength: 3072, publicKeyEncoding: { type: 'spki', format: 'pem' }, privateKeyEncoding: { type: 'pkcs8', format: 'pem' } }); K = { pub: p.publicKey, priv: p.privateKey, t: Date.now() }; await kref.set(K); console.log('Neues Schlüsselpaar erzeugt'); }
if (mode === 'key') { console.log('PUBKEY-BEGIN\n' + K.pub + 'PUBKEY-END'); process.exit(0); }
// Konto finden: Konten mit TestTrack-Daten, das zuletzt benutzte
const metas = [];
let pt; do { const r = await admin.auth().listUsers(1000, pt); for (const u of r.users) { const m = await db.doc(`users/${u.uid}/tt/meta`).get(); if (m.exists) metas.push({ uid: u.uid, u: (m.data() || {}).u || 0 }); } pt = r.pageToken; } while (pt);
metas.sort((a, b) => b.u - a.u);
console.log('Konten mit Daten:', metas.length);
if (!metas.length) process.exit(1);
const uid = metas[0].uid, base = `users/${uid}/tt`;
const readKey = async (tx, meta, k) => { const r = (meta.k || {})[k]; if (!r || r.del) return null; const parts = await Promise.all(Array.from({ length: r.n || 1 }, (_, i) => tx.get(db.doc(`${base}/k_${k}_${i}`)))); return JSON.parse(parts.map(p => p.exists ? p.data().d : '').join('') || 'null'); };
if (mode === 'check') { const m = (await db.doc(`${base}/meta`).get()).data() || {}; console.log('Zugriff ok. Schlüssel im Konto:', Object.keys(m.k || {}).length); process.exit(0); }
// Nutzlast entschlüsseln
let P;
try { const x = JSON.parse(Buffer.from(process.env.PAYLOAD || '', 'base64').toString());
  const key = crypto.privateDecrypt({ key: K.priv, padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: 'sha256' }, Buffer.from(x.k, 'base64'));
  const dc = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(x.iv, 'base64')); dc.setAuthTag(Buffer.from(x.tag, 'base64'));
  P = JSON.parse(Buffer.concat([dc.update(Buffer.from(x.d, 'base64')), dc.final()]).toString()); }
catch (e) { console.log('Entschlüsseln fehlgeschlagen'); process.exit(1); }
const res = await db.runTransaction(async tx => {
  const mref = db.doc(`${base}/meta`), meta = (await tx.get(mref)).data() || { k: {} };
  const eat = (await readKey(tx, meta, 'eat')) || {}, meals = (await readKey(tx, meta, 'meals')) || [];
  const n = mode === 'del' ? removeEntries(eat, P.del || []) : applyEntries(eat, meals, P.e || []);
  const j = JSON.stringify(eat), np = Math.max(1, Math.ceil(j.length / PART)), old = ((meta.k || {}).eat || {}).n || 0, now = Date.now();
  for (let i = 0; i < np; i++) tx.set(db.doc(`${base}/k_eat_${i}`), { d: j.slice(i * PART, (i + 1) * PART) });
  for (let i = np; i < old; i++) tx.delete(db.doc(`${base}/k_eat_${i}`));
  tx.set(mref, { k: { eat: { t: now, n: np, del: false } }, u: now, dev: 'claude', d: { claude: { nm: 'Claude (Chat)', t: now, v: 1000 } } }, { merge: true });
  return n; });
console.log(mode === 'del' ? 'Gelöscht:' : 'Eingetragen:', res);
process.exit(0);
