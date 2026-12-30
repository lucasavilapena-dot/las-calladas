# exporta el convento (sin materiales) y empaqueta datos
import bpy;OUT='./out/';bpy.ops.wm.open_mainfile(filepath=OUT+'mundo.blend')
for m in bpy.data.materials:
    nt=m.node_tree
    for n in list(nt.nodes):
        if n.type=='TEX_IMAGE':nt.nodes.remove(n)
bpy.ops.export_scene.gltf(filepath=OUT+'mundo.glb',export_format='GLB',export_yup=True,export_materials='EXPORT',export_texcoords=True)
import os;print(os.path.getsize(OUT+'mundo.glb')//1024,'KB')
