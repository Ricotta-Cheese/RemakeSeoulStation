"""
'모두의 길'(무장애 동선) — 문제 ② 끊긴 환승 길(위아래로·보행 약자)에 대한 답. 여러 번 실행해도 됨.

  1) 띠살 엘리베이터 코어 3곳: 지하 수직 코어(아트리움·1호선·GTX-A) 바로 옆 광장에 올라온 승강기 머리.
     유리 상자 + 콘크리트 띠살 핀 + 꼭대기 한지 띠(밤에 빛남, 웹 changho.js가 CH_Hanji를 빛나게 함). 멀리서도 보이는 엘리베이터.
  2) 교통약자 승하차 베이: 북측 승하차로(돌봄센터 앞) 택시 베이 일부를 지붕 아래 파란 승하차 구역으로.
     돌봄센터·공공 라운지 바로 앞에서 내려 비를 맞지 않고 들어감.
  3) '한 줄 길': 승하차 베이 → 돌봄센터 서쪽 → 광장 → 아트리움·1호선·GTX-A 엘리베이터까지 이어지는 노란 점자블록 띠(폭 0.6m).
결과: 04_Proposal/PR_Access (+ PR_NightLights/NL_Access). 웹으로는 canopy_changho.glb에 함께 내보냄.
좌표는 Blender(z-up). 웹 = (x, z, -y).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

C, O, M = bpy.data.collections, bpy.data.objects, bpy.data.materials


def fresh(name, parent):
    c = C.get(name)
    if c:
        for o in list(c.objects):
            d = o.data; O.remove(o, do_unlink=True)
            if d is not None and d.users == 0:
                if isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)
                elif isinstance(d, bpy.types.Light): bpy.data.lights.remove(d)
    else:
        c = C.new(name); parent.children.link(c)
    return c


coll = fresh("PR_Access", C["04_Proposal"])
night = fresh("NL_Access", C["PR_NightLights"])


def flat_mat(name, rgb, rough=0.6):
    m = M.get(name)
    if m is None:
        m = M.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m


CONC = M["MPR_CF_Concrete"]
FIN = M["MPR_CF_Fin"]
GLASS = M["MPR_CC_Glass"]
HANJI = M["MPR_CH_Hanji"]
BAY = flat_mat("MPR_Access_Bay", (0.16, 0.34, 0.62), 0.7)       # 교통약자 승하차 구역 바닥(파랑)
TACT = flat_mat("MPR_Access_Tactile", (0.92, 0.72, 0.12), 0.55)  # 점자블록(노랑)
WHITE = flat_mat("MPR_Access_Mark", (0.92, 0.92, 0.9), 0.6)


class Mesh:
    def __init__(self): self.bm = bmesh.new()

    def box(self, c, s, rz=0.0):
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*s, 1)))

    def quad(self, pts):
        self.bm.faces.new([self.bm.verts.new(p) for p in pts])

    def obj(self, name, mat):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        me.materials.append(mat)
        o = O.new(name, me); coll.objects.link(o)
        return o


# ---------------------------------------------------------------------------
# 1) 띠살 엘리베이터 코어  (x, y, 문 방향(도), 이름)
CORES = [(48.0, -74.0, 90, "ATR"), (78.0, -80.0, 90, "L1"), (77.0, -112.0, 90, "GTX")]
W, H, CAP = 5.6, 6.4, 0.55      # 폭, 유리 높이, 지붕 두께
base, glass, fins, cap, band = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
for (x, y, door, nm) in CORES:
    rz = math.radians(door)
    R = Matrix.Rotation(rz, 3, 'Z')
    at = lambda lx, ly, lz: Vector((x, y, 0)) + R @ Vector((lx, ly, lz))
    base.box(at(0, 0, 0.15), (W + 0.8, W + 0.8, 0.3), rz)                     # 낮은 받침(바닥과 같은 높이로 들어감)
    glass.box(at(0, 0, 0.3 + H / 2), (W - 0.3, W - 0.3, H), rz)
    for sx in (-1, 1):                                                         # 모서리 기둥
        for sy in (-1, 1):
            base.box(at(sx * (W / 2 - 0.25), sy * (W / 2 - 0.25), 0.3 + (H + 1.0) / 2), (0.5, 0.5, H + 1.0), rz)
    # 띠살 핀: 네 면, 0.5m 간격. 문(+x 면) 가운데 1.8m는 비움
    n = int((W - 0.8) / 0.5)
    for face in range(4):
        fr = rz + face * math.pi / 2
        Rf = Matrix.Rotation(fr, 3, 'Z')
        for i in range(n + 1):
            t = -(W - 0.8) / 2 + i * (W - 0.8) / n
            if face == 0 and abs(t) < 0.95: continue
            c = Vector((x, y, 0)) + Rf @ Vector((W / 2 + 0.12, t, 0.3 + H / 2))
            fins.box(c, (0.32, 0.1, H), fr)
        # 가로띠(문 위 문틀 높이 2.4m) — 창호의 띠살 가로살
        for z in (2.7,):
            c = Vector((x, y, 0)) + Rf @ Vector((W / 2 + 0.16, 0, z))
            fins.box(c, (0.12, W - 0.6, 0.14), fr)
    band.box(at(0, 0, 0.3 + H + 0.45), (W - 0.1, W - 0.1, 0.9), rz)           # 한지 띠(밤에 빛남)
    cap.box(at(0, 0, 0.3 + H + 0.9 + CAP / 2), (W + 1.0, W + 1.0, CAP), rz)    # 콘크리트 지붕
    ld = bpy.data.lights.new(f"NL_AC_Core_{nm}", 'POINT'); ld.energy = 900; ld.color = (1.0, 0.85, 0.62)
    ld.shadow_soft_size = 1.2; ld.use_shadow = False
    lo = O.new(f"NL_AC_Core_{nm}", ld); lo.location = (x, y, 0.3 + H + 0.2); night.objects.link(lo)

base.obj("PR_AC_CoreFrame", CONC)
glass.obj("PR_AC_CoreGlass", GLASS)
fins.obj("PR_AC_CoreFins", FIN)
band.obj("PR_AC_CoreHanji", HANJI)
cap.obj("PR_AC_CoreCap", CONC)

# ---------------------------------------------------------------------------
# 2) 교통약자 승하차 베이: 돌봄센터 북쪽 벽(y 171~173) 앞, 택시 베이(y 176.9~179.6) 위를 덮는 지붕
X0, X1 = 36.0, 66.0
Y0, Y1 = 171.5, 181.0
ZR = 4.4
roof, sal, bay, cols = Mesh(), Mesh(), Mesh(), Mesh()
roof.box(((X0 + X1) / 2, (Y0 + Y1) / 2, ZR + 0.25), (X1 - X0, Y1 - Y0, 0.5))
# 지붕 아래 띠살(세로살 0.6m 간격 + 가로살 3줄)
x = X0 + 0.3
while x < X1:
    sal.box((x, (Y0 + Y1) / 2, ZR - 0.18), (0.1, Y1 - Y0 - 0.4, 0.36)); x += 0.6
for y in (Y0 + 2.4, (Y0 + Y1) / 2, Y1 - 2.4):
    sal.box(((X0 + X1) / 2, y, ZR - 0.42), (X1 - X0 - 0.4, 0.14, 0.12))
# 기둥: 차도 쪽 가장자리, 7.5m마다
x = X0 + 1.0
while x <= X1 - 0.9:
    cols.box((x, Y1 - 0.6, ZR / 2), (0.45, 0.45, ZR)); x += 7.0
# 파란 승하차 구역(차도 베이) + 보도 쪽 같은 높이 승하차 판(턱 없음)
bay.quad(((X0, 176.9, 0.13), (X1, 176.9, 0.13), (X1, 179.6, 0.13), (X0, 179.6, 0.13)))
bay.quad(((X0, 173.2, 0.16), (X1, 173.2, 0.16), (X1, 176.9, 0.16), (X0, 176.9, 0.16)))
roof.obj("PR_AC_BayRoof", CONC)
sal.obj("PR_AC_BaySal", FIN)
cols.obj("PR_AC_BayColumns", CONC)
bay.obj("PR_AC_BayFloor", BAY)
# 베이 구획선(흰색, 칸마다)
mk = Mesh()
x = X0
while x <= X1 + 0.01:
    mk.quad(((x - 0.1, 176.9, 0.14), (x + 0.1, 176.9, 0.14), (x + 0.1, 179.6, 0.14), (x - 0.1, 179.6, 0.14))); x += 7.5
mk.obj("PR_AC_BayMarks", WHITE)
for i, x in enumerate((X0 + 7.5, (X0 + X1) / 2, X1 - 7.5)):
    ld = bpy.data.lights.new(f"NL_AC_Bay_{i}", 'POINT'); ld.energy = 350; ld.color = (1.0, 0.86, 0.66); ld.use_shadow = False
    lo = O.new(f"NL_AC_Bay_{i}", ld); lo.location = (x, (Y0 + Y1) / 2, ZR - 0.6); night.objects.link(lo)

# ---------------------------------------------------------------------------
# 3) 한 줄 길(노란 점자블록 띠 0.6m). 물의 정원 벽·잔디·나무를 피해 미리 확인한 길
ROUTE = [
    [(50, 173.4), (29.5, 173.4), (29.5, 140), (32, 124), (32, -26), (68, -26), (68, -74), (48, -71.4)],   # 승하차 베이 → 광장 → 아트리움 코어
    [(68, -74), (78, -77.2)],                                                                            # → 1호선 코어
    [(78, -82.8), (78, -106), (77, -109.2)],                                                             # → GTX-A 코어
]
tact = Mesh()
for line in ROUTE:
    pts = [Vector((*p, 0.24)) for p in line]
    for a, b in zip(pts, pts[1:]):
        d = (b - a); d.z = 0
        if d.length < 0.01: continue
        s = Vector((-d.y, d.x, 0)).normalized() * 0.3
        e = d.normalized() * 0.3      # 모서리가 끊기지 않게 양 끝을 0.3m씩 늘림
        tact.quad((a - e - s, b + e - s, b + e + s, a - e + s))
tact.obj("PR_AC_TactileRoute", TACT)

# 길 아래가 비어 보이지 않게(물의 정원 포장보다 살짝 위)
dg = bpy.context.evaluated_depsgraph_get()
bad = []
for line in ROUTE:
    for a, b in zip(line, line[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0)); n = int((b - a).length / 2) + 1
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            r = bpy.context.scene.ray_cast(dg, Vector((p.x, p.y, 14)), Vector((0, 0, -1)))
            if r[0] and 0.4 < r[1].z < 14 and not r[4].name.startswith(("PR_AC_", "PRA_Person")):
                bad.append((round(p.x), round(p.y), r[4].name, round(r[1].z, 1)))
print("access: cores", len(CORES), "| route obstacles:", bad[:10])

# 제안 ④ 이름: 레일 파크 → '모두의 길'(레일 파크는 그 길의 서쪽 끝)
def _w(t):
    bpy.context.view_layer.update()
    ev = t.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    xs = [v.co.x for v in me.vertices]; ev.to_mesh_clear()
    return max(xs) - min(xs)


t = O["PRT4_Title"]
w0 = _w(t); t.data.body = "모두의 길 · 무장애 동선"; dw = _w(t) - w0
for part in ("PRT4_Plate", "PRT4_Accent"):
    if part in O:
        mx = max(v.co.x for v in O[part].data.vertices)
        for v in O[part].data.vertices:
            if abs(v.co.x - mx) < 1e-3: v.co.x += dw

# 카메라: 아트리움 주변 엘리베이터 코어 3곳과 점자블록 길
cam = O.get("CAM_PR_Access")
if cam is None:
    src = O["CAM_PR_Aerial"]; cam = src.copy(); cam.data = src.data.copy(); cam.name = "CAM_PR_Access"
    for c in src.users_collection: c.objects.link(cam)
cam.location = (110.0, -150.0, 38.0)
cam.rotation_euler = (Vector((52.0, -62.0, 0.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 26
