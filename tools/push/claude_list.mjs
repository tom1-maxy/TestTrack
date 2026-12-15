// Von Claude benutzt: node tools/push/claude_list.mjs eat goals training  → schreibt data.json (entschlüsselt) ins aktuelle Verzeichnis
import crypto from 'node:crypto'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const R='repos/tom1-maxy/TestTrack/actions/workflows/claude.yml';
const kp=crypto.generateKeyPairSync('rsa',{modulusLength:2048,publicKeyEncoding:{type:'spki',format:'pem'},privateKeyEncoding:{type:'pkcs8',format:'pem'}});
const pub=fs.readFileSync(new URL('./claude_pub.pem',import.meta.url),'utf8'),key=crypto.randomBytes(32),iv=crypto.randomBytes(12);
const c=crypto.createCipheriv('aes-256-gcm',key,iv),d=Buffer.concat([c.update(JSON.stringify({pub:kp.publicKey,keys:process.argv.slice(2)})),c.final()]);
const k=crypto.publicEncrypt({key:pub,padding:crypto.constants.RSA_PKCS1_OAEP_PADDING,oaepHash:'sha256'},key);
const payload=Buffer.from(JSON.stringify({k:k.toString('base64'),iv:iv.toString('base64'),tag:c.getAuthTag().toString('base64'),d:d.toString('base64')})).toString('base64');
const gh=a=>execFileSync('gh',a,{encoding:'utf8',maxBuffer:1e9});
const last=()=>JSON.parse(gh(['api',R+'/runs?per_page=1','--jq','.workflow_runs[0]|{id,status,conclusion}'])||'{}');
const before=last().id;
gh(['api','-X','POST',R+'/dispatches','-f','ref=main','-f','inputs[mode]=list','-f','inputs[payload]='+payload]);
let r;for(let i=0;i<60;i++){await new Promise(s=>setTimeout(s,5000));r=last();if(r.id!==before&&r.status==='completed')break;}
let lines=[];let ok=false;for(let i=0;i<12&&!ok;i++){if(i)await new Promise(s=>setTimeout(s,5000));try{lines=gh(['api',`repos/tom1-maxy/TestTrack/actions/runs/${r.id}/jobs`,'--jq','.jobs[0].id']).trim();const log=gh(['api',`repos/tom1-maxy/TestTrack/actions/jobs/${lines}/logs`]);ok=/Liste ok/.test(log);lines=log.split('\n').filter(l=>/ LIST\d{4} /.test(l)).map(l=>l.replace(/^.*LIST\d{4} /,'').trim());}catch(e){lines=[]}}
console.log(r.conclusion,lines.length);
const x=JSON.parse(Buffer.from(lines.join(''),'hex').toString());
const kk=crypto.privateDecrypt({key:kp.privateKey,padding:crypto.constants.RSA_PKCS1_OAEP_PADDING,oaepHash:'sha256'},Buffer.from(x.k,'base64'));
const dc=crypto.createDecipheriv('aes-256-gcm',kk,Buffer.from(x.iv,'base64'));dc.setAuthTag(Buffer.from(x.tag,'base64'));
fs.writeFileSync('data.json',Buffer.concat([dc.update(Buffer.from(x.d,'base64')),dc.final()]));console.log('ok');
