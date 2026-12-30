import * as T from 'three';
export const wind={value:0};
const SK=new Set(['piel','dientes','ojo','pelo','hilo']);
/** Personaje: esqueleto con rotaciones en ejes del modelo y luz ambiental propia */
export class Figura{constructor(g,o={}){this.o=new T.Group();this.g=g.scene;this.o.add(this.g);this.g.updateMatrixWorld(true);this.b={};this.rq={};this.rp={};this.R={};this.mats=[];this.U={L0:{value:new T.Vector4(0,0,0,0)},L1:{value:new T.Vector4()},C0:{value:new T.Color(0)},C1:{value:new T.Color(0)},AM:{value:new T.Color(.004,.005,.008)},SW:{value:new T.Vector3()},wind};
g.scene.traverse(m=>{if(m.isBone){this.b[m.name]=m;const q=new T.Quaternion;m.getWorldQuaternion(q);const pq=new T.Quaternion;m.parent.getWorldQuaternion(pq);this.rq[m.name]=[pq,pq.clone().invert(),m.quaternion.clone(),m.position.clone()]}
if(m.isMesh){m.frustumCulled=false;m.castShadow=!/pelo|hilos|ojo|dientes/.test(m.name);m.receiveShadow=true;m.material=this.patch(m.material,o,m.name);(this.m||={})[m.name]=m}});this.x=0;this.y=0;this.h=0;this.a=0}
patch(src,o,nm){const m=src.clone(),k=src.name.split('.')[0],cloth=!SK.has(k)&&!/oro|laton|hierro|acero|corazon|cuerda/.test(k);m.side=cloth||k=='pelo'?T.DoubleSide:T.FrontSide;m.envMapIntensity=0;if(/oro|laton|acero|saya|mantot|corazon/.test(k)){m.envMap=o.tela.env;m.envMapIntensity=/oro|acero/.test(k)?.22:.10}if(cloth&&!m.map&&o.tela){m.map=o.tela.map;m.normalMap=o.tela.normalMap;m.normalScale=new T.Vector2(.55,-.55)}if(k=='ojo'){m.roughness=.06}if(k=='piel'){m.normalScale.multiplyScalar(1.15)}const U=this.U,skin=k=='piel';
m.onBeforeCompile=s=>{Object.assign(s.uniforms,U);s.vertexShader='uniform vec3 SW;uniform float wind;\n'+s.vertexShader.replace('#include <begin_vertex>',cloth?`vec3 transformed=position;{float k=smoothstep(1.25,.1,position.y);k*=k;float a=wind*1.7+position.y*5.+position.x*7.;transformed+=vec3(sin(a),0.,cos(a*.83+position.z*6.))*.013*k*(1.+length(SW)*3.);transformed-=SW*k*.55*(.8+.2*sin(a*2.));}`:'vec3 transformed=position;');
s.fragmentShader='uniform vec4 L0,L1;uniform vec3 C0,C1,AM;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`{vec3 vp=-vViewPosition;vec3 N=normal;vec3 V=normalize(vViewPosition);vec3 ad=AM*(.6+.4*N.y);
for(int i=0;i<2;i++){vec4 L=i==0?L0:L1;vec3 c=i==0?C0:C1;vec3 d=L.xyz-vp;float r2=dot(d,d);d/=sqrt(r2);float nl=dot(N,d);float w=${skin?'.35':'.12'};vec3 df=vec3(max(0.,(nl+w)/(1.+w)));${skin?'df+=vec3(.16,.03,.01)*smoothstep(-.35,.1,nl)*(1.-smoothstep(.1,.55,nl));':''}vec3 H=normalize(d+V);float sp=pow(max(0.,dot(N,H)),mix(140.,10.,roughnessFactor))*mix(1.6,.06,roughnessFactor)*step(0.,nl);vec3 at=c/(r2+.25);ad+=at*df;outgoingLight+=at*sp*mix(vec3(.25),diffuseColor.rgb*3.,metalnessFactor);}
outgoingLight+=diffuseColor.rgb*ad;}
#include <opaque_fragment>`)};m.customProgramCacheKey=()=>'f'+cloth+skin;this.mats.push(m);return m}
/** rotación (radianes) en ejes del modelo: x cabeceo, y giro, z ladeo */
rot(n,x=0,y=0,z=0){this.R[n]=[x,y,z]}
pose(P,k=1){for(const n in P){const t=P[n],c=this.R[n]||=[0,0,0];for(let i=0;i<3;i++)c[i]+=(t[i]-c[i])*k}}
apply(){for(const n in this.R){const b=this.b[n],q=this.rq[n];if(!b)continue;const r=this.R[n];E.set(r[0],r[1],r[2]);Q.setFromEuler(E);b.quaternion.copy(q[1]).multiply(Q).multiply(q[0]).multiply(q[2])}this.o.position.set(this.x,this.h,-this.y);this.o.rotation.y=this.a}
/** a = ángulo en planta hacia el que mira */
face(x,y,k=1){const t=Math.atan2(x-this.x,-(y-this.y));let d=t-this.a;d=Math.atan2(Math.sin(d),Math.cos(d));this.a+=d*k;return Math.abs(d)}
light(view,ls,map,amb){const H=[];for(const l of ls){const d=Math.hypot(l[0]-this.x,l[1]-this.y,l[2]-this.h-1.3);if(d<13&&map.los(this.x,this.y,l[0],l[1],0))H.push([l[3]/(d*d+.3),l])}H.sort((a,b)=>b[0]-a[0]);for(let i=0;i<2;i++){const U=this.U,h=H[i],c=i?U.C1:U.C0,p=i?U.L1:U.L0;if(h){const l=h[1];V.set(l[0],l[2],-l[1]).applyMatrix4(view);p.value.set(V.x,V.y,V.z,1);c.value.setRGB(l[4],l[5],l[6]).multiplyScalar(l[3]*.055*(l[7]??1))}else c.value.setRGB(0,0,0)}this.U.AM.value.setRGB(...amb)}}
const E=new T.Euler(0,0,0,'YXZ'),Q=new T.Quaternion,V=new T.Vector3;
