// Shared by the pages and by Node tests: the recurrent model, and account security.
const CLASSES=['Normal','DoS','Probe','R2L','U2R'];
const ABOUT=['ordinary traffic','someone flooding a service so nobody can use it','someone scanning the network for weak points','someone trying to get in from outside','a local user trying to gain admin rights'];
const SEVERITY=[0,.7,.5,.9,1];
class Model{
  constructor(j){Object.assign(this,j);this.N=j.w.length;this.pos=new Map(j.cols.map((c,i)=>[c[0]+'|'+(c[1]??''),i]));this.isLog=new Set(j.log)}
  encode(r){const x=[];
    this.numIdx.forEach((i,k)=>{let v=Number(r[i]);if(!Number.isFinite(v)||v<0)v=0;if(this.isLog.has(this.columns[i]))v=Math.log1p(v);x.push([this.pos.get(i+'|'),Math.min(v/this.max[k],1.5)])});
    for(const i of[1,2,3]){const p=this.pos.get(i+'|'+r[i]);if(p!==undefined)x.push([p,1])}return x}
  predict(r){const x=this.encode(r),N=this.N,states=[];let h=new Array(N).fill(0);
    for(let s=0;s<4;s++){const a=this.tv.slice();
      for(const[p,v]of x)if(v&&this.step[p]===s)for(let n=0;n<N;n++)a[n]+=v*this.Ax[p][n];
      for(let m=0;m<N;m++)for(let n=0;n<N;n++)a[n]+=h[m]*this.Ah[m][n];
      h=a.map(Math.tanh);states.push(h)}
    const z=this.tl.map((b,k)=>h.reduce((t,v,n)=>t+v*this.w[n]*this.Al[n][k],b)),m=Math.max(...z),e=z.map(v=>Math.exp(v-m)),t=e.reduce((a,b)=>a+b),p=e.map(v=>v/t);
    const k=p.indexOf(Math.max(...p)),risk=100*p.reduce((a,v,i)=>a+v*SEVERITY[i],0);
    return{p,k,risk,level:level(risk),states}}
}
const level=r=>r<25?'Low':r<50?'Medium':r<75?'High':'Critical';
const te=new TextEncoder,hex=b=>[...new Uint8Array(b)].map(v=>v.toString(16).padStart(2,'0')).join(''),un=h=>new Uint8Array(h.match(/../g).map(v=>parseInt(v,16)));
const sha=async s=>hex(await crypto.subtle.digest('SHA-256',te.encode(s)));
async function wrapKey(pw,salt){const k=await crypto.subtle.importKey('raw',te.encode(pw),'PBKDF2',false,['deriveKey']);return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:210000,hash:'SHA-256'},k,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])}
const EC={name:'ECDSA',namedCurve:'P-256'},SG={name:'ECDSA',hash:'SHA-256'};
async function createUser(name,pw){
  const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12)),kp=await crypto.subtle.generateKey(EC,true,['sign','verify']);
  const priv=await crypto.subtle.exportKey('pkcs8',kp.privateKey),pub=await crypto.subtle.exportKey('spki',kp.publicKey);
  return{name,id:hex(crypto.getRandomValues(new Uint8Array(6))),salt:hex(salt),iv:hex(iv),pub:hex(pub),key:hex(await crypto.subtle.encrypt({name:'AES-GCM',iv},await wrapKey(pw,salt),priv))}}
async function verifyUser(u,pw){
  let raw;try{raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:un(u.iv)},await wrapKey(pw,un(u.salt)),un(u.key))}catch{return null}
  const priv=await crypto.subtle.importKey('pkcs8',raw,EC,false,['sign']),pub=await crypto.subtle.importKey('spki',un(u.pub),EC,false,['verify']),ch=crypto.getRandomValues(new Uint8Array(32)),sig=await crypto.subtle.sign(SG,priv,ch);
  return await crypto.subtle.verify(SG,pub,sig,ch)?{challenge:hex(ch),signature:hex(sig)}:null}
if(typeof module!=='undefined')module.exports={Model,createUser,verifyUser,level,CLASSES};
