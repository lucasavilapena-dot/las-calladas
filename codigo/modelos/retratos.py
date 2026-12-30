"""Variantes de los retratos: r3 vacio; r4-r6 las mismas monjas, mas cerca y gritando."""
import numpy as np;from PIL import Image;from scipy.ndimage import map_coordinates,gaussian_filter
O='./out/';H,W=488,384;yy,xx=np.mgrid[0:H,0:W].astype(float)
def cra(s,x):
    g=gaussian_filter(np.random.default_rng(s).random((H,W)),(1,3))*2-1;x=x+g[...,None]*.03;c=np.abs(gaussian_filter(np.random.default_rng(s+5).random((H,W)),4)-.5)<.0011;x[c]*=.45;return x
def sal(i,x):Image.fromarray((np.clip(x,0,1)*255).astype('u1')).save(O+f'r{i}.webp',quality=88)
vig=np.clip(1.25-np.hypot((xx-192)/230,(yy-215)/290)**2,0,1)[...,None]
# vacio: el fondo del cuadro, con la silueta mas clara donde estaba ella
f=np.array([.21,.175,.125])*vig*(1+.10*(gaussian_filter(np.random.default_rng(3).random((H,W)),40)[...,None]-.5)*20)
sil=np.zeros((H,W));sil[np.hypot((xx-192)/72,(yy-160)/105)<1]=1;sil[(yy>255)&(np.abs(xx-192)<60+(yy-255)*.55)]=1;sil=gaussian_filter(sil,7)[...,None]
sal(3,cra(9,f*(1-.38*sil)))
# mas cerca y con la boca descolgada. centros de ojos y boca medidos en los originales
C=[dict(o=((158,170),(203,170)),b=(180,231),z=2.15),dict(o=((150,183),(196,183)),b=(172,246),z=2.1),dict(o=((165,172),(215,172)),b=(193,223),z=2.2)]
for i,c in enumerate(C):
    a=np.asarray(Image.open(O+f'r{i}.webp').convert('RGB')).astype(float)/255;(x0,y0),(x1,y1)=c['o'];bx,by=c['b'];z=c['z'];cx,cy=(x0+x1)/2,(y0+by)/2
    # rejilla de destino -> origen, con inclinacion de cabeza
    an=.16*(-1)**i;u=(xx-W/2)/z;v=(yy-H*.46)/z;X=cx+u*np.cos(an)+v*np.sin(an);Y=cy-u*np.sin(an)+v*np.cos(an)
    # la boca se estira hacia abajo
    # la boca se abre empujando la cara alrededor de un hueco ovalado, y la mandibula cae
    baja=np.clip((Y-by)/60,0,1);Y=Y-np.where(Y>by,10*np.exp(-((X-bx)/30)**2)*np.clip((Y-by)/14,0,1),0)
    ex=(X-bx)/9.5;ey=(Y-by-8)/18.5;q=np.hypot(ex,ey)+1e-6;R=2.3;q2=np.where(q<1,0.,np.where(q<R,(q-1)*R/(R-1),q));hueco=q<1;X_,Y2=bx+ex*q2/q*9.5,by+ey*q2/q*18.5+8*np.clip((q-1)/(R-1),0,1)
    b=np.stack([map_coordinates(a[...,k],[Y2,X_],order=1,mode='nearest') for k in range(3)],-1)
    b=b*1.12;h=gaussian_filter(hueco.astype(float),1.6)[...,None];b=b*(1-h)+np.array([.012,.004,.003])*h
    # cuencas negras con un punto de luz que mira al frente
    for ox,oy in c['o']:
        r=np.hypot((X-ox)/11.5,(Y-oy)/8.5);k=np.clip(1.25-r,0,1)[...,None]**.6;k=np.minimum(k,1);b=b*(1-k)+.006*k;p=np.exp(-(np.hypot(X-ox,Y-oy)/1.25)**2)[...,None];b=b+p*np.array([.95,.9,.75])
        ll=np.exp(-((X-ox)/(2.2+.6*np.sin(Y*.6)))**2)*(Y>oy+3)*np.exp(-np.maximum(Y-oy,0)/46);b=b*(1-.75*ll[...,None])
    sal(4+i,cra(20+i,b*np.clip(vig*1.15,0,1)))
