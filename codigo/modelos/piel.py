# Escultura y pintura procedural de la piel
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
from scipy.spatial import cKDTree
_g=np.random.default_rng(11).random((64,64,64)).astype('f4')
def vn(P,f,s=0):
    q=P*f+s*17.31;i=np.floor(q);r=q-i;r=r*r*(3-2*r)
    return map_coordinates(_g,(i+r).T%64,order=1,mode='grid-wrap')
def fbm(P,f,o=4,s=0):
    a=.5;v=0;t=0
    for k in range(o):v=v+a*vn(P,f*2**k,s+k);t+=a;a*=.5
    return v/t
def ridge(P,f,s=0):return 1-abs(2*vn(P,f,s)-1)
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def raster(uv,pos,tris,N):
    """posición 3D de cada píxel de la textura"""
    M=np.zeros((N,N,3),'f4');K=np.zeros((N,N),bool)
    for t in tris:
        a=uv[t]*N-.5;lo=np.floor(a.min(0)-1).astype(int);hi=np.ceil(a.max(0)+1).astype(int);lo=np.maximum(lo,0);hi=np.minimum(hi,N-1)
        if (hi<lo).any():continue
        x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));d=(a[1,0]-a[0,0])*(a[2,1]-a[0,1])-(a[2,0]-a[0,0])*(a[1,1]-a[0,1])
        if abs(d)<1e-9:continue
        u=((x-a[0,0])*(a[2,1]-a[0,1])-(a[2,0]-a[0,0])*(y-a[0,1]))/d;v=((a[1,0]-a[0,0])*(y-a[0,1])-(x-a[0,0])*(a[1,1]-a[0,1]))/d
        k=(u>=-.02)&(v>=-.02)&(u+v<=1.02);w=1-u-v
        M[y[k],x[k]]=(w[...,None]*pos[t[0]]+u[...,None]*pos[t[1]]+v[...,None]*pos[t[2]])[k];K[y[k],x[k]]=True
    return M,K
def seg(q,pts):
    """distancia 2D a una polilínea"""
    d=np.full(len(q),9e9,'f4')
    for a,b in zip(pts[:-1],pts[1:]):
        a=np.array(a);b=np.array(b);t=np.clip(((q-a)@(b-a))/max(1e-12,(b-a)@(b-a)),0,1);d=np.minimum(d,np.linalg.norm(q-a-t[:,None]*(b-a),axis=1))
    return d
def lines(q,pts,w):return np.exp(-(seg(q,pts)/w)**2)
SK={'escucha':dict(base=(.60,.50,.43),red=(.52,.28,.24),blu=(.36,.36,.40),age=1,spots=.6,vein=.8,dirt=.7),
'abadesa':dict(base=(.52,.47,.42),red=(.36,.20,.20),blu=(.27,.29,.34),age=1.3,spots=1,vein=1.2,dirt=1.1),
'ines':dict(base=(.80,.62,.54),red=(.76,.37,.33),blu=(.56,.50,.55),age=.07,spots=0,vein=.22,dirt=.12),
'dolorosa':dict(base=(.84,.70,.60),red=(.80,.42,.36),blu=(.62,.60,.62),age=0,spots=0,vein=0,dirt=.3)}
def paint(n,P,K,L,holes,part):
    """P: posiciones; part: 0 cabeza/cuello, 1 mano/antebrazo, 2 boca, 3 cuenca. Devuelve color, altura(m), rugosidad"""
    N=K.shape[0];p=P[K];pt=part[K];c=SK[n];e=L['e'];q=np.stack([(p[:,0])/e,(p[:,2]-L['eyez'])/e],1);aq=np.stack([abs(q[:,0]),q[:,1]],1)
    head=pt==0;hand=pt==1;fr=np.clip((L['frente']-p[:,1])/.05,0,1)*head
    h=np.zeros(len(p),'f4');A=np.array(c['base'],'f4');col=np.repeat(A[None],len(p),0);ro=np.full(len(p),.55,'f4')
    def mix(C,w):
        nonlocal col;w=np.clip(w,0,1)[:,None];col=col*(1-w)+np.array(C,'f4')*w
    f1=fbm(p,45,4);f2=fbm(p,140,3,3);f3=fbm(p,420,2,5);col*=(.80+.28*f1+.14*f2)[:,None]
    mix(c['red'],{'ines':.13,'dolorosa':.12}.get(n,.45)*sm(.48,.75,fbm(p,60,3,9)))
    mz=L['bocaz'];mv=(mz-L['eyez'])/e;nv=(L['narizz']-L['eyez'])/e;mw=L['bocaw']/e
    g=lambda cx,cy,r:np.exp(-(((aq[:,0]-cx)**2+(aq[:,1]-cy)**2)/r**2))*fr
    mix(c['red'],.55*g(0,nv,.5)+.35*g(1.45,nv-.05,.7)+.45*g(1.,-.25,.5)+.2*g(0,-3.4,.6))
    mix(c['blu'],.5*g(.75,-.35,.5)+.25*g(1.9,.7,.7))
    ear=head*(abs(p[:,0])>L['orejax']);mix(c['red'],.55*ear)
    # venas
    wp=p+.004*np.stack([f2,f3,f1],1);ve=sm(.93,.995,ridge(wp,38,21))*sm(.35,.6,fbm(p,25,2,31));vz=head*(sm(1.3,2.,aq[:,0])+sm(-3.6,-4.4,q[:,1]))+hand
    mix(c['blu'],.55*c['vein']*ve*np.clip(vz,0,1));h+=.0005*c['vein']*gaussless(ve)*np.clip(vz,0,1)
    a=c['age']
    if a>0:
        nz=.5+.9*fbm(p,70,2,41);W=np.zeros(len(p),'f4');wob=.17*(fbm(p,42,2,43)-.5)*2;nz=nz*sm(.3,.55,fbm(p*np.array([.6,1,2.2],'f4'),75,2,47))*1.25;qq=aq+np.stack([wob*0,wob],1)
        for k,y in enumerate((.95,1.17,1.4,1.63,1.86)):W+=lines(qq,[(-.1,y-.06),(.5,y),(1.1,y+.03),(1.7,y-.12)],.028)*(1-.1*k)
        for x in (.14,.27):W+=.9*lines(aq,[(x,.25),(x-.03,.62)],.03)
        for t in np.linspace(-.65,.55,7):W+=.85*lines(qq,[(1.62,-.02+t*.35),(2.2,.02+t*1.1)],.022)
        for r in(.62,.78,.95):W+=.8*lines(qq,[(1+r*np.cos(x),-.02+r*.75*np.sin(x)) for x in np.linspace(-2.7,-.35,9)],.024)
        W+=1.3*lines(qq,[(.52,nv+.12),(.85,nv-.45),(mw+.3,mv+.05),(mw+.35,mv-.55)],.045)
        W+=.8*lines(qq,[(mw+.05,mv-.05),(mw+.12,mv-.6),(mw+.02,mv-1.)],.035)
        for t in np.linspace(0,1,9):
            x=mw*t*.95
            W+=.75*lines(aq,[(x,mv+.18),(x*1.12,mv+.55)],.018)+.6*lines(aq,[(x,mv-.22),(x*1.1,mv-.55)],.018)
        bv=(L['barbz']-L['eyez'])/e;nk=q[:,1]<bv-.05
        for y in(bv-.5,bv-1.05,bv-1.5,bv-2.1):W+=1.*lines(qq,[(0,y),(1,y+.12),(2.2,y+.5)],.035)
        W*=nz*np.where(nk,head,fr);h-=.0011*a*W;mix([x*.55 for x in c['red']],.38*a*W)
        cel=cells(p,420 if a>.5 else 700,3);h-=.00022*a*cel*sm(.35,.6,fbm(p,40,2,51));an=1-abs(2*vn(p*np.array([1,1,.32],'f4'),330,61)-1);h-=.00016*a*sm(.75,1,an)
        if c['spots']:
            s=sm(.66,.72,fbm(p,85,2,71));mix((.34,.22,.15),.5*c['spots']*s*(head|hand))
        if hand.any():
            # nudillos y dorso
            for J in L['nudillos']:
                d=np.linalg.norm(p-J,axis=1);w=np.exp(-(d/.011)**2)*hand;h-=.0007*a*w*sm(.55,.95,ridge(p*np.array([.5,1,1.6],'f4'),230,81));mix(c['red'],.4*w)
    # poros
    if n!='dolorosa':h-=.00007*sm(.6,.85,vn(p,1500,5))+.00005*vn(p,2300,6)
    # labios
    lip=np.exp(-((abs(aq[:,0])/(mw*.95))**4))*np.exp(-((q[:,1]-mv)/.23)**4)*fr
    mix({'ines':(.66,.30,.29),'dolorosa':(.62,.16,.15)}.get(n,(.33,.22,.21)),lip*(.75 if n in('ines','dolorosa') else .55));h-=.0002*lip*(1 if n!='dolorosa' else 0)*sm(.5,1,ridge(p*np.array([3,1,.3],'f4'),260,91));ro-=.2*lip
    if n=='ines':
        fk=sm(.70,.76,vn(p,300,14)*.6+vn(p,170,15)*.4)*(g(1.2,-.75,.7)+g(0,-.6,.5));mix((.52,.30,.22),.45*fk);mix((.80,.33,.31),.5*g(1.05,-.33,.35))
        # lágrimas secas
        ro-=.25*sm(.5,.8,g(1.05,-1.,.5))
    if n=='dolorosa':# madera policromada: barniz, craquelado y pérdidas
        cr=cells(p,210,13,w=.035);mk=sm(.45,.62,fbm(p,22,3,95));h-=.00035*cr*(.15+mk);mix((.20,.12,.08),.6*cr*(.1+mk))
        lo=sm(.68,.70,fbm(p,48,4,97));h-=.0005*lo;mix((.42,.30,.19),.95*lo);mix((.86,.80,.70),.8*sm(.66,.68,fbm(p,48,4,97))*(1-lo));ro[:]=.24+.45*lo+.12*f1
        mix((.86,.38,.34),.4*g(1.45,-1.3,.6))
        for x in(-1.05,1.0):# regueros de sangre vieja pintados bajo los ojos
            y0=-.32;pth=[(x,y0),(x*1.08,y0-.7),(x*1.05,y0-1.5),(x*1.0,y0-2.5)];l=np.exp(-(seg(q,pth)/.05)**4)*fr;mix((.30,.03,.03),.85*l);h+=.0004*l;ro-=.12*l
    # suciedad en huecos y líquido negro
    if n in('escucha','abadesa'):
        eyes=g(1.,-.05,.62);mix((.20,.12,.11),.6*eyes);h-=.0004*eyes*f3
        for x in(-1.2,-.85,.8,1.05):
            le=.9+1.6*((x*7.3)%1);pth=[(x,-.1),(x*1.04,-.5),(x*1.02+.05,-.1-le)];l=np.exp(-(seg(q+np.stack([.04*(f2-.5),0*f2],1),pth)/(.045))**2)*fr*(.5+f2);mix((.05,.03,.03),1.1*l);ro-=.2*l
        md=np.exp(-((aq[:,0]/(mw*1.25))**4))*np.exp(-((q[:,1]-mv+.12)/.5)**2)*fr;mix((.13,.06,.05),.5*md*sm(.35,.65,f2))
        for x in np.linspace(-mw*.9,mw*.8,5):
            le=.5+1.5*((x*5.7)%1);l=np.exp(-(seg(q,[(x,mv-.1),(x*1.02,mv-.2-le)])/.035)**2)*fr*(.4+f2);mix((.07,.02,.02),.9*l);ro-=.2*l
    for H in holes:
        d=np.linalg.norm(p-H,axis=1);h-=.0011*np.exp(-(d/.0014)**2)-.0007*np.exp(-((d-.003)/.0014)**2);mix((.30,.07,.06),.75*np.exp(-(d/.0045)**2));mix((.04,.01,.01),np.exp(-(d/.0014)**4))
    di=c['dirt']*sm(.5,.72,fbm(p,30,4,101));mix((.16,.12,.09),.45*di*(1+hand*.6));ro+=.12*di
    if hand.any():
        for t,w in L['punta']:
            d=np.linalg.norm(p-t,axis=1);mix((.10,.07,.06) if n!='ines' and n!='dolorosa' else (.74,.40,.36),w*np.exp(-(d/.012)**2)*hand)
    mix((.20,.05,.05),(pt==2)*.9);mix((.10,.04,.04),(pt==3)*.9);ro[pt==2]=.3
    C=np.zeros((N,N,3),'f4');H=np.zeros((N,N),'f4');R=np.full((N,N),.6,'f4');C[K]=np.clip(col,0,1);H[K]=h;R[K]=np.clip(ro,.15,.95)
    ix=distance_transform_edt(~K,return_distances=False,return_indices=True);return C[ix[0],ix[1]],H[ix[0],ix[1]],R[ix[0],ix[1]]
def gaussless(x):return x*x*(3-2*x)
def cells(p,dens,seed,w=.12):
    """craquelado tipo Voronoi; dens = celdas por metro lineal"""
    r=np.random.default_rng(seed);lo=p.min(0);out=np.zeros(len(p),'f4');S=1/dens
    ij=np.floor(p/S).astype(int);u,inv=np.unique(ij,axis=0,return_inverse=True)
    nb=np.unique((u[:,None]+np.array([[a,b,c] for a in(-1,0,1) for b in(-1,0,1) for c in(-1,0,1)])[None]).reshape(-1,3),axis=0)
    s=(nb+r.random(nb.shape))*S;d,_=cKDTree(s).query(p.astype('f4'),k=2,workers=1);return 1-sm(0,w*2.2,(d[:,1]-d[:,0])/S)
def normal(H,P,K,fz=1.):
    """mapa de normales desde la altura, con la escala real de cada píxel"""
    H=np.where(K,H,H);hu=np.gradient(H,axis=1);hv=np.gradient(H,axis=0);pu=np.linalg.norm(np.gradient(P,axis=1),axis=2);pv=np.linalg.norm(np.gradient(P,axis=0),axis=2)
    md=np.median(pu[K]);pu=np.clip(np.where(K,pu,md),md*.35,md*4);pv=np.clip(np.where(K,pv,md),md*.35,md*4)
    n=np.stack([-hu/pu*fz,-hv/pv*fz,np.ones_like(H)],2);n/=np.linalg.norm(n,axis=2,keepdims=True);return n*.5+.5
