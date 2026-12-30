import bpy,sys,mathutils,json
f,out,mode=sys.argv[1:4];bpy.ops.wm.open_mainfile(filepath=f);sc=bpy.context.scene;J=json.load(open(f.replace('_cuerpo','').replace('_ropa','').replace('.blend','.json')));Z=J['L']['eyez'];y=J['L']['frente']
def light(loc,e,sz,c,tg):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=sz;l.color=c;o=bpy.data.objects.new('l',l);o.location=loc;sc.collection.objects.link(o);o.rotation_euler=(mathutils.Vector(tg)-o.location).to_track_quat('-Z','Y').to_euler()
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co
if mode=='cara':loc=(.07,y-.75,Z-.02);tg=(0,y,Z-.035);c.lens=70;light((-.6,y-.8,Z+.45),9,.25,(1,.86,.7),tg);light((.8,y+.1,Z+.2),7,.3,(.55,.7,1),tg);r=(620,760)
elif mode=='mano':loc=(.75,-1.25,1.05);tg=(.12,-.25,Z*.6);c.lens=60;light((.7,-1.3,1.7),16,.4,(1,.86,.7),tg);light((-.8,.2,1.4),12,.4,(.55,.7,1),tg);r=(560,640)
elif mode=='busto':loc=(.45,-1.7,Z+.02);tg=(0,-.03,Z-.12);c.lens=62;light((-.9,y-1.2,Z+.6),22,.35,(1,.86,.7),tg);light((1,y+.5,Z+.3),18,.3,(.55,.7,1),tg);r=(600,760)
else:loc=(1.1 if mode=='cuerpo' else -2.2,-4.2 if mode=='cuerpo' else 3.4,Z*.8);tg=(0,0,Z*.54);c.lens=78;light((-1.4,-2.4,Z+.9),110,.6,(1,.86,.7),tg);light((2,1.6,Z+.6),120,.7,(.55,.7,1),tg);r=(560,840)
if mode=='espalda':light((-2,3,Z+.6),70,.6,(1,.9,.8),tg)
co.location=loc;co.rotation_euler=(mathutils.Vector(tg)-co.location).to_track_quat('-Z','Y').to_euler()
sc.world=sc.world or bpy.data.worlds.new('w');sc.world.color=(.01,.01,.012)
sc.render.engine='CYCLES';sc.cycles.samples=int(sys.argv[4]) if len(sys.argv)>4 else 20;sc.cycles.use_denoising=True;sc.render.resolution_x,sc.render.resolution_y=r;sc.view_settings.view_transform='AgX';sc.render.filepath=out;bpy.ops.render.render(write_still=True)
