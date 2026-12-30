# necesita caida(): se define más abajo, así que se carga aquí su código
_t=open('./src/ropa.py').read();_a=_t.index("def merged(");_b=_t.index("nc=[0,hd['cuello']");exec(_t[_a:_b])
yc=hd['cabeza'][1]-.018;hz=co[(W[:,ix['cabeza']]>.6)][:,2].max();body.modifiers.clear()
o=caida('manto',mat('morado',(.085,.012,.11),.85),[body],[0,yc+.03],hz+.02,.02,lambda a:2.05,na=150,nr=84,off=.012,flare=.22,folds=9,amp=.05,sg=(3,3),seed=9)
import bmesh
O.remove(flo)
for x in list(O):
    if x!=o:O.remove(x)
act_=bpy.context.view_layer.objects;act_.active=o;o.select_set(True);m=o.modifiers.new('d','DECIMATE');m.ratio=.4;bpy.ops.object.modifier_apply(modifier='d')
bpy.ops.export_scene.gltf(filepath=OUT+'velada.glb',export_format='GLB',export_yup=True);print('velada',len(o.data.polygons));sys.exit()
