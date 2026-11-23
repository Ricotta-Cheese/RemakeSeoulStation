"""
지붕·볼트·환승 마당·서쪽 보행 마당·모두의 길(엘리베이터 코어, 승하차 베이, 점자블록)을
web/public/models/canopy_changho.glb 하나로 내보냄. 웹 changho.js가 재질 톤과 밤 한지 빛을 맞춤.
웹으로는 말씀하실 때만 실행.
"""
import bpy, os
ROOT = os.path.dirname(bpy.data.filepath)
OUT = os.path.join(ROOT, "web", "public", "models", "canopy_changho.glb")
COLLS = ["PR_Canopy_Folded", "PR_VaultChangho", "PR_TransferHall", "PR_WestEdge", "PR_Access", "PR_AccessPlus", "PR_Living"]
vl = bpy.context.view_layer
for o in vl.objects: o.select_set(False)
n = 0
for cn in COLLS:
    for o in bpy.data.collections[cn].all_objects:
        if o.type == 'MESH' and o.name in vl.objects and not o.hide_get() and not o.hide_viewport:
            o.select_set(True); n += 1
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True,
                          export_draco_mesh_compression_enable=True, export_materials='EXPORT',
                          export_cameras=False, export_lights=False, export_yup=True)
for o in vl.objects: o.select_set(False)
print("canopy_changho.glb:", n, "objects,", round(os.path.getsize(OUT) / 1e6, 2), "MB")
