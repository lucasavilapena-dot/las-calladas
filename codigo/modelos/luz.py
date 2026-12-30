import bpy,json,sys,numpy as np,mathutils,time
OUT='./out/';mode=sys.argv[1];bpy.ops.wm.open_mainfile(filepath=OUT+'mundo.blend');sc=bpy.context.scene;J=json.load(open(OUT+'mundo.json'));W=bpy.data.objects['convento'];t0=time.time()
sc.render.engine='CYCLES';sc.world=sc.world or bpy.data.worlds.new('w');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.10,.17,.32,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.16
def L(t,loc,e,c,sz=.05,rot=None):
    l=bpy.data.lights.new('l',t);l.energy=e;l.color=c;o=bpy.data.objects.new('l',l);o.location=loc;sc.collection.objects.link(o)
    if t=='SUN':l.angle=.012
    else:l.shadow_soft_size=sz
    if rot:o.rotation_euler=mathutils.Vector(rot).to_track_quat('-Z','Y').to_euler()
for x,y,z,e,r,g,b in J['luces']:L('POINT',(x,y,z),e*2.6,(r,g,b))
L('SUN',(0,0,30),1.5,(.42,.60,1.),rot=(-.62,.42,-.80))
if mode=='vista':
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;c.lens=20;sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.render.resolution_x=640;sc.render.resolution_y=360;sc.view_settings.exposure=2.2
    V=dict(a=((-7.6,-8.7,1.6),(-7.6,2,1.7)),b=((5,-8.,1.6),(-2,4,1.8)),c=((0,10.6,1.6),(0,26,2.6)),d=((0,21,1.6),(0,31,3)),e=((-10.4,-4,1.6),(-15,5,1.4)),f=((-10.5,-13,1.6),(-15,-14.5,1.2)),g=((10.9,-8.5,1.6),(10.9,6,1.4)),h=((10.9,-10,1.6),(14.6,-15.4,1.5)),i=((4.2,-15,1.6),(7.5,-12,1.5)),j=((-7,26,1.6),(-10.6,29,5)),k=((-7.1,25.6,11),(-10.5,28.5,11.)),l=((13.,-4.6,1.6),(15.5,-3.4,1)))
    for k in sys.argv[2]:
        a,b=V[k];co.location=a;co.rotation_euler=(mathutils.Vector(b)-co.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=OUT+'v_'+k+'.png';bpy.ops.render.render(write_still=True)
else:
    N=int(sys.argv[2]);S=int(sys.argv[3]);im=bpy.data.images.new('LM',N,N,float_buffer=True);im.colorspace_settings.name='Non-Color'
    for m in W.data.materials:
        t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;u=m.node_tree.nodes.new('ShaderNodeUVMap');u.uv_map='LM';m.node_tree.links.new(u.outputs[0],t.inputs[0]);m.node_tree.nodes.active=t;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Metallic'].default_value=0
        b.inputs['Specular IOR Level'].default_value=0
    W.data.uv_layers['UVMap'].active_render=True
    sc.cycles.samples=S;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=4;sc.cycles.use_denoising=False;sc.cycles.sample_clamp_indirect=3
    bpy.ops.object.select_all(action='DESELECT');W.select_set(True);bpy.context.view_layer.objects.active=W
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=3,uv_layer='LM')
    a=np.zeros(N*N*4,'f4');im.pixels.foreach_get(a);np.save(OUT+'lm.npy',a.reshape(N,N,4)[...,:3]);print('horneado',N,S,round(time.time()-t0,1))
