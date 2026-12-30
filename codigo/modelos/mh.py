# Carga de la anatomía base de MakeHuman (CC0) y utilidades
import json,os,numpy as np
D='./makehuman/data/'
def base():
    V=[];T=[];F=[];FT=[];G=[];g=None;gs={}
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p:continue
        if p[0]=='v':V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt':T.append([float(x) for x in p[1:3]])
        elif p[0]=='g':g=p[1]
        elif p[0]=='f':
            a=[q.split('/') for q in p[1:]];F.append([int(q[0])-1 for q in a]);FT.append([int(q[1])-1 for q in a]);gs.setdefault(g,[]).append(len(F)-1)
    return np.array(V),np.array(T),F,FT,gs
def target(n):
    f=D+'targets/'+n+'.target';I=[];X=[]
    for l in open(f):
        if l[0]=='#' or not l.strip():continue
        p=l.split();I.append(int(p[0]));X.append([float(x) for x in p[1:4]])
    return np.array(I,int),np.array(X).reshape(-1,3)
def apply(V,ts):
    V=V.copy()
    for n,w in ts.items():
        for m in ([n] if '*' not in n else [n.replace('*','l'),n.replace('*','r')]):
            i,x=target(m)
            np.add.at(V,i,x*w)
    return V
def B(V):# a metros, Z arriba, mirando a -Y
    return np.stack([V[:,0],-V[:,2],V[:,1]],1)*.1
def rig(V):
    d=json.load(open(D+'rigs/default.mhskel'));J={k:V[v].mean(0) for k,v in d['joints'].items()}
    bones={k:(J[b['head']],J[b['tail']],b['parent']) for k,b in d['bones'].items()}
    w=json.load(open(D+'rigs/default_weights.mhw'))['weights'];return bones,w
