"""한국 가구 스크립트 공용 도구(pr_furniture_kr2.py 등에서 exec). 소품 원본 만들기 B, 소반, PRG_Place 점 배치, 빈자리 찾기."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
C, O, M = bpy.data.collections, bpy.data.objects, bpy.data.materials
LIB = C["PR_PropLib"]
sc = bpy.context.scene

def mat(n): return M[n]


# ---------------------------------------------------------------------------
# 소품 원본 만들기 (여러 재질: 면마다 material_index)
class B:
    def __init__(self, mats):
        self.bm = bmesh.new(); self.mats = mats

    def _tag(self, geom, mi):
        for f in geom:
            if isinstance(f, bmesh.types.BMFace): f.material_index = mi

    def box(self, c, s, mi=0, rz=0.0):
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*s, 1)))
        self._tag(set(f for v in r['verts'] for f in v.link_faces), mi)

    def cyl(self, c, r, h, mi=0, seg=20, r2=None):
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h,
                                    matrix=Matrix.Translation(c))
        self._tag(set(f for v in res['verts'] for f in v.link_faces), mi)

    def lathe(self, prof, mi=0, seg=28, z0=0.0):
        rings = []
        for (r, z) in prof:
            rings.append([self.bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z0 + z)) for i in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                f = self.bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i])); f.material_index = mi
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            f = self.bm.faces.new(list(reversed(ring)) if rev else ring); f.material_index = mi

    def done(self, name):
        old = O.get(name)
        if old:
            d = old.data; O.remove(old, do_unlink=True)
            if d.users == 0: bpy.data.meshes.remove(d)
        me = bpy.data.meshes.new(name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = O.new(name, me); LIB.objects.link(o)
        return o


OAK, DARK, HANJI = mat("MPD_Oak"), mat("MPD_BronzeDark"), mat("MPD_Hanji")
LACQ = mat("MPD_LacquerRed")
FAB = {k: mat(f"MPD_Fabric_{k}") for k in ("Teal", "Mustard", "Terra", "Ink")}


def soban(b, z, oak=0, dark=1, r=0.36):
    """소반: 둥근 상판 + 네 다리(아래가 살짝 벌어짐) + 다리를 묶는 띠"""
    b.cyl((0, 0, z + 0.30), r, 0.035, oak, seg=28)
    b.cyl((0, 0, z + 0.27), r * 0.86, 0.04, dark, seg=28)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        b.box((0.24 * math.cos(a), 0.24 * math.sin(a), z + 0.13), (0.04, 0.04, 0.27), oak, rz=a)
    b.cyl((0, 0, z + 0.06), 0.27, 0.025, dark, seg=28)


TEMPLATE = O["DH_CoffeeTables"]


def backup(o):
    """처음 실행 때 원래 점 배치를 'orig_*' 속성으로 보관 → 다시 실행해도 원본 기준"""
    me = o.data
    if "orig_n" in o: return
    o["orig_n"] = len(me.vertices)
    o["orig_pos"] = [c for v in me.vertices for c in v.co]
    r = me.attributes.get("rot"); s = me.attributes.get("scl")
    o["orig_rot"] = [c for d in r.data for c in d.vector] if r else []
    o["orig_scl"] = [d.value for d in s.data] if s else []


def orig_points(o):
    backup(o)
    p, r, s = list(o["orig_pos"]), list(o["orig_rot"]), list(o["orig_scl"])
    n = o["orig_n"]
    mw = o.matrix_world
    out = []
    for i in range(n):
        co = mw @ Vector(p[3 * i:3 * i + 3])
        rot = Vector(r[3 * i:3 * i + 3]) if r else Vector((0, 0, 0))
        out.append((co, rot, s[i] if s else 1.0))
    return out


def set_points(o, pts):
    """pts: [(월드 위치, 회전 z, 크기)]"""
    me = o.data
    inv = o.matrix_world.inverted()
    bm = bmesh.new()
    for (p, _, _) in pts: bm.verts.new(inv @ Vector(p))
    bm.to_mesh(me); bm.free()
    for nm, typ in (("rot", 'FLOAT_VECTOR'), ("scl", 'FLOAT')):
        if me.attributes.get(nm) is None: me.attributes.new(nm, typ, 'POINT')
    r, s = me.attributes["rot"], me.attributes["scl"]
    for i, (_, rz, sc_) in enumerate(pts):
        r.data[i].vector = (0, 0, rz); s.data[i].value = sc_
    me.update()


def placer(name, coll, master, pts):
    o = O.get(name)
    if o is None:
        o = TEMPLATE.copy(); o.data = TEMPLATE.data.copy(); o.name = name
        for c in list(o.users_collection): c.objects.unlink(o)
        C[coll].objects.link(o)
        o.matrix_world = Matrix.Identity(4)
        for k in ("orig_n", "orig_pos", "orig_rot", "orig_scl"):
            if k in o: del o[k]
    o.modifiers[0].properties.inputs.Socket_1.value = master
    o.hide_viewport = False; o.hide_render = False; o.hide_set(False)
    set_points(o, pts)
    return o


def hide(n):
    o = O.get(n)
    if o: o.hide_viewport = True; o.hide_render = True; o.hide_set(True)


dg = bpy.context.evaluated_depsgraph_get()
FLOOR_OK = ("PR_Lawns", "PR_Lawn_Edges", "PR_Path_Promenade", "PR_Deck_Slab", "PR_Hall_Floor", "PR_Plaza_Paving", "PR_WG2_Pave",
            "PR_Conc_Floor", "UG_Floor", "UG2_Floor", "PR_BT_Floor2F", "PR_CX_Floor", "Ground_Context_PR", "PR_Lawn_Ext", "PR_LF_Forecourt",
            "PRA_Person", "P_Person", "PR_AC_Tactile", "PR_AP_Tactile", "UG2_FloorLine", "PR_Grove", "PR_BT_PlatformTactile")


def clear(cx, cy, z, hw, hd, rz=0.0, top=1.4):
    R = Matrix.Rotation(rz, 3, 'Z')
    for i in range(5):
        for j in range(5):
            l = Vector((-hw + 2 * hw * i / 4, -hd + 2 * hd * j / 4, 0))
            p = Vector((cx, cy, 0)) + R @ l
            r = sc.ray_cast(dg, Vector((p.x, p.y, z + top)), Vector((0, 0, -1)), distance=top - 0.08)
            while r[0] and r[4].name.startswith(FLOOR_OK):
                r = sc.ray_cast(dg, r[1] - Vector((0, 0, 0.03)), Vector((0, 0, -1)), distance=max(0.01, r[1].z - 0.03 - z - 0.08))
            if r[0]: return False
    return True


def find_spot(cx, cy, z, hw, hd, rz=0.0, reach=14, step=1.0):
    best = None
    k = 0
    while k <= reach:
        for dx in [i * step for i in range(-int(k / step), int(k / step) + 1)]:
            for dy in (-k, k) if k else (0,):
                for (x, y) in ((cx + dx, cy + dy), (cx + dy, cy + dx)):
                    if clear(x, y, z, hw, hd, rz): return (x, y)
        k += step
    return best


report = {}
