// Micrófono: mide el ruido real de la habitación. Todo se queda en la memoria de la página: no se graba en disco ni se envía.
let C,flujo,nodo,anillo,pos=0,suelo=null,seg=0,ev=0,habla=0,quieto=0,tramo=0;export const M={on:false,ex:0,sens:1,juego:()=>-90,alOir:null,trozos:[],db:-90,suelo:-60};
export async function enciende(){if(M.on)return true;if(!navigator.mediaDevices?.getUserMedia)throw Object.assign(new Error('sin micro'),{name:'NotSupportedError'});
 flujo=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:false,autoGainControl:false}});C=new(window.AudioContext||window.webkitAudioContext)();await C.resume();
 const s=C.createMediaStreamSource(flujo),g=C.createGain();g.gain.value=0;nodo=C.createScriptProcessor(2048,1,1);anillo=new Float32Array(C.sampleRate*2|0);suelo=null;seg=0;nodo.onaudioprocess=e=>oye(e.inputBuffer.getChannelData(0));s.connect(nodo);nodo.connect(g).connect(C.destination);for(const t of flujo.getTracks())t.onended=apaga;M.on=true;return true}
export function apaga(){M.on=false;M.ex=0;M.trozos.length=0;if(nodo)nodo.onaudioprocess=null;flujo?.getTracks().forEach(t=>t.stop());C?.close().catch(()=>{});nodo=flujo=C=null}
function oye(d){let s=0,m=0;for(const v of d)m+=v;m/=d.length;for(const v of d){s+=(v-m)*(v-m);anillo[pos]=v;pos=(pos+1)%anillo.length}const dt=d.length/C.sampleRate,db=Math.max(-80,10*Math.log10(s/d.length+1e-9));seg+=dt;M.db=db;
 if(suelo===null)suelo=Math.min(-38,db);suelo+=(db-suelo)*(db<suelo?.25:seg<1.5?.12:.004);suelo=Math.max(-72,Math.min(-30,suelo));M.suelo=suelo;
 // si el propio juego suena fuerte por los altavoces, exige más
 const umbral=13/M.sens+Math.max(0,M.juego()+34)*.8,ex=db-suelo-umbral;M.ex=Math.max(ex,M.ex-dt*40);
 if(ex>0){habla+=dt;quieto=0}else{quieto+=dt;if(quieto>.35){if(tramo>.45)guarda(tramo+.35);tramo=0;habla=0}}if(habla)tramo+=dt;
 ev-=dt;if(seg>1.2&&ev<=0&&ex>0&&(habla>.07||ex>16)){ev=.6;M.alOir?.(ex)}}
function guarda(t){const n=Math.min(anillo.length,t*C.sampleRate|0),o=new Float32Array(n);let p=0;for(let i=0;i<n;i++){o[i]=anillo[(pos-n+i+anillo.length)%anillo.length];p=Math.max(p,Math.abs(o[i]))}if(p<.004)return;for(let i=0;i<n;i++)o[i]*=.55/p*Math.min(1,i/900,(n-i)/2500);M.trozos.push({d:o,r:C.sampleRate});if(M.trozos.length>3)M.trozos.shift()}
