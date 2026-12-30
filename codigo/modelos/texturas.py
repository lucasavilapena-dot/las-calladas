import sys;sys.path.insert(0,'./src')
import numpy as np;from PIL import Image;from scipy.ndimage import gaussian_filter,map_coordinates
OUT='./out/tex/';import os;os.makedirs(OUT,exist_ok=True);n=1024;rg=np.random.default_rng(2);y,x=np.mgrid[0:n,0:n]/n
def fb(f,o=5,s=0):
    v=0;a=.5;r=np.random.default_rng(s)
    for k in range(o):
        m=int(f*2**k);g=r.random((m,m));c=np.stack([y*m,x*m]);v=v+a*map_coordinates(g,c,order=3 if m<200 else 1,mode='grid-wrap');a*=.5
    return v/(1-.5**o)
sm=lambda a,b,q:(lambda t:t*t*(3-2*t))(np.clip((q-a)/(b-a),0,1))
def save(nm,c,h,k,q=88):
    Image.fromarray((np.clip(c,0,1)*255).astype('u1')).save(OUT+nm+'_c.webp',quality=q);gx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;gy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;N=np.stack([-gx,gy,np.ones_like(h)],2);N/=np.linalg.norm(N,axis=2,keepdims=True);Image.fromarray(((N*.5+.5)*255).astype('u1')).save(OUT+nm+'_n.webp',quality=q)
def bloques(rows,cols,gap,alt=True,jit=0.):
    """devuelve distancia a la junta y un número por bloque"""
    wx=x+.0035*(fb(8,3,5)-.5)*4;wy=y+.0035*(fb(8,3,6)-.5)*4;r=np.floor(wy*rows).astype(int)%rows;off=np.where(r%2,.5,0) if alt else 0;cx=wx*cols+off;c=np.floor(cx).astype(int)%cols;fx=cx-np.floor(cx);fy=wy*rows-np.floor(wy*rows)
    d=np.minimum(np.minimum(fx,1-fx)/cols,np.minimum(fy,1-fy)/rows);R=np.random.default_rng(9).random((rows,cols,4))[r,c];return d,R
g1=fb(4,6,1);g2=fb(24,5,2);g3=fb(120,3,3)
# sillería caliza
d,R=bloques(4,2,.004);j=sm(.002,.009,d+.004*(g2-.5));h=j*(.55+.25*R[...,0])+.35*g2+.12*g3;er=sm(.58,.70,g2)*j;h-=er*.18
c=np.array([.52,.46,.37])*(.62+.35*g1+.30*g2)[...,None]*(.84+.28*R[...,1:2])*np.array([1,1,1]);c=c*(1-.12*R[...,2:3]*np.array([0,.3,1]));c=c*(.45+.55*j[...,None]);st=sm(.52,.75,fb(3,5,8));c*=(1-.45*st[...,None]*np.array([.9,1,1.05]));save('sillar',c,h,9)
# baldosa de barro
d,R=bloques(6,6,.004,False);j=sm(.0015,.006,d);h=j*(.6+.18*R[...,0])+.16*g2;c=np.array([.40,.215,.14])*(.60+.45*R[...,1:2])*(.7+.55*g2[...,None]);c=c*(1-.35*sm(.5,.75,g1)[...,None]);c=c*j[...,None]+np.array([.13,.11,.09])*(1-j[...,None]);save('barro',c,h,8)
# losas de la iglesia
d,R=bloques(3,3,.004,True);j=sm(.0015,.008,d);h=j*(.6+.2*R[...,0])+.22*g2;dk=(R[...,3:4]>.62);c=np.where(dk,np.array([.13,.13,.14]),np.array([.42,.39,.34]))*(.55+.35*R[...,1:2]+.35*g2[...,None]);ve=sm(.955,1,1-abs(2*fb(6,5,12)-1));c=c+.12*ve[...,None]*dk;c*=(.4+.6*j[...,None]);save('losa',c,h,6)
# cal desconchada
pe=sm(.665,.69,fb(4,6,21));cr=sm(.975,1,1-abs(2*fb(5,6,22)-1));h=.8-pe*.35-cr*.25+.10*g2+.05*g3;c=np.array([.60,.565,.48])*(.70+.30*g1+.12*g2)[...,None];hu=sm(.50,.78,fb(3,6,23));c*=1-.42*hu[...,None]*np.array([.8,.95,1.1]);c=c*(1-pe[...,None])+np.array([.36,.27,.19])*(.6+.6*g2[...,None])*pe[...,None];c*=1-.5*cr[...,None];save('cal',c,h,10)
# madera vieja
t=np.floor(x*5);fx=x*5-t;rr=np.random.default_rng(3).random(5)[t.astype(int)];yy=y+rr;gr=map_coordinates(np.random.default_rng(4).random((6,360)),np.stack([yy*6,(x+.012*np.sin(y*6.283*2+rr*9)*(g1))*360]),order=1,mode='grid-wrap');gr2=map_coordinates(np.random.default_rng(7).random((10,90)),np.stack([yy*10,x*90]),order=1,mode='grid-wrap');j=sm(.0,.02,np.minimum(fx,1-fx));h=j*.6+.22*gr+.16*gr2;c=np.array([.20,.112,.062])*(.5+.55*gr+.4*gr2)[...,None]*(.75+.5*rr[...,None])*(.7+.4*g1[...,None]);c*=(.3+.7*j[...,None]);save('madera',c,h,7)
# tierra
c=np.array([.12,.10,.07])*(.5+.6*g2+.5*g3)[...,None]*(.7+.6*g1[...,None]);c=c*(1-sm(.5,.62,fb(14,5,31))[...,None]*.5)+np.array([.05,.075,.03])*sm(.5,.62,fb(14,5,31))[...,None];save('tierra',c,.7*g2+.5*g3,9)
# tela
w=np.sin(x*6.283*128)*np.sin(y*6.283*128);h=.5+.3*w+.25*fb(60,3,41);save('tela',np.repeat((.72+.12*w+.35*(g2-.5)+.25*(g1-.5))[...,None],3,2),h,2.2)
# talla dorada
X=abs(x-.5)*2;Y=(y*2)%1;q=np.zeros((n,n))
for (cx,cy,k,s_) in((.0,.5,8,.34),(1.,.0,6,.30),(1.,1.,6,.30),(.52,.25,5,.17),(.52,.75,5,.17)):
    r=np.hypot(X-cx,(Y-cy));a=np.arctan2(Y-cy,X-cx);pe_=s_*(.55+.45*abs(np.cos(a*k/2)));q=np.maximum(q,np.clip((pe_-r)*14,0,1)*(.7+.3*np.sin(r*150/s_*.3)));q=np.maximum(q,np.exp(-((r-s_*1.18)/.014)**2))
for f_ in(1,2):q=np.maximum(q,np.exp(-((X-(.5+.32*np.sin(Y*6.283*f_+f_)))/.02)**2))
h=gaussian_filter(q,2)*.9+.10*g2;we=sm(.55,.7,g2*.6+g1*.4);c=np.array([.56,.35,.11])*(.35+.75*h)[...,None]*(.75+.4*g3[...,None]);c=c*(1-.6*we[...,None])+np.array([.16,.05,.03])*.6*we[...,None];save('oro',c,h,14)
W=Image.new('RGB',(7*220,220))
for i,k in enumerate(('sillar','barro','losa','cal','madera','tierra','tela')):W.paste(Image.open(OUT+k+'_c.webp').resize((216,216)),(i*220,0))
W.save('./out/tx.png');print(sum(os.path.getsize(OUT+f) for f in os.listdir(OUT))//1024,'KB')
