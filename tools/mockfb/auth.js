const K='__mockauth';
let cur=null;try{cur=JSON.parse(localStorage.getItem(K))}catch(e){}
const setCur=u=>{cur=u;if(u)localStorage.setItem(K,JSON.stringify(u));else localStorage.removeItem(K)};
export function getAuth(app){return {get currentUser(){return cur}}}
export function onAuthStateChanged(a,cb){setTimeout(()=>cb(cur),10);return()=>{}}
const err=c=>{const e=new Error(c);e.code=c;return e};
export async function createUserWithEmailAndPassword(a,em,pw){const r=JSON.parse(await window.__mockAuth('reg',em,pw));if(r.err)throw err(r.err);setCur(r.user);return{user:r.user}}
export async function signInWithEmailAndPassword(a,em,pw){const r=JSON.parse(await window.__mockAuth('login',em,pw));if(r.err)throw err(r.err);setCur(r.user);return{user:r.user}}
export async function signOut(){setCur(null)}
export async function sendPasswordResetEmail(a,em){if(!em.includes('@'))throw err('auth/invalid-email')}
