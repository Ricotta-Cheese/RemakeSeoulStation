"""
'서울의 거실' 콘텐츠 추가 + 환승 마당 무대 정리. pr_access2.py 다음에 실행. 여러 번 실행해도 됨.

  1) 지역 쇼룸 "오늘의 기차 여행지"(그늘 지붕 홀 +16, 오큘러스 북쪽): KTX로 갈 수 있는 지역을 주마다 바꿔 소개하는
     낮은 띠살 부스 6칸 + 바닥 황동 노선 지도. 문제 ③(보여주기) — 홀의 기존 거실·오큘러스를 가리지 않게 낮게(3.2m).
  2) 트랜짓 라운지(구역사 남쪽 날개 앞, 지상): 이른 도착·늦은 비행기 손님을 위한 샤워·환복·쉼. 거실 현관(짐 보관·안내) 옆.
  3) 기차 전망대(레일 파크 동쪽 확장 데크 남쪽 끝 +16): 선로가 다시 드러나는 곳을 내려다보는 3단 목재 계단석 + 띠살 그늘막.
  4) 환승 마당 무대 정리: 튀던 목재 무대·뒷벽 루버·떠 있는 간판을 숨기고, 바닥과 같은 높이의 짙은 석재 '무대 마당'과
     낮은 석재 벤치로. 예약제 행사는 그대로 이곳에서.
결과: 04_Proposal/PR_Living (+ PR_NightLights/NL_Living). 웹으로는 canopy_changho.glb에 함께(숨긴 무대는 changho.js OLD 목록).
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


coll = fresh("PR_Living", C["04_Proposal"])
night = fresh("NL_Living", C["PR_NightLights"])


def flat_mat(name, rgb, rough=0.6, metal=0.0):
    m = M.get(name)
    if m is None:
        m = M.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m


CONC, FIN, GLASS, HANJI = M["MPR_CF_Concrete"], M["MPR_CF_Fin"], M["MPR_CC_Glass"], M["MPR_CH_Hanji"]
WOOD = M.get("MPR_Access_Wood") or flat_mat("MPR_Access_Wood", (0.55, 0.38, 0.22))
STONE_D = flat_mat("MPR_Living_StageStone", (0.32, 0.31, 0.3), 0.7)
STONE_L = M.get("MPR_Granite_Light") or flat_mat("MPR_Living_StoneLight", (0.78, 0.76, 0.72))
BRASS = flat_mat("MPR_Living_Brass", (0.78, 0.6, 0.3), 0.35, 0.8)
FROST = flat_mat("MPR_Living_Frost", (0.9, 0.9, 0.88), 0.3)
# 지역 색(쇼룸 부스 앞판): 강원 청록 · 충청 쑥 · 전라 황토 · 경상 감 · 제주 현무 · 수도권 먹
REG = [flat_mat(f"MPR_Living_Region{i}", c, 0.6) for i, c in enumerate(
    [(0.22, 0.5, 0.52), (0.5, 0.58, 0.32), (0.76, 0.56, 0.28), (0.8, 0.4, 0.24), (0.3, 0.3, 0.32), (0.18, 0.22, 0.3)])]


class Mesh:
    def __init__(self): self.bm = bmesh.new()

    def box(self, c, s, rz=0.0):
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*s, 1)))

    def quad(self, pts):
        self.bm.faces.new([self.bm.verts.new(p) for p in pts])

    def disc(self, c, r, seg=24):
        v0 = self.bm.verts.new(c)
        rim = [self.bm.verts.new((c[0] + r * math.cos(2 * math.pi * i / seg), c[1] + r * math.sin(2 * math.pi * i / seg), c[2])) for i in range(seg)]
        for i in range(seg): self.bm.faces.new((v0, rim[i], rim[(i + 1) % seg]))

    def obj(self, name, mat):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        me.materials.append(mat)
        o = O.new(name, me); coll.objects.link(o)
        return o


def light(name, loc, e=300):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = e; ld.color = (1.0, 0.86, 0.66); ld.use_shadow = False
    lo = O.new(name, ld); lo.location = loc; night.objects.link(lo)


# ---------------------------------------------------------------------------
# 1) 지역 쇼룸 (홀 +16, x -140~-80, y -40~-24), 부스는 남쪽(홀 가운데·오큘러스)을 봄
Z = 16.0
base, wall, fins, band, cnt, lid = Mesh(), Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
base.box((-110.0, -32.0, Z + 0.08), (60.0, 14.0, 0.16))
fronts = [Mesh() for _ in REG]
for i in range(6):
    cx = -135.0 + i * 10.0          # 부스 폭 8m, 사이 2m
    wall.box((cx, -27.0, Z + 1.6), (8.0, 0.3, 3.2))                    # 뒷벽
    for k in range(15):                                                 # 뒷벽 앞 띠살 핀
        fins.box((cx - 3.6 + k * 0.514, -27.4, Z + 1.6), (0.08, 0.3, 3.0))
    for sx in (-1, 1):                                                  # 옆 칸막이(낮게)
        wall.box((cx + sx * 3.9, -30.0, Z + 1.1), (0.2, 6.0, 2.2))
    band.box((cx, -30.0, Z + 3.1), (8.0, 6.0, 0.12))                    # 한지 처마 판(밤에 빛남)
    lid.box((cx, -30.0, Z + 3.26), (8.2, 6.2, 0.2))
    cnt.box((cx, -32.4, Z + 0.5), (6.0, 0.8, 1.0))                      # 진열 카운터
    fronts[i].box((cx, -32.82, Z + 0.5), (6.0, 0.04, 0.9))              # 지역 색 앞판
    light(f"NL_LV_Show_{i}", (cx, -30.0, Z + 2.8), 220)
base.obj("PR_LV_ShowBase", STONE_L)
wall.obj("PR_LV_ShowWalls", CONC)
fins.obj("PR_LV_ShowFins", FIN)
band.obj("PR_LV_ShowHanji", HANJI)
lid.obj("PR_LV_ShowLid", CONC)
cnt.obj("PR_LV_ShowCounters", WOOD)
for i, f in enumerate(fronts): f.obj(f"PR_LV_ShowFront_{i}", REG[i])
# 바닥 황동 노선 지도: 서울에서 갈라져 나가는 다섯 줄과 역 점
mp = Mesh()
LINES = [[(-140, -44), (-110, -44), (-80, -44)],
         [(-110, -44), (-125, -50), (-140, -52)], [(-110, -44), (-95, -50), (-82, -54)],
         [(-110, -44), (-104, -52)], [(-110, -44), (-118, -54)]]
for line in LINES:
    for a, b in zip(line, line[1:]):
        a3, b3 = Vector((*a, Z + 0.03)), Vector((*b, Z + 0.03))
        d = b3 - a3; s = Vector((-d.y, d.x, 0)).normalized() * 0.18
        mp.quad((a3 - s, b3 - s, b3 + s, a3 + s))
    for p in line[1:]: mp.disc((*p, Z + 0.035), 0.55)
mp.disc((-110, -44, Z + 0.04), 0.9)
mp.obj("PR_LV_RouteMap", BRASS)

# ---------------------------------------------------------------------------
# 2) 트랜짓 라운지 (구역사 남쪽 날개 앞, x 17~30, y 20~30, 지상). 문은 동쪽(한 줄 길 x 32)
X0, X1, Y0, Y1, H = 17.0, 30.0, 20.0, 30.0, 3.6
tl, tg, tf, th, tr = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
tl.box(((X0 + X1) / 2, (Y0 + Y1) / 2, 0.15), (X1 - X0, Y1 - Y0, 0.3))                 # 바닥
tg.box(((X0 + X1) / 2, (Y0 + Y1) / 2, 0.3 + H / 2), (X1 - X0 - 0.4, Y1 - Y0 - 0.4, H))  # 반투명 벽(샤워·환복이라 간유리)
for (ax, ay, bx, by, n) in ((X0, Y0, X1, Y0, 26), (X0, Y1, X1, Y1, 26), (X1, Y0, X1, Y1, 20)):
    for k in range(n + 1):
        t = k / n; x = ax + (bx - ax) * t; y = ay + (by - ay) * t
        if bx == X1 and ax == X1 and abs(y - 25.0) < 1.0: continue      # 동쪽 문
        out = Vector((0, -0.12, 0)) if ay == Y0 and by == Y0 else Vector((0, 0.12, 0)) if ay == Y1 else Vector((0.12, 0, 0))
        tf.box(Vector((x, y, 0.3 + H / 2)) + out, (0.08 if ax != bx else 0.3, 0.3 if ax != bx else 0.08, H))
th.box(((X0 + X1) / 2, (Y0 + Y1) / 2, 0.3 + H + 0.3), (X1 - X0 - 0.2, Y1 - Y0 - 0.2, 0.6))  # 한지 띠
tr.box(((X0 + X1) / 2, (Y0 + Y1) / 2, 0.3 + H + 0.8), (X1 - X0 + 1.2, Y1 - Y0 + 1.2, 0.4))  # 지붕(처마 0.6m)
tl.obj("PR_LV_TransitFloor", STONE_L)
tg.obj("PR_LV_TransitWalls", FROST)
tf.obj("PR_LV_TransitFins", FIN)
th.obj("PR_LV_TransitHanji", HANJI)
tr.obj("PR_LV_TransitRoof", CONC)
tp = Mesh(); tp.quad(((30.0, 24.7, 0.24), (31.7, 24.7, 0.24), (31.7, 25.3, 0.24), (30.0, 25.3, 0.24)))
tp.obj("PR_LV_TransitTactile", M["MPR_Access_Tactile"])
light("NL_LV_Transit", (23.5, 25.0, 3.4), 400)

# ---------------------------------------------------------------------------
# 3) 기차 전망대 (동쪽 확장 데크 남쪽 끝 +16, x 3~17, y -329~-314). 남쪽 선로를 봄
DZ = 16.0
st, sg, sp = Mesh(), Mesh(), Mesh()
for k, (y0, y1) in enumerate(((-327.5, -323.5), (-323.5, -319.5), (-319.5, -315.5))):
    zt = DZ + 0.5 * (k + 1)
    st.box((10.0, (y0 + y1) / 2, (DZ + zt) / 2), (14.0, y1 - y0, zt - DZ))                 # 계단석(목재)
sg.box((10.0, -328.6, DZ + 0.5), (14.0, 0.5, 1.0))                                      # 맨 앞 낮은 턱
# 띠살 그늘막: 뒤쪽 두 단 위, 기둥 4개
for x in (3.6, 16.4):
    for y in (-322.0, -315.8):
        sp.box((x, y, DZ + 1.5 + 1.5), (0.35, 0.35, 3.0 + 1.0))
sp.box((10.0, -318.9, DZ + 5.0), (13.6, 7.0, 0.3))
fn = Mesh()
x = 3.5
while x < 16.6:
    fn.box((x, -318.9, DZ + 4.72), (0.1, 6.8, 0.26)); x += 0.6
st.obj("PR_LV_TrainSteps", WOOD)
sg.obj("PR_LV_TrainKerb", CONC)
sp.obj("PR_LV_TrainShade", CONC)
fn.obj("PR_LV_TrainShadeSal", FIN)
# 전망대 안내판(작은 출발 안내 화면 자리) + 한지 등
sb, sbh = Mesh(), Mesh()
sb.box((17.6, -317.0, DZ + 1.1), (0.3, 3.0, 2.2))
sbh.box((17.6, -317.0, DZ + 2.4), (0.36, 3.0, 0.3))
sb.obj("PR_LV_TrainSign", CONC)
sbh.obj("PR_LV_TrainSignHanji", HANJI)
light("NL_LV_Train", (10.0, -318.9, DZ + 4.4), 350)

# ---------------------------------------------------------------------------
# 4) 환승 마당 무대 정리
for n in ("PR_EV_Stage", "PR_EV_StageSteps", "PR_EV_Backstage", "PR_EV_Louvres", "PR_EV_Sign", "PR_EV_SignEN"):
    o = O.get(n)
    if o: o.hide_viewport = True; o.hide_render = True; o.hide_set(True)
sf, se, sbn = Mesh(), Mesh(), Mesh()
# 바닥과 같은 높이(0.22)의 짙은 석재 무대 마당 + 황동 테두리
sf.quad(((88.0, -52.0, 0.22), (106.0, -52.0, 0.22), (106.0, -26.0, 0.22), (88.0, -26.0, 0.22)))
for (a, b) in (((88.0, -52.0), (106.0, -52.0)), ((106.0, -52.0), (106.0, -26.0)), ((106.0, -26.0), (88.0, -26.0)), ((88.0, -26.0), (88.0, -52.0))):
    a3, b3 = Vector((*a, 0.235)), Vector((*b, 0.235)); d = b3 - a3; s = Vector((-d.y, d.x, 0)).normalized() * 0.12
    se.quad((a3 - s, b3 - s, b3 + s, a3 + s))
# 낮은 석재 벤치 두 줄(무대를 보는 방향, 평소엔 그냥 쉼터)
for y in (-46.0, -32.0):
    sbn.box((82.0, y, 0.45), (1.2, 8.0, 0.45))
sf.obj("PR_LV_StageFloor", STONE_D)
se.obj("PR_LV_StageEdge", BRASS)
sbn.obj("PR_LV_StageBenches", STONE_L)

# 시점: 지역 쇼룸, 기차 전망대
for name, loc, tgt, lens in (("CAM_PR_Hall_Showroom", (-124.0, -60.0, 17.7), (-112.0, -30.0, 17.6), 24),
                             ("CAM_PR_TrainDeck", (13.0, -308.0, 20.5), (6.0, -350.0, 8.0), 24)):
    cam = O.get(name)
    if cam is None:
        src = O["CAM_PR_Access"]; cam = src.copy(); cam.data = src.data.copy(); cam.name = name
        for c in src.users_collection: c.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
print("living:", len(coll.objects), "objects")
