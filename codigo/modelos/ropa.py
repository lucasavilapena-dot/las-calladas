# Hábitos con simulación de tela real
import sys;sys.path.insert(0,'./src')
import bpy,numpy as np,json,time,mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
N=sys.argv[1];OUT='./out/';t0=time.time();bpy.ops.wm.open_mainfile(filepath=OUT+N+'_cuerpo.blend');sc=bpy.context.scene
J=json.load(open(OUT+N+'.json'));hd={k:np.array(v) for k,v in J['hd'].items()};L=J['L'];e=L['e'];ez=L['eyez'];O=bpy.data.objects;body=O['cuerpo'];sc.gravity=(0,0,-9.81);sc.frame_start=1
co=np.array([v.co for v in body.data.vertices]);names=[g.name for g in body.vertex_groups];W=np.zeros((len(co),len(names)))
for v in body.data.vertices:
    for g in v.groups:W[v.index,g.group]=g.weight
W/=W.sum(1,keepdims=True)+1e-9;ix={n:i for i,n in enumerate(names)};rg=np.random.default_rng(3)
def mat(n,c,r=.9,met=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=met;return m
def grid(n,P,wrap,m,pin=None):
    """P: (filas, columnas, 3)"""
    a,b=P.shape[:2];v=P.reshape(-1,3).tolist();f=[[i*b+j,i*b+(j+1)%b,(i+1)*b+(j+1)%b,(i+1)*b+j] for i in range(a-1) for j in range(b if wrap else b-1)]
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);uv=me.uv_layers.new(name='UVMap');du=np.linalg.norm(np.diff(P,axis=1),axis=2).mean()*b*4;dv=np.linalg.norm(np.diff(P,axis=0),axis=2).mean()*a*4
    uu=[c for i in range(a-1) for j in range(b if wrap else b-1) for c in((j/b*round(du),i/a*dv),((j+1)/b*round(du),i/a*dv),((j+1)/b*round(du),(i+1)/a*dv),(j/b*round(du),(i+1)/a*dv))]
    uv.data.foreach_set('uv',np.array(uu,'f4').ravel());me.polygons.foreach_set('use_smooth',[True]*len(f));me.materials.append(m);o=O.new(n,me);sc.collection.objects.link(o)
    if pin is not None:
        g=o.vertex_groups.new(name='pin')
        for k,x in enumerate(pin.ravel()):
            if x>0:g.add([k],float(x),'REPLACE')
    return o
def collider(o,th=.006):
    c=o.modifiers.new('col','COLLISION');o.collision.thickness_outer=th;o.collision.cloth_friction=12;return c
def sim(o,fr,mass=.35,bend=.6,q=6,self_=False,shrink=0,pres=0,air=1.,dist=.006):
    m=o.modifiers.new('cl','CLOTH');s=m.settings;s.quality=q;s.mass=mass;s.tension_stiffness=s.compression_stiffness=18;s.shear_stiffness=6;s.bending_stiffness=bend;s.air_damping=air;s.shrink_min=shrink
    if 'pin' in o.vertex_groups:s.vertex_group_mass='pin';s.pin_stiffness=1
    c=m.collision_settings;c.collision_quality=3;c.distance_min=dist;c.use_self_collision=self_;c.self_distance_min=.004;m.point_cache.frame_start=1;m.point_cache.frame_end=fr
    for f in range(1,fr+1):sc.frame_set(f);bpy.context.view_layer.update()
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());P=np.array([v.co for v in ev.data.vertices]);o.modifiers.remove(m);o.data.vertices.foreach_set('co',P.astype('f4').ravel());o.data.update();sc.frame_set(1);print(o.name,len(P),'z',P[:,2].min().round(2),P[:,2].max().round(2),round(time.time()-t0,1));return P
s_velada=open('./src/velada.py').read()
ang=lambda n:np.arange(n)/n*2*np.pi
def ring(z,armless=True):
    """radio del cuerpo por dirección a la altura z, sin brazos"""
    arm=sum(W[:,i] for n,i in ix.items() if n[:4] in('braz','ante','mano') or n[0]=='d');k=(abs(co[:,2]-z)<.035)&(arm<.35);p=co[k];return p
bv=lambda ob:BVHTree.FromPolygons([v.co for v in ob.data.vertices],[list(p.vertices) for p in ob.data.polygons])
zs=hd['clavL'][2];col={'escucha':(.020,.016,.014),'abadesa':(.012,.011,.012),'ines':(.42,.38,.31),'dolorosa':(.012,.010,.016)}[N];blanco={'escucha':(.40,.35,.26),'abadesa':(.30,.25,.18),'ines':(.62,.58,.50),'dolorosa':(.66,.60,.50)}[N]
mh_=mat('habito',col,.95);mt=mat('toca',blanco,.9);mv=mat('velo',{'ines':(.60,.56,.48)}.get(N,(.014,.012,.012)),.92)
# el suelo y el cuerpo empujan la tela
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,0));flo=bpy.context.object;collider(flo,.004)
body.hide_render=True;collider(body,.006)
def tunic(nz_=70,na=128,hem=.44,fold=11,ztop=None):
    ztop=ztop or zs-.015;P=np.zeros((nz_,na,3));pin=np.zeros((nz_,na));a=ang(na)
    for i in range(nz_):
        t=i/(nz_-1);z=ztop+(.012-ztop)*t;p=ring(z);p=p[abs(p[:,0])<.165] if len(p) else p;c=np.array([0,(p[:,1].min()+p[:,1].max())/2]) if len(p) else np.array([0,0]);d=np.stack([np.sin(a),-np.cos(a)],1);q=p[:,:2]-c
        s=(q@d.T).max(0) if len(p) else np.full(na,.12);s=np.maximum(s,.05);top=np.clip((t-.0)/.10,0,1);r=(s+.012)*(1-0)+0*top;hemr=.12+(hem-.12)*max(0,t-.12)**.9;r=np.maximum(r,hemr)+(.026*t+.004)*np.sin(a*fold+2*np.sin(a*2)+t)+.012*t*np.sin(a*(fold*2+3))
        P[i,:,:2]=c+d*r[:,None];P[i,:,2]=z
        if t<.06:pin[i]=1
    k=int(nz_*.36);return grid('tunica',P,True,mh_,pin)
def sleeve(s,na=40,nl=34,wide=.115):
    A=hd['brazo'+s];B=hd['ante'+s];C=hd['mano'+s];pts=[];
    for i in range(nl):
        t=i/(nl-1);q=t*2;x=A+(B-A)*min(1,q) if q<=1 else B+(C-B)*(q-1)*.93;pts.append(x)
    pts=np.array(pts);dr=np.gradient(pts,axis=0);dr=np.array([dr[max(0,i-3):i+4].mean(0) for i in range(nl)]);dr/=np.linalg.norm(dr,axis=1,keepdims=True);P=np.zeros((nl,na,3));pin=np.zeros((nl,na));a=ang(na)
    for i in range(nl):
        t=i/(nl-1);u=np.cross(dr[i],[0,0,1]);u/=np.linalg.norm(u);w=np.cross(u,dr[i]);r=(.066+(wide-.066)*t**1.3)*(1+.06*np.sin(a*7+t*9)*t);dn=-.030*t**1.2
        P[i]=pts[i]+np.outer(np.cos(a)*r,u)+np.outer(np.sin(a)*r,w)+np.array([0,0,dn]);pin[i]=1 if t<.10 else 0
    if s=='R':P=P[:,::-1]
    return grid('manga'+s,P,True,mh_,pin)
objs=[]
if len(sys.argv)>2:# imagen tapada con un paño morado (Semana Santa)
    exec(s_velada)
if N!='dolorosa':
    tu=tunic(hem={'escucha':.40,'abadesa':.42,'ines':.38}[N]);sim(tu,34,bend=.5);objs.append(tu)
    for s in'LR':o=sleeve(s,wide={'escucha':.10,'abadesa':.12,'ines':.095}[N]);sim(o,26,bend=.35);objs.append(o)
    collider(tu,.005);[collider(o,.004) for o in objs[1:]]
# ---- toca: cáscara ajustada alrededor de la cara, cuello y hombros
hz=co[(W[:,ix['cabeza']]>.6)][:,2].max();yc=hd['cabeza'][1]-.018;fy=L['frente']
def coif(off=.010,it=26):
    """toca ajustada: la cabeza y el cuello sin la cara, separados de la piel, alisados y con arrugas"""
    me=body.data;cz=ez-.022;top=(ez+(1.55 if N!='abadesa' else 1.75)*e)-cz;bot=cz-(L['barbz']+.004);F=[]
    for p in me.polygons:
        c=np.array(p.center);
        if c[2]<zs-.035 or W[list(p.vertices)][:,arm_].sum(1).mean()>.30:continue
        F.append(list(p.vertices))
    use=sorted({v for f in F for v in f});mp={v:i for i,v in enumerate(use)};P=co[use].copy();F=[[mp[v] for v in f] for f in F]
    ed=np.array(sorted({tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in F for i in range(len(f))}));dg=np.bincount(ed.ravel(),minlength=len(P))[:,None]
    nb=lambda X:(lambda s:(np.add.at(s,ed[:,0],X[ed[:,1]]),np.add.at(s,ed[:,1],X[ed[:,0]]),s/dg)[2])(np.zeros_like(X))
    # fuera interiores: boca y cuencas quedan dentro del óvalo de la cara y se borran
    base=P.copy()
    for _ in range(it):P=.3*P+.7*nb(P)
    me2=bpy.data.meshes.new('toca');me2.from_pydata(P.tolist(),[],F);me2.update();n=np.array([v.normal for v in me2.vertices]);bt=bv(body)
    ax=np.array([0,yc,0]);out=P-ax;out[:,2]=0;hd_=P[:,2]>cz+.02;out[hd_,2]=(P[hd_,2]-cz-.02);out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9
    for i in range(len(P)):# por fuera de la piel
        h=bt.ray_cast(Vector(P[i]+out[i]*.25),Vector(-out[i]),.40)
        if h[0]:
            q=np.array(h[0]);k=(q-P[i])@out[i];P[i]=P[i]+out[i]*max(0,k+off)
    for _ in range(5):P=.5*P+.5*nb(P)
    w=np.clip((cz-.03-P[:,2])/.05,0,1)*np.clip((P[:,1]*-1+yc+.06)/.06,0,1);P+=out*(w*(.004*np.sin(P[:,2]*260+9*P[:,0]+3*np.sin(P[:,0]*30))+.004))[:,None]
    sx=P[:,0]/.0615;sz=(P[:,2]-cz)/np.where(P[:,2]>cz,top,bot);face=(sx**2+abs(sz)**2.3<1)&(P[:,1]<yc+.02)
    F=[f for f in F if not all(face[v] for v in f)]
    # borde limpio: lleva los vértices del contorno al óvalo
    cnt={}
    for f in F:
        for i in range(4):k=tuple(sorted((f[i],f[(i+1)%4])));cnt[k]=cnt.get(k,0)+1
    rim={v for k,m in cnt.items() if m==1 for v in k if P[v,2]>L['barbz']-.05 and P[v,1]<yc+.02}
    for v in rim:
        r=(sx[v]**2+abs(sz[v])**2.3)**.5;k=1/max(r,.2)**.92;x=P[v,0]*k;z=cz+(P[v,2]-cz)*k;h=bt.ray_cast(Vector((x,-1,z)),Vector((0,1,0)));P[v]=[x,(h[0].y if h[0] else P[v,1])-.0045,z]
    rl=np.array(sorted(rim,key=lambda v:np.arctan2(P[v,0],P[v,2]-cz)))
    for _ in range(6):P[rl]=.4*P[rl]+.3*(np.roll(P[rl],1,0)+np.roll(P[rl],-1,0))
    us=sorted({v for f in F for v in f});m2={v:i for i,v in enumerate(us)};bpy.data.meshes.remove(me2);me3=bpy.data.meshes.new('toca');me3.from_pydata(P[us].tolist(),[],[[m2[v] for v in f] for f in F]);uv=me3.uv_layers.new(name='UVMap')
    for l in me3.loops:p=me3.vertices[l.vertex_index].co;uv.data[l.index].uv=(np.arctan2(p.x,-(p.y-yc))*.4,p.z*4)
    me3.polygons.foreach_set('use_smooth',[True]*len(me3.polygons));me3.materials.append(mt);o=O.new('toca',me3);sc.collection.objects.link(o)
    s=o.modifiers.new('g','SOLIDIFY');s.thickness=.006;s.offset=-1;s.use_rim_only=True
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=bpy.data.meshes.new_from_object(ev);o.modifiers.clear();o.data=m;print('toca',len(m.vertices));return o
arm_=[i for n,i in ix.items() if n[:4] in('braz','ante','mano') or n[0]=='d']
to=coif();objs.append(to)
# ---- esclavina: capa corta sobre los hombros que tapa las costuras
def merged(L_):
    V_=[];F_=[]
    for o in L_:
        b=len(V_);V_+=[v.co.copy() for v in o.data.vertices];fa=[j for n,j in ix.items() if n[:4] in('ante','mano') or n[0]=='d']
        for p in o.data.polygons:
            if o==body and W[list(p.vertices)][:,fa].sum(1).mean()>.25:continue
            if o.name[:5]=='manga' and p.center.y<-.115:continue
            F_.append([i+b for i in p.vertices])
    return BVHTree.FromPolygons(V_,F_)
from scipy.ndimage import gaussian_filter
def caida(nm,m,under,c,z0,r0,largo,na=132,nr=44,off=.007,sector=np.pi,flare=0.,folds=13,amp=.016,sg=(1.6,3.),seed=0,dz=.004,hem=0.,uvk=4):
    """paño que cae: el radio nunca mengua al bajar; largo(a)=longitud de tela por dirección (0=frente)"""
    bt=merged(under);A_=np.linspace(-sector,sector,na,endpoint=sector<3.1);wrap=sector>=3.1;nzz=int((z0-.004)/dz);H=np.zeros((nzz,na));D=np.stack([np.sin(A_),-np.cos(A_)*.94],1)
    for i in range(nzz):
        z=z0-i*dz
        for j in range(na):
            o_=Vector((c[0]+D[j,0]*.95,c[1]+D[j,1]*.95,z));h=bt.ray_cast(o_,Vector((-D[j,0],-D[j,1],0)),.95);H[i,j]=.95-h[3]/np.linalg.norm(D[j]) if h[0] else 0
    i0=int(np.argmax(H.max(1)>0)) if nm in('velo','manto') else 0;H=H[i0:];z0-=i0*dz-off;nzz-=i0;R=np.zeros_like(H);pv=np.full(na,r0)
    for i in range(nzz):pv=np.maximum(pv+flare*dz*np.clip((i*dz-.12)/.2,0,1),H[i]+off);R[i]=pv
    R=np.maximum(gaussian_filter(R,sg,mode=['nearest','wrap' if wrap else 'nearest']),H+off*.95);G=np.maximum(R-H,0)*(H>0)+.05*(H==0)
    P=np.zeros((nr,na,3));rn=np.random.default_rng(seed);ph=rn.uniform(0,6,4);cap=nm in('velo','manto')
    for j in range(na):
        r=np.r_[0 if cap else r0,R[:,j]];z=np.r_[z0,z0-np.arange(nzz)*dz];
        s_=np.r_[0,np.cumsum(np.hypot(np.diff(r),np.diff(z)))];T_=np.linspace(0,1,nr)**1.05*min(largo(A_[j])+.0,s_[-1]);rr=np.interp(T_,s_,r);zz=np.interp(T_,s_,z);g=np.interp(T_,s_,np.r_[0,G[:,j]])
        k=np.clip((T_-.10)/.35,0,1)**1.1;w=A_[j]+.10*np.sin(A_[j]*3+ph[0]+T_*2)+.05*np.sin(A_[j]*7+ph[1]);f=(.5+.5*np.sin(w*folds+ph[2]+.8*np.sin(T_*5+ph[3])));f2=.5+.5*np.sin(w*folds*2.3+ph[1]);d=amp*k*(f**1.6+.35*f2*f)*np.clip(.45+g/.05,0,1.7)
        rr=rr+d;P[:,j,0]=c[0]+D[j,0]*rr;P[:,j,1]=c[1]+D[j,1]*rr;P[:,j,2]=np.maximum(zz+hem*k*np.sin(A_[j]*5+ph[0]),.006+.004*f)
    if cap:
        ds=np.cumsum(np.r_[np.zeros((1,na)),np.linalg.norm(np.diff(P,axis=0),axis=2)],0);P[...,2]+=.014*np.clip(1-(ds/.085)**2,0,1)
    print(nm,round(time.time()-t0,1));return grid(nm,P,wrap,m)
nc=[0,hd['cuello'][1]-.012];sobre=[o for o in objs]
if N!='dolorosa':# escapulario simulado sobre la túnica
    n=54;m_=17;A=np.zeros((n,m_,3));pn=np.zeros((n,m_));w=.105;zt=zs-.03;tv=np.array([v.co for v in tu.data.vertices])
    for i in range(n):
        t=i/(n-1);z=zt-(zt-.10)*t
        for j in range(m_):
            x=(j/(m_-1)-.5)*2*w*(1+.35*t);k=(abs(tv[:,2]-z)<.03)&(abs(tv[:,0]-x)<.03)&(tv[:,1]<0);A[i,j]=[x,(tv[k,1].min() if k.any() else A[i-1,j,1])-.012,z];pn[i,j]=1 if i<2 else 0
    o=grid('escapulario',A,False,mat('escap',{'ines':(.36,.32,.26)}.get(N,(.030,.022,.018)),.95),pn);body.modifiers.clear();sim(o,18,bend=.6,mass=.35,q=5);objs.append(o)
    ca=caida('esclavina',mt,[body]+objs,nc,hd['cuello'][2]+.030,.060,lambda a:.345+.02*np.cos(a),folds=11,amp=.013,nr=40,off=.011,seed=2);objs.append(ca)
    lv={'escucha':.80,'abadesa':1.12,'ines':.66}[N]
    fr=lambda a:abs(a)
    # el velo se mide desde la coronilla; por delante solo llega al nacimiento de la toca
    objs.append(caida('velo',mv,[body]+objs,[0,yc+.012],hz+.022,.02,lambda a:.105+(lv-.105)*np.clip((abs(a)-1.02)/.16,0,1)**.8,na=132,nr=60,off=.015,folds=12,amp=.020,sg=(2.2,2.2),seed=4,hem=.012))
gold=mat('oro',(.83,.55,.18),.28,1)
def prim(nm,v,f,bone,m=gold,smo=False):
    me=bpy.data.meshes.new(nm);me.from_pydata([list(map(float,p)) for p in v],[],f);me.materials.append(m);o=O.new(nm,me);sc.collection.objects.link(o);g=o.vertex_groups.new(name=bone);g.add(list(range(len(v))),1,'REPLACE');me.polygons.foreach_set('use_smooth',[smo]*len(f));return o
if N=='dolorosa':exec(open('./src/dolorosa.py').read())
def torno(c,prof,n=20):
    v=[c+np.array([r_*np.sin(k/n*6.2832),-r_*np.cos(k/n*6.2832),z_]) for r_,z_ in prof for k in range(n)];return v,[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(len(prof)-1) for k in range(n)]
def soga(pts,r_,n=6):
    v=[];f=[];pts=np.array(pts);N_=len(pts)
    for i in range(N_):
        d=pts[(i+1)%N_]-pts[i-1];d/=np.linalg.norm(d)+1e-9;a_=np.cross(d,[0,1,.2]);a_/=np.linalg.norm(a_)+1e-9;b_=np.cross(d,a_)
        for k in range(n):t=k/n*6.2832;v.append(pts[i]+r_*(1+.18*np.sin(i*1.6+t))*(a_*np.cos(t)+b_*np.sin(t)))
    for i in range(N_-1):
        for k in range(n):f.append([i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k])
    return v,f
if N in('escucha','abadesa'):
    ev_=np.array([x.co for x in O['esclavina'].data.vertices]);fr_=lambda x,z:(lambda k:ev_[k,1].min() if k.any() else -.2)((abs(ev_[:,0]-x)<.025)&(abs(ev_[:,2]-z)<.025)&(ev_[:,1]<0))
    z0=hd['cuello'][2]-.005;zb=zs-(.10 if N=='escucha' else .13);pts=[]
    for t in np.linspace(-1,1,41):x=.095*np.sin(t*np.pi/2)*(1 if abs(t)<.99 else 1);z=zb+(z0-zb)*abs(t)**1.35;pts.append([x*abs(t)**.55,fr_(x*abs(t)**.55,z)-.004,z])
    v,f=soga(pts,.0026 if N=='escucha' else .0034);prim('cordon',v,f,'pecho',mat('cuerda',(.10,.065,.035) if N=='escucha' else (.05,.05,.05),.8),True)
    c=np.array([0,fr_(0,zb-.02)-.020,zb-.052])
    if N=='escucha':
        v,f=torno(c,[(.001,.046),(.007,.045),(.008,.040),(.013,.036),(.016,.024),(.018,.010),(.024,.0),(.022,-.001),(.015,.012),(.010,.03)]);prim('campanilla',v,f,'pecho',mat('laton',(.45,.30,.10),.38,1),True)
    else:# cruz pectoral de hierro y la llave del campanario
        v=[];f=[]
        def bx(p,h):
            b=len(v);v.extend([p+np.array(h)*[i,j,k] for i in(-1,1) for j in(-1,1) for k in(-1,1)]);f.extend([[b+q for q in t] for t in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))])
        bx(c+[-.022,0,.0],(.0055,.004,.052));bx(c+[-.022,0,.018],(.028,.004,.0055));
        prim('cruz',v,f,'pecho',mat('hierro',(.10,.09,.085),.5,1));v=[];f=[];k0=c+[.030,-.002,.012];q=[k0+np.array([.013*np.sin(t),0,.015*np.cos(t)+.012]) for t in np.linspace(0,6.2832,21)];a1,b1=soga(q,.0028);v+=a1;f+=b1;bx(k0+[0,0,-.036],(.0032,.0032,.034));bx(k0+[.009,0,-.064],(.009,.002,.0035));bx(k0+[.007,0,-.054],(.007,.002,.0028))
        prim('llave',v,f,'pecho',mat('laton',(.55,.38,.14),.32,1))
# ---- jirones en el bajo
if N in('escucha','abadesa'):
    import bmesh
    for o in objs:
        if o.name in('tunica','velo','escapulario','mangaL','mangaR'):
            b=bmesh.new();b.from_mesh(o.data);kill=[];z0=min(v.co.z for v in b.verts)
            for f in b.faces:
                c=f.calc_center_median()
                if o.name[:5]=='manga':d=.0;lim=.09;h=(np.array(c)-hd['mano'+o.name[-1]]);d=np.linalg.norm(h)
                else:d=c.z-z0;lim=.16 if N=='abadesa' else .10
                n=.5+.5*np.sin(c.x*61+np.sin(c.y*47)*2)*np.sin(c.y*53+1+c.x*20)
                if o.name[:5]!='manga' and d<lim*n**3:kill.append(f)
            bmesh.ops.delete(b,geom=kill,context='FACES');b.to_mesh(o.data);b.free()
# ---- pesos: del cuerpo más cercano, suavizados
arm=[i for n,i in ix.items() if n[:4] in('braz','ante','mano') or n[0]=='d'];leg=[i for n,i in ix.items() if n[:5] in('muslo','piern') or n[:3]=='pie']
W2=W.copy()
for i,n in enumerate(names):
    if n[0]=='d' and n[1].isdigit():W2[:,ix['mano'+n[-1]]]+=W2[:,i];W2[:,i]=0
    if n=='boca':W2[:,ix['cabeza']]+=W2[:,i];W2[:,i]=0
for o in objs:
    p=np.array([v.co for v in o.data.vertices]);nm=o.name;Q=W2.copy();ok=np.ones(len(co),bool)
    if nm in('tunica','escapulario','manto'):ok=W2[:,arm].sum(1)<.3
    if nm[:5]=='manga':ok=(W2[:,ix['brazo'+nm[-1]]]+W2[:,ix['ante'+nm[-1]]]+W2[:,ix['mano'+nm[-1]]])>.5
    if nm in('toca','velo','esclavina'):ok=(W2[:,arm].sum(1)<.6)&(W2[:,leg].sum(1)<.01)
    d,k=cKDTree(co[ok]).query(p,k=12);w=1/(d+.012)**2;w/=w.sum(1,keepdims=True);w=(Q[ok][k]*w[...,None]).sum(1)
    if nm[:5]=='manga':
        w[:,[ix['mano'+nm[-1]]]]*=.35
    if nm in('velo','manto'):
        h=np.clip((zs+.06-p[:,2])/.22,0,1);hk=np.zeros_like(w);hk[:,ix['cabeza']]=1;bk=np.zeros_like(w);bk[:,ix['pecho']]=1;w=(1-h)[:,None]*hk+h[:,None]*bk
    if nm in('tunica','escapulario'):# la falda sigue a las piernas pero sin partirse
        lg=w[:,leg].copy();z=p[:,2];z1=hd['musloL'][2];t=np.clip((z1-z)/(z1*.95),0,1);side=1/(1+np.exp(-p[:,0]/.045));w[:,leg]=0;rem=1-w.sum(1);a=t*.75
        w[:,ix['cadera']]+=rem*(1-a);kn=np.clip((hd['piernaL'][2]+.12-z)/.24,0,1)
        for s,sd in(('L',side),('R',1-side)):w[:,ix['muslo'+s]]+=rem*a*sd*(1-kn);w[:,ix['pierna'+s]]+=rem*a*sd*kn
    # suavizado por vecindad
    ed=np.array([list(x.vertices) for x in o.data.edges]);dg=np.bincount(ed.ravel(),minlength=len(p))[:,None]
    for _ in range(6):
        s=np.zeros_like(w);np.add.at(s,ed[:,0],w[ed[:,1]]);np.add.at(s,ed[:,1],w[ed[:,0]]);w=.4*w+.6*s/np.maximum(dg,1)
    w[w<.02]=0;w/=w.sum(1,keepdims=True)
    for g in list(o.vertex_groups):o.vertex_groups.remove(g)
    for j,n in enumerate(names):
        k=np.nonzero(w[:,j])[0]
        if len(k):
            g=o.vertex_groups.new(name=n)
            for v in k:g.add([int(v)],float(w[v,j]),'REPLACE')
for o in objs+[body]:
    for m in list(o.modifiers):
        if m.type=='COLLISION':o.modifiers.remove(m)
O.remove(flo);json.dump([o.name for o in objs],open(OUT+N+'_telas.json','w'))
bpy.ops.wm.save_as_mainfile(filepath=OUT+N+'_ropa.blend');print('fin',round(time.time()-t0,1))
