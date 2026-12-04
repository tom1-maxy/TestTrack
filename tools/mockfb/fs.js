export function getFirestore(){return {}}
export function doc(db,...p){return {path:p.join('/')}}
export async function getDoc(ref){const r=await window.__mockFS('get',ref.path,'null');const d=JSON.parse(r);return{exists:()=>d!==null,data:()=>d}}
export function writeBatch(){const ops=[];return{set(ref,data,opt){ops.push(['set',ref.path,data,!!(opt&&opt.merge)])},delete(ref){ops.push(['del',ref.path])},async commit(){await window.__mockFS('batch','',JSON.stringify(ops))}}}
