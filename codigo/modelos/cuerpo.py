import sys;sys.path.insert(0,'./src')
import bpy,numpy as np,mh,piel,time,mathutils,json
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
N=sys.argv[1];TX=int(sys.argv[2]) if len(sys.argv)>2 else 1024;OUT='./out/';t0=time.time()
bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2
Y='caucasian/';CLOSE={f'expression/units/caucasian/eye-{s}-closure':1 for s in('left','right')}
OLD={'macrodetails/caucasian-female-old':1,'macrodetails/universal-female-old-averagemuscle-minweight':1,'head/head-age-incr':1}
YOU={'macrodetails/caucasian-female-young':1,'macrodetails/universal-female-young-averagemuscle-averageweight':1}
C={
'escucha':{**OLD,**CLOSE,'cheek/*-cheek-volume-decr':1,'cheek/*-cheek-bones-incr':.8,'neck/neck-scale-vert-incr':.9,'neck/neck-scale-horiz-decr':.8,'head/head-scale-vert-incr':.35,'eyes/*-eye-push1-in':1,'nose/nose-scale-horiz-decr':.5,'nose/nose-hump-incr':.5,'chin/chin-triangle':.6,'ears/*-ear-scale-incr':1,'ears/*-ear-wing-incr':1,'ears/*-ear-scale-vert-incr':.8},
'dolorosa':{**YOU,'head/head-oval':.8,'eyes/*-eye-scale-incr':.55,'mouth/mouth-scale-horiz-decr':.5,'nose/nose-scale-horiz-decr':.5,'nose/nose-greek-incr':.5,'expression/units/caucasian/eyebrows-left-inner-up':.9,'expression/units/caucasian/eyebrows-right-inner-up':.9,'expression/units/caucasian/mouth-parling':.35},
'abadesa':{**OLD,'head/head-scale-vert-incr':1,'head/head-rectangular':.4,'cheek/*-cheek-volume-decr':1,'cheek/*-cheek-inner-decr':1,'cheek/*-cheek-bones-incr':1,'chin/chin-height-incr':.5,'neck/neck-scale-vert-incr':1,'nose/nose-hump-incr':1,'nose/nose-scale-vert-incr':.5,'eyes/*-eye-push1-in':1,'eyes/*-eye-scale-incr':.5,'expression/units/caucasian/eye-left-opened-up':.8,'expression/units/caucasian/eye-right-opened-up':.8},
'ines':{**YOU,'head/head-oval':.6,'eyes/*-eye-scale-incr':.3,'mouth/mouth-upperlip-volume-incr':.4,'mouth/mouth-lowerlip-volume-incr':.4,'nose/nose-scale-horiz-decr':.35,'nose/nose-point-up':.3,'expression/units/caucasian/eyebrows-left-inner-up':.55,'expression/units/caucasian/eyebrows-right-inner-up':.55}}[N]
V0,T,F,FT,gs=mh.base();VM=mh.apply(V0,C);bones,WT=mh.rig(VM);V=mh.B(VM);V[:,2]-=0
# ---- huesos que se conservan
KEEP={'spine05':'cadera','spine03':'espalda','spine01':'pecho','neck01':'cuello','head':'cabeza','jaw':'boca'}
for s in'LR':
    KEEP.update({f'clavicle.{s}':f'clav{s}',f'upperarm01.{s}':f'brazo{s}',f'lowerarm01.{s}':f'ante{s}',f'wrist.{s}':f'mano{s}',f'upperleg01.{s}':f'muslo{s}',f'lowerleg01.{s}':f'pierna{s}',f'foot.{s}':f'pie{s}'})
    for f in range(1,6):
        for k in range(1,4):KEEP[f'finger{f}-{k}.{s}']=f'd{f}{k}{s}'
def up(b):
    while b and b not in KEEP:b=bones[b][2]
    return KEEP.get(b,'cadera')
hd={KEEP[b]:mh.B(np.array(bones[b][0])[None])[0] for b in KEEP};par={KEEP[b]:(up(bones[b][2]) if b!='spine05' else None) for b in KEEP}
tip={s+str(f):mh.B(np.array(bones[f'finger{f}-3.{s}'][1])[None])[0] for s in'LR' for f in range(1,6)}
names=list(hd);ix={n:i for i,n in enumerate(names)};W=np.zeros((len(V),len(names)))
for b,l in WT.items():
    j=ix[up(b)]
    for v,w in l:W[v,j]+=w
W/=np.maximum(W.sum(1,keepdims=True),1e-9);W[W.sum(1)==0,0]=1
# ---- proporciones (la Abadesa es enorme, con brazos larguísimos)
def pose(R,V,hd,tip):
    """R: hueso -> matriz 3x3 en ejes del modelo (+ escala)"""
    G={}
    def g(b):
        if b in G:return G[b]
        L=Matrix.Translation(Vector(hd[b]))@R.get(b,Matrix.Identity(4))@Matrix.Translation(-Vector(hd[b]));G[b]=(g(par[b])@L) if par[b] else L;return G[b]
    M=np.array([np.array(g(b)) for b in names]);Vh=np.c_[V,np.ones(len(V))];P=np.einsum('vb,bij,vj->vi',W,M,Vh)[:,:3]
    ap=lambda b,x:(np.array(G[b])@np.r_[x,1])[:3]
    return P,{b:ap(par[b] or b,hd[b]) for b in names},{k:ap(f'd{k[1]}3{k[0]}',x) for k,x in tip.items()}
E=lambda x,y,z:mathutils.Euler([np.radians(a) for a in(x,y,z)],'XYZ').to_matrix().to_4x4()
R={};dn={'escucha':46,'dolorosa':38,'abadesa':44,'ines':36}[N]
for s,k in(('L',1),('R',-1)):
    R['brazo'+s]=E(-6,k*dn,0)
    if N in('dolorosa','ines'):R['brazo'+s]=E(-14,k*(dn+6),0);R['ante'+s]=E(-62,0,-k*48);
    else:R['ante'+s]=E(-28,0,-k*8)
    for f in range(2,6):
        for q in range(1,4):R[f'd{f}{q}{s}']=E(-(8 if N in('escucha','abadesa') else 12),0,0)
V,hd,tip=pose(R,V,hd,tip)
if N in('escucha','abadesa'):# dedos y antebrazos alargados
    for s in'LR':
        a=1.35 if N=='abadesa' else 1.12;fz=1.75 if N=='abadesa' else 1.42
        def stretch(cn,axis,k,mask):
            global V
            d=np.array(axis)/np.linalg.norm(axis);fn=lambda x,m:x+((x-cn)@d*(k-1)*m)[...,None]*d if np.ndim(x)>1 else x+((x-cn)@d*(k-1)*m)*d
            V=fn(V,mask);return fn
        def sub(root):return [b for b in names if b==root or (par[b] and b in sub_(root))]
        def sub_(r):
            o=[]
            for b in names:
                c=b
                while c:
                    if c==r:o.append(b);break
                    c=par[c]
            return o
        S=sub_('ante'+s);fn=stretch(hd['ante'+s],hd['mano'+s]-hd['ante'+s],a,W[:,[ix[b] for b in S]].sum(1));c0=hd['ante'+s].copy();d=(hd['mano'+s]-c0);sh=d*(a-1)
        # la mano se traslada entera, sin deformarse
        SM=sub_('mano'+s);m=W[:,[ix[b] for b in SM]].sum(1);dd=d/np.linalg.norm(d);V=V-((V-c0-0)@dd*(1-1/a)*m)[:,None]*dd+m[:,None]*sh
        for b in SM:hd[b]=hd[b]+sh
        for f in range(1,6):tip[s+str(f)]=tip[s+str(f)]+sh
        for f in range(1,6):
            SF=sub_(f'd{f}1{s}');m=W[:,[ix[b] for b in SF]].sum(1);c0=hd[f'd{f}1{s}'].copy();ax=tip[s+str(f)]-c0;dd=ax/np.linalg.norm(ax);V=V+((V-c0)@dd*(fz-1)*m)[:,None]*dd
            for b in SF:hd[b]=hd[b]+((hd[b]-c0)@dd*(fz-1))*dd
            tip[s+str(f)]=tip[s+str(f)]+((tip[s+str(f)]-c0)@dd*(fz-1))*dd
zf=V[[v for i in gs['body'] for v in F[i]],2].min();V[:,2]-=zf
for d in(hd,tip):
    for k in d:d[k]=d[k]-[0,0,zf]
# ---- caras visibles e islas de textura
pr=list(range(len(T)))
def fnd(a):
    while pr[a]!=a:pr[a]=pr[pr[a]];a=pr[a]
    return a
for i in gs['body']:
    r=fnd(FT[i][0])
    for x in FT[i][1:]:pr[fnd(x)]=r
isl={}
for i in gs['body']:isl.setdefault(fnd(FT[i][0]),[]).append(i)
by=sorted(isl.values(),key=lambda f:T[[x for i in f for x in FT[i]]].min(0)[0]);nf={len(f):f for f in isl.values()}
headI=nf[3116];mouthI=nf[398];bodyI=nf[3938];hands=[f for f in isl.values() if len(f)==1598];sock=[f for f in isl.values() if len(f)==293]
wh=lambda b:W[:,ix[b]]
neckW=W[:,ix['cuello']]+W[:,ix['cabeza']]+W[:,ix['boca']]
vz=V[:,2];zn=hd['cuello'][2]
sel_neck=[i for i in bodyI if np.mean(vz[F[i]])>zn-.045 and abs(np.mean(V[F[i],0]))<.13]
fore=[];
for s in'LR':
    d=hd['mano'+s]-hd['ante'+s];l=d@d
    aw=W[:,[ix['ante'+s],ix['mano'+s],ix['brazo'+s]]].sum(1)
    fore.append([i for i in bodyI if aw[F[i]].mean()>.6 and np.mean((V[F[i]]-hd['ante'+s])@d/l)>.12])
UV=np.array(T);parts=[]# (caras, parte, transformación)
def comp(fs):
    q={};
    for i in fs:
        for x in FT[i]:q.setdefault(x,x)
    def r(a):
        while q[a]!=a:q[a]=q[q[a]];a=q[a]
        return a
    for i in fs:
        for x in FT[i][1:]:q[r(x)]=r(FT[i][0])
    o={}
    for i in fs:o.setdefault(r(FT[i][0]),[]).append(i)
    return list(o.values())
def place(fs,box,mir=False):
    ids=np.unique([x for i in fs for x in FT[i]]);u=T[ids].copy()
    if mir:u[:,0]=-u[:,0]
    lo,hi=u.min(0),u.max(0);k=min((box[2]-box[0])/(hi-lo)[0],(box[3]-box[1])/(hi-lo)[1]);UV[ids]=(u-lo)*k+[box[0],box[1]]
place(headI,(.004,.004,.53,.996));place(hands[0],(.54,.004,.995,.42));place(hands[1],(.54,.004,.995,.42),True)
place(mouthI,(.54,.88,.68,.996));place(sock[0],(.70,.90,.76,.996));place(sock[1],(.70,.90,.76,.996),True)
nc=comp(sel_neck);nc.sort(key=len,reverse=True);x=.54
for c in nc[:3]:place(c,(x,.67,x+(.45 if len(nc)==1 else .225),.875));x+=.228
if len(nc)>3:sel_neck=[i for c in nc[:3] for i in c]
for k,f in enumerate(fore):
    fc=comp(f);fc.sort(key=len,reverse=True);print('antebrazo',[len(c) for c in fc]);x=.54
    for c in fc[:2]:place(c,(x,.43,x+.225,.66),bool(k));x+=.228
    fore[k]=[i for c in fc[:2] for i in c]
FS=headI+mouthI+sel_neck+hands[0]+hands[1]+sock[0]+sock[1]+fore[0]+fore[1]
PT=np.zeros(len(T),int)
for f,k in((hands[0]+hands[1]+fore[0]+fore[1],1),(mouthI,2),(sock[0]+sock[1],3)):PT[[x for i in f for x in FT[i]]]=k
used=np.unique([v for i in FS for v in F[i]]);mp={v:i for i,v in enumerate(used)}
sc=bpy.context.scene;[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
def weights(o,Wm):
    for j,n in enumerate(names):
        k=np.nonzero(Wm[:,j]>.01)[0]
        if len(k):
            g=o.vertex_groups.new(name=n)
            for v in k:g.add([int(v)],float(Wm[v,j]),'REPLACE')
def mesh(n,v,f,mat=None,uv=None):
    me=bpy.data.meshes.new(n);me.from_pydata([list(map(float,x)) for x in v],[],[list(map(int,x)) for x in f]);
    if uv is not None:me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=bpy.data.objects.new(n,me);sc.collection.objects.link(o)
    if mat:me.materials.append(mat)
    return o
def mat(n,c=(1,1,1),r=.5,met=0,img=None,nor=None,rou=None,nk=1):
    m=bpy.data.materials.new(n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=met
    def ti(i,cs):t=nt.nodes.new('ShaderNodeTexImage');t.image=i;i.colorspace_settings.name=cs;return t
    if img:nt.links.new(ti(img,'sRGB').outputs[0],b.inputs['Base Color'])
    if nor:q=nt.nodes.new('ShaderNodeNormalMap');q.inputs[0].default_value=nk;nt.links.new(ti(nor,'Non-Color').outputs[0],q.inputs[1]);nt.links.new(q.outputs[0],b.inputs['Normal'])
    if rou:s=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(ti(rou,'Non-Color').outputs[0],s.inputs[0]);nt.links.new(s.outputs[1],b.inputs['Roughness'])
    return m
def image(n,a):
    a=np.clip(a,0,1);h,w=a.shape[:2]
    if a.ndim==2:a=np.stack([np.ones_like(a),a,np.zeros_like(a)],2)
    i=bpy.data.images.new(n,w,h);i.pixels.foreach_set(np.concatenate([a,np.ones((h,w,1))],2).astype('f4').ravel());i.filepath_raw=OUT+n+'.png';i.file_format='PNG';i.save();i.pack();return i
skin=mesh('piel',V[used],[[mp[v] for v in F[i]] for i in FS],None,[UV[x] for i in FS for x in FT[i]]);weights(skin,W[used])
# ---- puntos de referencia
ey={s:mh.B(np.array(bones['eye.'+s][0])[None])[0] for s in'LR'}
def helper(g):
    ids=np.unique([v for i in gs[g] for v in F[i]]);return ids
eyc={s:(V[helper(f'helper-{s.lower()}-eye')].min(0)+V[helper(f'helper-{s.lower()}-eye')].max(0))/2 for s in'LR'};er=np.ptp(V[helper('helper-l-eye')][:,0])/2
vh=set(v for i in headI for v in F[i]);rim=lambda f:np.array(sorted(vh&set(v for i in f for v in F[i])))
mr=rim(mouthI);mr=mr[V[mr,1]<np.percentile(V[mr,1],100)];er_={s:min((rim(q) for q in sock),key=lambda r:np.linalg.norm(V[r].mean(0)-eyc[s])) for s in'LR'}
Vm=V[mr];hv=V[list(vh)];cen=hv[abs(hv[:,0])<.004];nose=cen[np.argmin(cen[:,1]+(abs(cen[:,2]-eyc['L'][2]+.03)>.03)*9)]
L=dict(e=eyc['L'][0],eyez=eyc['L'][2],bocaz=Vm[:,2].mean(),bocaw=Vm[:,0].max(),narizz=nose[2],barbz=cen[cen[:,1]<nose[1]+.05][:,2].min(),frente=nose[1]+.085,orejax=np.percentile(abs(hv[:,0]),96),nudillos=[hd[f'd{f}{k}L'] for f in range(2,6) for k in(1,2,3)],punta=[(tip['L'+str(f)],.55) for f in range(1,6)])
print({k:np.round(v,4) for k,v in L.items() if not isinstance(v,list)},'nudos boca',len(mr))
# ---- alta resolución para alturas y raycast
bm=BVHTree.FromPolygons([Vector(x) for x in V],[F[i] for i in headI]);ray=lambda x,z:(lambda h:np.array(h[0]) if h[0] else None)(bm.ray_cast(Vector((x,-1,z)),Vector((0,1,0))))
holes=[];thr=mat('hilo',(.17,.125,.085),.7);TV=[];TF=[];TW=[]
def tube(pts,r,w,sd=5):
    pts=[np.array(p) for p in pts];b=len(TV)
    for i,p in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];d/=np.linalg.norm(d)+1e-9;a=np.cross(d,[0,1,.1]);a/=np.linalg.norm(a)+1e-9;c=np.cross(d,a)
        for k in range(sd):t=k/sd*6.283;TV.append(p+r*(a*np.cos(t)+c*np.sin(t)));TW.append(w[i] if np.ndim(w) else w)
    for i in range(len(pts)-1):
        for k in range(sd):TF.append([b+i*sd+k,b+i*sd+(k+1)%sd,b+(i+1)*sd+(k+1)%sd,b+(i+1)*sd+k])
rg=np.random.default_rng(5)
def seam(R_,n,up_,dn,r,jaw,skip=()):
    x=V[R_];x0,x1=x[:,0].min(),x[:,0].max()
    for k in range(n):
        if k in skip:continue
        u=x0+(x1-x0)*(k+.5)/n;z=np.interp(u,*(lambda q:(q[:,0],q[:,2]))(x[np.argsort(x[:,0])]))
        sl=rg.uniform(-.0016,.0016);a=ray(u+sl,z+up_*rg.uniform(.85,1.15));b=ray(u-sl,z-dn*rg.uniform(.85,1.15))
        if a is None or b is None:continue
        holes.extend([a,b]);m=[a+(b-a)*t+np.array([0,-(.0012+.0016*np.sin(np.pi*t)) if 0<t<1 else .001,0]) for t in np.linspace(0,1,7)];tube(m,r,list(np.linspace(0,1,7)) if jaw else 0)
        if k<n-1 and k+1 not in skip:# puntada que cruza por fuera
            c=ray(u+(x1-x0)/n,z+up_)
            if c is not None:tube([b+(c-b)*t+np.array([0,-(.0008+.0018*np.sin(np.pi*t)),0]) for t in np.linspace(0,1,6)],r*.85,list(np.linspace(1,0,6)) if jaw else 0)
if N=='escucha':
    seam(mr,8,.0085,.0095,.00095,True);[seam(er_[s],5,.006,.0055,.0008,False) for s in'LR']
if N=='ines':
    seam(mr,8,.0075,.0085,.0009,True);holes.clear()
if N=='abadesa':# hilos rotos que cuelgan de los labios
    x=V[mr];x0,x1=x[:,0].min(),x[:,0].max()
    for k in range(6):
        u=x0+(x1-x0)*(k+.5)/6;
        for sg,w in((1,0),(-1,1)):
            a=ray(u,L['bocaz']+sg*.010)
            if a is None:continue
            holes.append(a);l=rg.uniform(.008,.035);tube([a+np.array([.002*np.sin(t*5+k),-.0022-.0015*np.sin(t*3),-l*t]) for t in np.linspace(0,1,7)],.0008,w)
if TV:
    o=mesh('hilos',TV,TF,thr);w=np.zeros((len(TV),len(names)));t=np.array(TW,float);w[:,ix['boca']]=t;w[:,ix['cabeza']]=1-t;weights(o,w)
# ---- textura
uvl=np.array([UV[x] for i in FS for x in FT[i]]);
sub=skin.modifiers.new('s','SUBSURF');sub.levels=1;sub.uv_smooth='PRESERVE_BOUNDARIES'
ev=skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();ev.calc_loop_triangles();nl=len(ev.loops);lv=np.zeros(nl,int);ev.loops.foreach_get('vertex_index',lv);co=np.zeros(len(ev.vertices)*3,'f4');ev.vertices.foreach_get('co',co);co=co.reshape(-1,3);u=np.zeros(nl*2,'f4');ev.uv_layers[0].data.foreach_get('uv',u);u=u.reshape(-1,2);tr=np.zeros(len(ev.loop_triangles)*3,int);ev.loop_triangles.foreach_get('loops',tr);tr=tr.reshape(-1,3)
# descarta mitad derecha en islas compartidas
ct=co[lv[tr]].mean(1);shared=(u[tr][:,:,0].mean(1)>.535)&((u[tr][:,:,1].mean(1)<.665)|((u[tr][:,:,1].mean(1)>.88)&(u[tr][:,:,0].mean(1)>.69)));tr=tr[~(shared&(ct[:,0]<0))]
P,K=piel.raster(u,co[lv],tr,TX)
yy,xx=np.mgrid[0:TX,0:TX]/TX;part=np.where(xx<.535,0,np.where(yy<.665,1,np.where((yy>.88)&(xx<.685),2,np.where(yy>.895,3,0))))
print('raster',round(time.time()-t0,1));col,H,Ro=piel.paint(N,P,K,L,holes,part);print('pintado',round(time.time()-t0,1))
iC=image(N+'_c',col);iN=image(N+'_n',piel.normal(H,P,K));iR=image(N+'_r',Ro)
ms=mat('piel',img=iC,nor=iN,rou=iR);skin.data.materials.append(ms)
# ---- ojos
if N!='escucha':
    n=256;yy,xx=np.mgrid[0:n,0:n];r=np.hypot(xx-n/2+.5,yy-n/2+.5)/(n/2);an=np.arctan2(yy-n/2,xx-n/2);nz=np.random.default_rng(1)
    st=np.interp((an+np.pi)/6.2832*180,np.arange(181),nz.random(181));ir=.40;w=np.array({'ines':(.80,.74,.70),'dolorosa':(.86,.83,.76),'abadesa':(.58,.52,.40)}[N]);ic=np.array({'ines':(.20,.11,.05),'dolorosa':(.10,.055,.03),'abadesa':(.50,.52,.50)}[N])
    ei=np.ones((n,n,3))*w;ei*=(1-.25*np.clip(r-.45,0,1))[...,None];v=np.clip(np.sin(an*17+6*np.sin(r*7+an*3))-.93,0,1)*14*np.clip((r-.45)*2.2,0,1);ei=ei*(1-.7*v[...,None])+np.array([.55,.10,.08])*.7*v[...,None]
    I=1-piel.sm(ir-.02,ir+.02,r);ii=ic*(.55+.9*st)[...,None]*(1.25-.9*(r/ir)[...,None]**3);ei=ei*(1-I[...,None])+ii*I[...,None];pu={'ines':.17,'dolorosa':.13,'abadesa':.05}[N];p_=1-piel.sm(pu-.02,pu+.02,r);ei=ei*(1-p_[...,None])+.006*p_[...,None]*(1 if N!='abadesa' else 60)
    me=mat('ojo',r=.07,img=image(N+'_ojo',ei))
    for s in'LR':
        v=[];f=[];uv=[];a,b=20,28;c=eyc[s]+(np.array([0,.0012,0]))
        for i in range(a+1):
            t=np.pi*i/a
            for j in range(b+1):
                g=j/b*6.2832;d=np.array([np.sin(t)*np.cos(g),-np.cos(t),np.sin(t)*np.sin(g)]);bul=1+.05*np.exp(-(t/.36)**4);v.append(c+d*er*.985*bul);uv.append([.5+.5*min(1,t/1.35)*np.cos(g),.5+.5*min(1,t/1.35)*np.sin(g)])
        for i in range(a//2+4):
            for j in range(b):f.append([i*(b+1)+j,(i+1)*(b+1)+j,(i+1)*(b+1)+j+1,i*(b+1)+j+1])
        o=mesh('ojo'+s,v,f,me,[uv[k] for q in f for k in q]);hd['ojo'+s]=c;par['ojo'+s]='cabeza';g=o.vertex_groups.new(name='ojo'+s);g.add(list(range(len(v))),1,'REPLACE')
# ---- dientes
if N!='escucha':
    tm=mat('dientes',{'ines':(.72,.66,.56),'dolorosa':(.8,.76,.66),'abadesa':(.30,.22,.11)}[N],.35);v=[];f=[];wj=[]
    for g,sg in(('helper-upper-teeth',-1),('helper-lower-teeth',1)):
        t=V[helper(g)];hw=np.ptp(t[:,0])/2*.88;fy=t[:,1].min()+.003;dp=np.ptp(t[:,1])*.75;z=(t[:,2].max()-.003 if sg<0 else t[:,2].min()+.003);n=12
        for k in range(n):
            a=(k+.5)/n*np.pi;c=np.array([-hw*np.cos(a),fy+dp*(1-np.sin(a)**.8),z]);nx=np.array([-np.cos(a)*.9,-np.sin(a),0]);nx/=np.linalg.norm(nx);tx=np.array([nx[1],-nx[0],0]);ce=abs(k-5.5)
            wd=(.0042 if ce<1 else .0033 if ce<2 else .0036)*(1 if sg<0 else .82);l=.0105 if sg<0 else .0095
            if N=='abadesa':l*=rg.uniform(1.2,2.1);wd*=.85;c=c+nx*rg.uniform(-.001,.002);
            if N=='abadesa' and rg.random()<.12:continue
            b=len(v);tl=rg.uniform(-.25,.25) if N=='abadesa' else rg.uniform(-.03,.03)
            for h,q in((0,.75),(.35,1),(.75,1.02),(.96,.8 if N!='abadesa' else .35),(1,.5 if N!='abadesa' else .1)):
                for j in range(8):e_=j/8*6.283;v.append(c+tx*(wd*q*np.cos(e_)+tl*l*h)+nx*(.0024*q*np.sin(e_))+np.array([0,0,sg*l*h]));wj.append(sg)
            for i in range(4):
                for j in range(8):f.append([b+i*8+j,b+i*8+(j+1)%8,b+(i+1)*8+(j+1)%8,b+(i+1)*8+j])
            f.append([b+32+j for j in range(8)])
    o=mesh('dientes',v,f,tm);w=np.zeros((len(v),len(names)));q=np.array(wj)>0;w[q,ix['boca']]=1;w[~q,ix['cabeza']]=1;weights(o,w)
# ---- pestañas y cejas, pelo a pelo
v=[];f=[];wv=[]
def hair(p,d,l,r,cv,seg=4):
    b=len(v);d=d/np.linalg.norm(d);sd=np.cross(d,[0,1,0]);sd/=np.linalg.norm(sd)+1e-9
    for i in range(seg+1):t=i/seg;c=p+d*l*t+cv*l*t*t;v.append(c-sd*r*(1-t*.9));v.append(c+sd*r*(1-t*.9))
    for i in range(seg):f.append([b+2*i,b+2*i+1,b+2*i+3,b+2*i+2])
if N in('ines','dolorosa'):
    for s,k in(('L',1),('R',-1)):
        R_=V[er_[s]];c=R_.mean(0);o_=R_[np.argsort(np.arctan2(R_[:,2]-c[2],R_[:,0]-c[0]))]
        for up_,n in((1,95),(-1,45)):
            for _ in range(n):
                t=rg.uniform(.06,.94);x=R_[:,0].min()+np.ptp(R_[:,0])*t;cand=R_[(R_[:,2]-np.interp(R_[:,0],[R_[:,0].min(),R_[:,0].max()],[R_[np.argmin(R_[:,0]),2],R_[np.argmax(R_[:,0]),2]]))*up_>=-1e-5]
                cand=cand[np.argsort(cand[:,0])];p=np.array([x,np.interp(x,cand[:,0],cand[:,1])-.0006,np.interp(x,cand[:,0],cand[:,2])]);u_=(x-c[0])/np.ptp(R_[:,0])*2
                hair(p,np.array([u_*.55,-1,up_*.25+rg.uniform(-.1,.1)]),(.0068 if up_>0 else .0038)*rg.uniform(.75,1.1),.00022,np.array([u_*.2,0,up_*.45]))
for s,k in(('L',1),('R',-1)):
    n={'ines':620,'dolorosa':520,'escucha':45,'abadesa':25}[N]
    for _ in range(n):
        t=rg.random();e=L['e'];x=k*e*(.42+1.25*t);z=L['eyez']+e*(.53+.17*np.sin(min(1,t*1.25)*np.pi*.62)-.30*max(0,t-.6)+rg.uniform(-.11,.11)*(1.1-t))+({'dolorosa':.05,'ines':.02}.get(N,-.05))*e;p=ray(x,z)
        if p is None:continue
        hair(p+[0,-.0002,0],np.array([k*(.35+t),-.28,.9-1.25*t+rg.uniform(-.2,.2)]),.0072*rg.uniform(.7,1.2)*(1 if n>60 else 1.1),.00015,np.array([k*.25,.12,-.3]))
if v:
    hm=mat('pelo',{'ines':(.045,.025,.015),'dolorosa':(.03,.018,.012),'escucha':(.45,.43,.4),'abadesa':(1,1,1)}[N],.6);o=mesh('pelo',v,f,hm);g=o.vertex_groups.new(name='cabeza');g.add(list(range(len(v))),1,'REPLACE')
# ---- cuerpo completo para la simulación de tela
bf=gs['body'];bu=np.unique([x for i in bf for x in F[i]]);bp={x:i for i,x in enumerate(bu)};bo=mesh('cuerpo',V[bu],[[bp[x] for x in F[i]] for i in bf]);weights(bo,W[bu]);bo.hide_render=True
json.dump({'hd':{k:list(map(float,x)) for k,x in hd.items()},'par':par,'tip':{k:list(map(float,x)) for k,x in tip.items()},'L':{k:float(x) for k,x in L.items() if not isinstance(x,list)},'er':float(er)},open(OUT+N+'.json','w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT+N+'_cuerpo.blend');print(N,'tris piel',len(skin.data.polygons)*2,'t',round(time.time()-t0,1))
