import sys;sys.path.insert(0,'./src')
import bpy,numpy as np,json,bmesh,mathutils
from mathutils import Vector
from mathutils.bvhtree import BVHTree
N=sys.argv[1];OUT='./out/';bpy.ops.wm.open_mainfile(filepath=OUT+N+'_ropa.blend');O=bpy.data.objects;sc=bpy.context.scene;J=json.load(open(OUT+N+'.json'));hd=J['hd'];L=J['L'];O.remove(O['cuerpo'])
for o in list(O):
    if o.type!='MESH':O.remove(o)
sk=O['piel'];sk.modifiers.clear();yc=hd['cabeza'][1]-.018
b=bmesh.new();b.from_mesh(sk.data);hidden=[f for f in b.faces if (lambda c:c.z>hd['clavL'][2]-.06 and abs(c.x)<.24 and (c.y>yc+.022 or c.z<hd['cuello'][2]+.0 or c.z>L['eyez']+2.6*L['e']))(f.calc_center_median())];bmesh.ops.delete(b,geom=hidden,context='FACES');b.to_mesh(sk.data);b.free()
def act(o):bpy.context.view_layer.objects.active=o;[x.select_set(False) for x in O];o.select_set(True)
for n,q in(('tunica',.5),('velo',.55),('manto',.6),('esclavina',.6),('toca',.7),('mangaL',.8),('mangaR',.8)):
    if n in O:
        o=O[n];act(o);m=o.modifiers.new('d','DECIMATE');m.ratio=q;bpy.ops.object.modifier_apply(modifier='d')
# oclusión ambiental por vértice
V=[];F=[]
for o in O:
    k=len(V);V+=[v.co.copy() for v in o.data.vertices];F+=[[i+k for i in p.vertices] for p in o.data.polygons]
bt=BVHTree.FromPolygons(V,F);rg=np.random.default_rng(1);D=rg.normal(size=(20,3));D/=np.linalg.norm(D,axis=1,keepdims=True);tot=0
for o in O:
    me=o.data;ca=me.color_attributes.new('Color','FLOAT_COLOR','POINT');out=np.ones((len(me.vertices),4),'f4');two=o.name in('tunica','velo','manto','esclavina','mangaL','mangaR','escapulario');nrm=np.array([v.normal for v in me.vertices]);S=1.0
    fine=o.name in('hilos','pelo','dientes') or o.name[:3]=='ojo'
    if not fine:
        for i,v in enumerate(me.vertices):
            n=nrm[i];d=D*np.where(D@n<0,-1,1)[:,None];p=v.co+Vector(n*.004);h=0
            for q in d:
                x=bt.ray_cast(p,Vector(q),.28)
                if x[0]:h+=1-x[3]/.28*.8
            out[i,:3]=max(.10,1-1.25*h/20)
        ed=np.array([list(e.vertices) for e in me.edges]);dg=np.bincount(ed.ravel(),minlength=len(out))
        for _ in range(2):
            s=np.zeros(len(out));np.add.at(s,ed[:,0],out[ed[:,1],0]);np.add.at(s,ed[:,1],out[ed[:,0],0]);out[:,:3]=(.5*out[:,0]+.5*s/np.maximum(dg,1))[:,None]
    if o.name=='dientes':out[:,:3]=.75
    ca.data.foreach_set('color',out.ravel());me.color_attributes.active_color=ca;me.color_attributes.render_color_index=0;me.calc_loop_triangles();tot+=len(me.loop_triangles)
# segundo par de brazos de la Abadesa
par=J['par'];names=list(hd)
extra=[]
if N=='abadesa':
    for s in'LR':
        chain=[n for n in names if n[-1]==s and (n[:5]=='brazo' or n[:4] in('ante','mano') or (n[0]=='d' and n[1].isdigit()))];of=np.array([-.035 if s=='L' else .035,.045,-.20])
        for n in chain:hd[n+'2']=[a+b for a,b in zip(hd[n],of)];par[n+'2']=('pecho' if n[:5]=='brazo' else par[n]+'2')
        for src in('manga'+s,'piel'):
            o=O[src];c=o.copy();c.data=o.data.copy();c.name=('manga' if src!='piel' else 'mano')+s+'2';sc.collection.objects.link(c)
            if src=='piel':
                gi={g.index for g in c.vertex_groups if g.name in chain};b=bmesh.new();b.from_mesh(c.data);dl=b.verts.layers.deform.active;kill=[v for v in b.verts if sum(w for g,w in v[dl].items() if g in gi)<.5];bmesh.ops.delete(b,geom=kill,context='VERTS');b.to_mesh(c.data);b.free()
            for v in c.data.vertices:v.co+=Vector(of)
            for g in list(c.vertex_groups):
                if g.name in chain:g.name=g.name+'2'
            extra.append(c)
arm=bpy.data.armatures.new('esq');ao=O.new('esq',arm);sc.collection.objects.link(ao);act(ao);bpy.ops.object.mode_set(mode='EDIT')
for n in hd:e=arm.edit_bones.new(n);e.head=hd[n];e.tail=Vector(hd[n])+Vector((0,0,.05))
for n in hd:
    if par.get(n):arm.edit_bones[n].parent=arm.edit_bones[par[n]]
bpy.ops.object.mode_set(mode='OBJECT')
bn=set(hd)
for o in list(O):
    if o.type!='MESH':continue
    for g in list(o.vertex_groups):
        if g.name not in bn:o.vertex_groups.remove(g)
    o.parent=ao;m=o.modifiers.new('a','ARMATURE');m.object=ao
bpy.ops.export_scene.gltf(filepath=OUT+N+'.glb',export_format='GLB',export_image_format='WEBP',export_image_quality=86,export_skins=True,export_animations=False,export_yup=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_influence_nb=4,export_tangents=False)
import os;print(N,'triangulos',tot,'KB',os.path.getsize(OUT+N+'.glb')//1024,[ (o.name,len(o.data.polygons)) for o in O if o.type=='MESH'])
