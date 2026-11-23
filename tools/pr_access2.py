"""
층별 평면도(Figma)에서 찾은 빈틈 A·B·C·D·F를 메우는 스크립트. pr_access.py 다음에 실행. 여러 번 실행해도 됨.

  A·C) 공항철도·오큘러스 코어: 공항철도 수직 코어(지하 52m → B1) 위를 그대로 맞이방(+8.6)과 그늘 지붕 홀(+16)까지 올림.
       오큘러스 서쪽(홀 안)에 띠살 엘리베이터 머리. 공항철도 손님이 내려서 한 번에 '거실'까지 올라옴.
  B)   돌봄센터 1호선 코어: 1호선 승강장(지하 12m)이 지나는 돌봄센터 북쪽에 엘리베이터. 승하차 베이에서 바로 탐.
       돌봄센터 1층·2층·옥상정원(+10.8)에 섬. 점자블록 한 줄 길을 베이 → 코어 문으로 이음.
  D·F) 구역사 앞 '거실 현관': 문화역서울284 동쪽 정면 앞을 밝은 화강석 현관 마당으로, 띠살 처마 아래 여행 안내 카운터와
       짐 보관함. 구역사 북쪽 끝을 돌아 테라스 계단(→ 레일 파크)으로 가는 현관 길.
결과: 04_Proposal/PR_AccessPlus (+ PR_NightLights/NL_AccessPlus). 웹으로는 canopy_changho.glb에 함께.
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


coll = fresh("PR_AccessPlus", C["04_Proposal"])
night = fresh("NL_AccessPlus", C["PR_NightLights"])

CONC, FIN, GLASS, HANJI = M["MPR_CF_Concrete"], M["MPR_CF_Fin"], M["MPR_CC_Glass"], M["MPR_CH_Hanji"]
TACT, GRAN = M["MPR_Access_Tactile"], M["MPR_Granite_Light"]
METAL = M.get("MPR_WebDarkMetal") or CONC


def flat_mat(name, rgb, rough=0.6):
    m = M.get(name)
    if m is None:
        m = M.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m


LOCKER = flat_mat("MPR_Access_Locker", (0.58, 0.36, 0.2), 0.5)      # 짐 보관함 문(구역사 벽돌과 어울리는 구리빛)
WOOD = M.get("MPR_Timber") or flat_mat("MPR_Access_Wood", (0.55, 0.38, 0.22), 0.6)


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


def core(parts, x, y, z0, z1, door_deg, W=5.6, nm="", stops=()):
    """띠살 엘리베이터 코어: z0~z1 유리 승강로 + 띠살 핀 + 꼭대기 한지 띠 + 콘크리트 지붕.
    stops: 문이 열리는 층 높이들(그 층에서 문 쪽 핀을 비움)"""
    base, glass, fins, cap, band = parts
    rz = math.radians(door_deg)
    R = Matrix.Rotation(rz, 3, 'Z')
    at = lambda lx, ly, lz: Vector((x, y, 0)) + R @ Vector((lx, ly, lz))
    H = z1 - z0
    glass.box(at(0, 0, z0 + H / 2), (W - 0.3, W - 0.3, H), rz)
    for sx in (-1, 1):
        for sy in (-1, 1):
            base.box(at(sx * (W / 2 - 0.25), sy * (W / 2 - 0.25), z0 + (H + 1.0) / 2), (0.5, 0.5, H + 1.0), rz)
    n = int((W - 0.8) / 0.5)
    for face in range(4):
        fr = rz + face * math.pi / 2
        Rf = Matrix.Rotation(fr, 3, 'Z')
        for i in range(n + 1):
            t = -(W - 0.8) / 2 + i * (W - 0.8) / n
            # 핀은 층마다 끊어서(문 높이 2.4m는 문 쪽 가운데를 비움) 층을 지나는 승강로로 읽히게
            segs = [(z0, z1)]
            if face == 0 and abs(t) < 0.95:
                segs = []
                prev = z0
                for s in sorted(stops):
                    if prev < s: segs.append((prev, s))
                    prev = s + 2.6
                if prev < z1: segs.append((prev, z1))
            for (a, b) in segs:
                c = Vector((x, y, 0)) + Rf @ Vector((W / 2 + 0.12, t, (a + b) / 2))
                fins.box(c, (0.32, 0.1, b - a), fr)
        for s in stops:   # 층마다 가로살(문틀)
            c = Vector((x, y, 0)) + Rf @ Vector((W / 2 + 0.16, 0, s + 2.7))
            fins.box(c, (0.12, W - 0.6, 0.14), fr)
    band.box(at(0, 0, z1 + 0.45), (W - 0.1, W - 0.1, 0.9), rz)
    cap.box(at(0, 0, z1 + 0.9 + 0.28), (W + 1.0, W + 1.0, 0.55), rz)
    ld = bpy.data.lights.new(f"NL_AP_Core_{nm}", 'POINT'); ld.energy = 900; ld.color = (1.0, 0.85, 0.62)
    ld.shadow_soft_size = 1.2; ld.use_shadow = False
    lo = O.new(f"NL_AP_Core_{nm}", ld); lo.location = (x, y, z1 + 0.2); night.objects.link(lo)


parts = [Mesh() for _ in range(5)]
# A·C) 공항철도·오큘러스 코어: B1(−5.8) · 맞이방(+8.6) · 홀(+16), 머리는 홀 위 +19.4까지. 문은 동쪽(오큘러스 쪽)
core(parts, -147.0, -152.0, -5.8, 19.4, 0, W=6.2, nm="AREX", stops=(-5.8, 8.6, 16.0))
# B) 돌봄센터 1호선 코어: 1층(0.4) · 2층(5.4) · 옥상정원(10.8), 머리는 옥상 위 +13.6까지. 문은 북쪽(승하차 베이)
core(parts, 52.0, 166.0, 0.4, 13.6, 90, W=5.6, nm="CARE", stops=(0.4, 5.4, 10.8))
for p, (nm, mat) in zip(parts, [("CoreFrame", CONC), ("CoreGlass", GLASS), ("CoreFins", FIN), ("CoreCap", CONC), ("CoreHanji", HANJI)]):
    p.obj(f"PR_AP_{nm}", mat)

# B) 지하 승강로(1호선 승강장 −12 → 돌봄센터 1층): 지하 투시에서 보이도록
sh = Mesh(); sh.box((52.0, 166.0, -6.0), (5.0, 5.0, 12.0))
sh.obj("PR_AP_CareShaft", GLASS)

# B) 점자블록: 승하차 베이(50, 173.4) → 코어 문(북쪽 면)
tact = Mesh()
tact.quad(((51.7, 173.7, 0.24), (52.3, 173.7, 0.24), (52.3, 169.2, 0.24), (51.7, 169.2, 0.24)))
tact.quad(((49.7, 173.1, 0.24), (52.3, 173.1, 0.24), (52.3, 173.7, 0.24), (49.7, 173.7, 0.24)))
# D) 현관 길도 점자블록으로: 한 줄 길(x 32) → 처마 안내 카운터
tact.quad(((21.8, 61.7, 0.24), (31.7, 61.7, 0.24), (31.7, 62.3, 0.24), (21.8, 62.3, 0.24)))
tact.obj("PR_AP_Tactile", TACT)

# ---------------------------------------------------------------------------
# D·F) 구역사 앞 '거실 현관'
pv = Mesh()
pv.quad(((12.0, 4.0, 0.21), (31.6, 4.0, 0.21), (31.6, 104.0, 0.21), (12.0, 104.0, 0.21)))          # 현관 마당(정면 ~ 첫 물벽 x 32.5 사이)
pv.quad(((-13.0, 124.4, 0.21), (31.0, 124.4, 0.21), (31.0, 127.6, 0.21), (-13.0, 127.6, 0.21)))    # 현관 길(북쪽 끝 → 테라스 계단)
pv.quad(((28.3, 104.0, 0.21), (31.6, 104.0, 0.21), (31.6, 124.4, 0.21), (28.3, 124.4, 0.21)))
pv.obj("PR_LF_Forecourt", GRAN)

# 띠살 처마(정문(y≈42) 북쪽 날개 앞): x 19~30.6, y 56~92, 높이 3.8
X0, X1, Y0, Y1, ZR = 19.0, 30.6, 56.0, 92.0, 3.8
roof, sal, cols = Mesh(), Mesh(), Mesh()
roof.box(((X0 + X1) / 2, (Y0 + Y1) / 2, ZR + 0.22), (X1 - X0, Y1 - Y0, 0.44))
y = Y0 + 0.3
while y < Y1:
    sal.box(((X0 + X1) / 2, y, ZR - 0.16), (X1 - X0 - 0.4, 0.1, 0.32)); y += 0.6
for x in (X0 + 1.6, X1 - 1.6):
    sal.box((x, (Y0 + Y1) / 2, ZR - 0.38), (0.14, Y1 - Y0 - 0.4, 0.12))
y = Y0 + 0.8
while y <= Y1 - 0.7:
    cols.box((X1 - 0.5, y, ZR / 2), (0.4, 0.4, ZR)); y += 6.6
roof.obj("PR_LF_CanopyRoof", CONC)
sal.obj("PR_LF_CanopySal", FIN)
cols.obj("PR_LF_CanopyColumns", CONC)

# 짐 보관함(처마 아래 북쪽): 2.2m 높이 보관함 벽 두 줄, 문은 0.5m 칸
lk, lkd = Mesh(), Mesh()
for (ya, yb) in ((79.5, 90.5),):
    lk.box((20.0, (ya + yb) / 2, 1.1), (1.0, yb - ya, 2.2))
    z = 0.15
    while z < 2.1:
        yy = ya + 0.05
        while yy < yb - 0.1:
            lkd.box((20.52, yy + 0.22, z + 0.22), (0.04, 0.44, 0.44)); yy += 0.5
        z += 0.5
lk.obj("PR_LF_LockerBody", METAL)
lkd.obj("PR_LF_LockerDoors", LOCKER)

# 여행 안내 카운터(처마 아래 가운데): 낮은 목재 카운터 + 한지 빛 상판 띠
ct, ctg = Mesh(), Mesh()
ct.box((21.0, 62.0, 0.55), (1.4, 7.0, 1.1))
ctg.box((21.0, 62.0, 1.13), (1.5, 7.1, 0.08))
ct.box((27.6, 64.0, 0.25), (0.5, 8.0, 0.5))          # 기다리는 손님 벤치
ct.obj("PR_LF_InfoCounter", WOOD)
ctg.obj("PR_LF_InfoTop", HANJI)

# 현관 표지 기둥(현관 길 시작점 두 곳): 띠살 핀을 두른 3.2m 기둥 + 꼭대기 한지 띠
tm, tmh = Mesh(), Mesh()
for (x, y) in ((30.6, 98.0), (29.0, 126.0)):
    tm.box((x, y, 1.5), (0.5, 0.5, 3.0))
    tmh.box((x, y, 3.2), (0.6, 0.6, 0.45))
tm.obj("PR_LF_Totems", CONC)
tmh.obj("PR_LF_TotemHanji", HANJI)
for i, y in enumerate((62.0, 74.0, 86.0)):
    ld = bpy.data.lights.new(f"NL_LF_{i}", 'POINT'); ld.energy = 300; ld.color = (1.0, 0.86, 0.66); ld.use_shadow = False
    lo = O.new(f"NL_LF_{i}", ld); lo.location = (25.0, y, ZR - 0.5); night.objects.link(lo)

# 웹·발표용 시점: 구역사 앞 거실 현관
cam = O.get("CAM_PR_LivingFoyer")
if cam is None:
    src = O["CAM_PR_Access"]; cam = src.copy(); cam.data = src.data.copy(); cam.name = "CAM_PR_LivingFoyer"
    for c in src.users_collection: c.objects.link(cam)
cam.location = (30.6, 47.0, 2.0)
cam.rotation_euler = (Vector((21.0, 80.0, 2.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 24
# 웹·발표용 시점: 오큘러스 서쪽 공항철도 코어(홀 안 눈높이)
cam = O.get("CAM_PR_OculusCore")
if cam is None:
    src = O["CAM_PR_Access"]; cam = src.copy(); cam.data = src.data.copy(); cam.name = "CAM_PR_OculusCore"
    for c in src.users_collection: c.objects.link(cam)
cam.location = (-166.0, -176.0, 18.3)
cam.rotation_euler = (Vector((-147.0, -152.0, 18.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 22
print("access plus:", len(coll.objects), "objects")
