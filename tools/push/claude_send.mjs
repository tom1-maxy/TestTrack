// Von Claude benutzt: node tools/push/claude_send.mjs add eintraege.json   (oder: del ids.json | check)
// eintraege.json = {"e":[{"ds":"2026-12-08","meal":"Mittagessen","name":"Pasta (250 g)","amt":1,"unit":"Portion","kcal":..,"protein":..,"fat":..,"satfat":..,"carbs":..,"sugar":..,"fiber":..,"salt":..}]}
// ids.json = {"del":["c…"]}. Verschlüsselt mit claude_pub.pem, löst .github/workflows/claude.yml aus und wartet auf das Ergebnis.
import crypto from 'node:crypto'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const [mode = 'check', file] = process.argv.slice(2), R = 'repos/tom1-maxy/TestTrack/actions/workflows/claude.yml';
let payload = '';
if (file) { const pub = fs.readFileSync(new URL('./claude_pub.pem', import.meta.url), 'utf8'), key = crypto.randomBytes(32), iv = crypto.randomBytes(12);
  const c = crypto.createCipheriv('aes-256-gcm', key, iv), d = Buffer.concat([c.update(fs.readFileSync(file)), c.final()]);
  const k = crypto.publicEncrypt({ key: pub, padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: 'sha256' }, key);
  payload = Buffer.from(JSON.stringify({ k: k.toString('base64'), iv: iv.toString('base64'), tag: c.getAuthTag().toString('base64'), d: d.toString('base64') })).toString('base64'); }
const gh = a => execFileSync('gh', a, { encoding: 'utf8' });
const last = () => JSON.parse(gh(['api', R + '/runs?per_page=1', '--jq', '.workflow_runs[0]|{id,status,conclusion}']) || '{}');
const before = last().id;
gh(['api', '-X', 'POST', R + '/dispatches', '-f', 'ref=main', '-f', 'inputs[mode]=' + mode, '-f', 'inputs[payload]=' + payload]);
let r; for (let i = 0; i < 60; i++) { await new Promise(s => setTimeout(s, 5000)); r = last(); if (r.id !== before && r.status === 'completed') break; }
let log = [];
for (let i = 0; i < 6 && !log.some(l => /Eingetragen|Gelöscht|Zugriff|fehlgeschlagen|fehlt/.test(l)); i++) { if (i) await new Promise(s => setTimeout(s, 5000)); try { log = gh(['run', 'view', String(r.id), '-R', 'tom1-maxy/TestTrack', '--log']).split('\n').filter(l => /Eingetragen:|Gelöscht:|Zugriff ok|Konten mit Daten|fehlgeschlagen|Secret fehlt/.test(l)).map(l => l.replace(/^.*Z /, '')); } catch (e) {} }
console.log(r.conclusion, log.join(' | '));
