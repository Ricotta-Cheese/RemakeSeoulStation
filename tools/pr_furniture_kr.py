"""
가구·조명 1순위 정리: '서울의 거실 = 대청마루'. pr_living3.py 다음에 실행. 여러 번 실행해도 됨(원래 배치는 처음 실행 때 백업).

  1) 그늘 지붕 홀 거실 10곳: 서양식 소파·러그·커피테이블 → 대청마루 평상(보료·방석·소반) + 낮은 한지 병풍.
     소파에 앉아 있던 사람들은 마루 가장자리로 옮김.
  2) 맞이방 조명: 황동 링 펜던트 184개 → 달항아리 모양 한지 펜던트(격자 한 칸 걸러 92개).
  3) 흩어진 가구 정리: 혼자 떠 있던 의자 205개 숨김 → 레일 파크·광장 나무 그늘 아래 평상(소반)으로.
     수하물 카트 61대 → 코어·출입구 옆 카트 보관 줄로 모음. 광장 쓰레기통 44개 → 출입구·카페 옆 12개.
     겹치던 기둥형 가로등 51개 숨김(링 가로등으로 통일).
  4) 청사초롱(귀한 손님을 맞는 등): 홀 대계단 꼭대기·공항철도 코어 문·거실 현관·트랜짓 라운지·돌봄센터 코어 앞.
소품 원본은 PR_PropLib(P_Maru_A/B, P_Pyeongsang, P_Byeongpung, P_MoonPendant, P_Chorong),
배치는 기존과 같은 PRG_Place 점 구름(웹은 masters.glb + instances.json으로 GPU 인스턴싱). 웹 반영은 전체 내보내기 필요.
"""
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


def maru(name, W, D, cushions):
    """대청마루 평상: 높이 45cm. 마루널(우물마루 느낌의 널 줄) + 귀틀 + 다리 + 소반 (+보료·방석)"""
    mats = [OAK, DARK] + [FAB[c] for c in cushions]
    b = B(mats)
    H = 0.45
    n = int(W / 0.25)
    for i in range(n):                                   # 마루널
        x = -W / 2 + (i + 0.5) * W / n
        b.box((x, 0, H - 0.04), (W / n - 0.012, D - 0.16, 0.08), 0)
    for sy in (-1, 1): b.box((0, sy * (D / 2 - 0.05), H - 0.06), (W, 0.1, 0.12), 1)   # 귀틀
    for sx in (-1, 1): b.box((sx * (W / 2 - 0.05), 0, H - 0.06), (0.1, D, 0.12), 1)
    b.box((0, 0, H - 0.075), (0.08, D - 0.2, 0.06), 1)                               # 가운데 장귀틀
    for sx in (-1, 0, 1):                                                             # 다리
        for sy in (-1, 1):
            b.box((sx * (W / 2 - 0.12), sy * (D / 2 - 0.12), (H - 0.12) / 2), (0.12, 0.12, H - 0.12), 1)
    soban(b, H)
    if cushions:
        # 보료(긴 방석) — 뒤쪽 긴 변, 장침(긴 베개) 하나, 방석 세 장
        b.box((0, -(D / 2 - 0.45), H + 0.06), (W * 0.62, 0.7, 0.12), 2)
        b.box((0, -(D / 2 - 0.14), H + 0.2), (W * 0.42, 0.22, 0.24), 3 if len(cushions) > 1 else 2)
        for k, x in enumerate((-0.9, 0.0, 0.9)):
            b.box((x, D / 2 - 0.55, H + 0.04), (0.62, 0.62, 0.08), 2 + (k % len(cushions)))
    return b.done(name)


def byeongpung(name, panels=6, w=0.56, h=1.5, ang=24):
    """낮은 한지 병풍: 여섯 폭, 지그재그로 접힘. 원점은 가운데 바닥"""
    b = B([HANJI, DARK])
    a = math.radians(ang)
    x = -(panels * w * math.cos(a)) / 2
    for i in range(panels):
        rz = a if i % 2 == 0 else -a
        dx = w * math.cos(a)
        cx = x + dx / 2
        cy = (w * math.sin(a) / 2) * (1 if i % 2 == 0 else -1) * 0 + (0.0)
        b.box((cx, 0.0, 0.05 + h / 2), (w - 0.05, 0.02, h - 0.1), 0, rz=rz)
        b.box((cx, 0.0, 0.05 + h - 0.02), (w, 0.05, 0.05), 1, rz=rz)   # 위 테
        b.box((cx, 0.0, 0.07), (w, 0.05, 0.05), 1, rz=rz)               # 아래 테
        b.box((cx, 0.0, 0.05 + h * 0.18), (w, 0.04, 0.03), 1, rz=rz)    # 하단 머름띠
        x += dx
    return b.done(name)


def moon_pendant(name):
    """달항아리 한지 펜던트: 높이 약 0.95m, 원점은 바닥(기존 링 펜던트와 같은 기준). 줄은 위로 1.3m"""
    b = B([HANJI, DARK])
    prof = [(0.22, 0.0), (0.34, 0.08), (0.48, 0.3), (0.52, 0.45), (0.5, 0.58), (0.42, 0.74), (0.28, 0.86), (0.2, 0.92), (0.22, 0.95)]
    b.lathe(prof, 0)
    b.cyl((0, 0, 0.97), 0.1, 0.04, 1, seg=16)
    b.cyl((0, 0, 1.15), 0.012, 0.36, 1, seg=6)
    return b.done(name)


def chorong(name):
    """청사초롱(세움): 위는 푸른 비단, 아래는 붉은 비단. 검은 장대에 고리로 걸림. 원점은 바닥"""
    HB, HR = mat("MPD_Hanji_Blue"), mat("MPD_Hanji_Red")
    b = B([HB, HR, DARK, OAK])
    b.cyl((0, 0, 0.02), 0.22, 0.04, 2, seg=16)                 # 받침
    b.cyl((0, 0, 1.15), 0.025, 2.3, 2, seg=8)                  # 장대
    b.box((0.2, 0, 2.28), (0.42, 0.03, 0.03), 2)               # 팔
    cx = 0.38
    b.cyl((cx, 0, 2.16), 0.008, 0.2, 2, seg=6)                 # 고리 줄
    b.cyl((cx, 0, 2.05), 0.12, 0.04, 3, seg=8)                 # 위 뚜껑
    b.cyl((cx, 0, 1.92), 0.2, 0.22, 0, seg=8, r2=0.17)         # 푸른 비단(위)
    b.cyl((cx, 0, 1.62), 0.21, 0.38, 1, seg=8, r2=0.2)         # 붉은 비단(아래)
    b.cyl((cx, 0, 1.41), 0.13, 0.04, 3, seg=8)                 # 아래 받침
    b.cyl((cx, 0, 1.33), 0.02, 0.12, 0, seg=6)                 # 술
    return b.done(name)


P_MARU_A = maru("P_Maru_A", 4.0, 3.0, ("Teal", "Mustard"))
P_MARU_B = maru("P_Maru_B", 4.0, 3.0, ("Terra", "Ink"))
P_PYEONG = maru("P_Pyeongsang", 2.8, 2.0, ())
P_SCREEN = byeongpung("P_Byeongpung")
P_MOON = moon_pendant("P_MoonPendant")
P_CHORONG = chorong("P_Chorong")
for o in (P_MARU_A, P_MARU_B, P_PYEONG, P_SCREEN, P_MOON, P_CHORONG):
    o.location = (0, 0, 0)

# ---------------------------------------------------------------------------
# 배치 도구 (PRG_Place: 점 + rot(오일러) + scl)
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
# ---------------------------------------------------------------------------
# 1) 홀 거실 10곳: 러그 자리에 마루, 뒤에 병풍
rugs = []
for n in ("DH_Rug_0", "DH_Rug_1", "DH_Rug_2", "DH_Rug_3"):
    rugs += [(co, rot.z) for (co, rot, s) in orig_points(O[n])]
for n in ("DH_Rug_0", "DH_Rug_1", "DH_Rug_2", "DH_Rug_3", "DH_Sofa_teal", "DH_Sofa_mustard", "DH_Sofa_terra", "DH_Sofa_ink", "DH_CoffeeTables"):
    hide(n)
ma, mb, scr = [], [], []
for i, (co, rz) in enumerate(rugs):
    (ma if i % 2 == 0 else mb).append(((co.x, co.y, 16.0), rz, 1.0))
    R = Matrix.Rotation(rz, 3, 'Z')
    sp = Vector((co.x, co.y, 16.0)) + R @ Vector((0, -2.25, 0))
    scr.append(((sp.x, sp.y, 16.0), rz, 1.0))
placer("DH_Maru_A", "PR_Det_Hall", P_MARU_A, ma)
placer("DH_Maru_B", "PR_Det_Hall", P_MARU_B, mb)
placer("DH_Byeongpung", "PR_Det_Hall", P_SCREEN, scr)
# 소파에 앉아 있던 사람 → 마루 가장자리(밖을 보고 걸터앉음)
moved = 0
for k in range(6):
    o = O.get(f"DH_Sit_{k}")
    if not o: continue
    pts = []
    for (co, rot, s) in orig_points(o):
        near = min(rugs, key=lambda r: (Vector((r[0].x, r[0].y)) - Vector((co.x, co.y))).length)
        c0, rz = near
        d = Vector((co.x - c0.x, co.y - c0.y, 0))
        if d.length < 4.6:
            l = Matrix.Rotation(-rz, 3, 'Z') @ d
            if abs(l.x) / 2.0 > abs(l.y) / 1.5:
                l = Vector((math.copysign(1.85, l.x), max(-1.2, min(1.2, l.y)), 0)); face = math.atan2(0, math.copysign(1, l.x))
            else:
                l = Vector((max(-1.7, min(1.7, l.x)), math.copysign(1.35, l.y), 0)); face = math.atan2(math.copysign(1, l.y), 0)
            p = Vector((c0.x, c0.y, 0)) + Matrix.Rotation(rz, 3, 'Z') @ l
            pts.append(((p.x, p.y, 16.47), rz + face - math.pi / 2, s)); moved += 1
        else:
            pts.append(((co.x, co.y, co.z), rot.z, s))
    set_points(o, pts)
report["hall maru"] = len(rugs); report["sitters moved"] = moved

# ---------------------------------------------------------------------------
# 2) 맞이방: 링 펜던트 → 달항아리 한지 펜던트, 한 칸 걸러
pr = O["DC_PendantRings"]
pts = orig_points(pr)
xs = sorted(set(round(p[0].x, 1) for p in pts)); ys = sorted(set(round(p[0].y, 1) for p in pts))
xi = {x: i for i, x in enumerate(xs)}; yi = {y: i for i, y in enumerate(ys)}
keep = [((p.x, p.y, p.z), r.z, 1.25) for (p, r, s) in pts if (xi[round(p.x, 1)] + yi[round(p.y, 1)]) % 2 == 0]
if len(keep) < 40: keep = [((p.x, p.y, p.z), r.z, 1.0) for i, (p, r, s) in enumerate(pts) if i % 2 == 0]
pr.modifiers[0].properties.inputs.Socket_1.value = P_MOON
set_points(pr, keep)
report["moon pendants"] = len(keep)

# ---------------------------------------------------------------------------
# 3) 흩어진 의자·가로등 숨김 → 나무 그늘 평상
for n in ("PR_Life_Chairs", "PR_Life_Chairs_Plaza", "PR_Life_Lamps"): hide(n)
dg = bpy.context.evaluated_depsgraph_get()
trees = []
for inst in dg.object_instances:
    if inst.is_instance and inst.parent and inst.parent.original.name in ("PR_Park_Trees", "PR_Park_Trees_Ext", "PR_Grove_Trees"):
        trees.append(inst.matrix_world.translation.copy())
picked = []
for t in sorted(trees, key=lambda v: (round(v.y / 37), v.x)):
    zf = 16.0 if t.z > 10 else 0.2
    if any((t - p).length < (30 if zf > 10 else 26) for p in picked): continue
    for (ox, oy) in ((3.6, 0), (-3.6, 0), (0, 3.6), (0, -3.6)):
        x, y = t.x + ox, t.y + oy
        if clear(x, y, zf, 1.5, 1.1, 0.0, top=1.6):
            picked.append(Vector((t.x, t.y, t.z)))
            report.setdefault("pyeongsang", []).append((x, y, zf))
            break
    if len(report.get("pyeongsang", [])) >= 34: break
ps = [((x, y, z), (0.0 if i % 2 else math.pi / 2), 1.0) for i, (x, y, z) in enumerate(report.get("pyeongsang", []))]
placer("PR_Life_Pyeongsang", "PR_Det_Plaza", P_PYEONG, ps)
# 평상 셋 중 하나에 걸터앉은 사람
sit = []
for i, ((x, y, z), rz, s) in enumerate(ps):
    if i % 3: continue
    R = Matrix.Rotation(rz, 3, 'Z')
    for (lx, ly, f) in ((0.6, 1.05, math.pi / 2), (-0.5, -1.05, -math.pi / 2)):
        p = Vector((x, y, 0)) + R @ Vector((lx, ly, 0))
        sit.append(((p.x, p.y, z + 0.47), rz + f - math.pi / 2, 1.0))
placer("PR_Life_PyeongSit", "PR_Det_Plaza", O["PRA_Person_sit_2"], sit)
report["pyeongsang"] = len(ps)

# 카트 보관 줄: (원래 배치 오브젝트, [(목표 x, y, 층 z, 줄 방향 rz)])
CORRAL = {
    "DC_Trolleys": [(-141.0, -160.0, 8.6, 0.0), (-28.0, -118.0, 8.6, 0.0)],
    "DH_Trolleys": [(-140.0, -160.0, 16.0, 0.0), (-24.0, -150.0, 16.0, 0.0)],
    "UG3_Trolleys": [(-147.0, -140.0, -5.8, math.pi / 2), (62.0, -113.0, -5.8, math.pi / 2)],
    "DB_Trolley": [(120.0, -50.0, 5.0, 0.0)],
    "DX_Trolley": [(42.0, -150.0, 5.0, 0.0)],
}
for n, spots in CORRAL.items():
    o = O.get(n)
    if not o: continue
    total = len(orig_points(o))
    per = math.ceil(total / len(spots))
    pts = []
    for (x, y, z, rz) in spots:
        cnt = min(per, total - len(pts))
        rows = 2 if cnt > 6 else 1
        L = 0.4 * math.ceil(cnt / rows)
        s = find_spot(x, y, z, 0.6 * rows, L / 2 + 0.6, rz, reach=12) or (x, y)
        R = Matrix.Rotation(rz, 3, 'Z')
        for k in range(cnt):
            row, col = k % rows, k // rows
            l = Vector(((row - (rows - 1) / 2) * 0.85, -L / 2 + col * 0.4, 0))
            p = Vector((s[0], s[1], 0)) + R @ l
            pts.append(((p.x, p.y, z), rz, 1.0))
    set_points(o, pts)
    report[n] = (total, [tuple(round(c) for c in sp[:2]) for sp in spots])

# 광장 쓰레기통: 출입구·카페·장터 옆 12곳만
ANCH = [(92, 47), (92, 20), (68, 100), (70, 136), (48, -28), (22, -104), (106, 30), (106, -36), (99, -128), (31, 70), (31, 12), (56, -150)]
bins = orig_points(O["DP_Bins"])
keepb, used = [], set()
for a in ANCH:
    j = min((k for k in range(len(bins)) if k not in used), key=lambda k: (Vector((bins[k][0].x, bins[k][0].y)) - Vector(a)).length)
    used.add(j); p, r, s = bins[j]; keepb.append(((p.x, p.y, p.z), r.z, s))
set_points(O["DP_Bins"], keepb)
report["bins"] = len(keepb)

# ---------------------------------------------------------------------------
# 4) 청사초롱
hall_ch = [((-18.0, -96.0, 16.0), math.pi, 1.0), ((-18.0, -114.0, 16.0), math.pi, 1.0),
           ((-141.4, -148.4, 16.0), 0.0, 1.0), ((-141.4, -155.6, 16.0), 0.0, 1.0)]
out_ch = [((30.9, 57.0, 0.21), 0.0, 1.0), ((30.9, 91.0, 0.21), 0.0, 1.0),
          ((30.6, 22.6, 0.3), 0.0, 1.0), ((30.6, 27.4, 0.3), 0.0, 1.0),
          ((49.0, 170.4, 0.2), math.pi / 2, 1.0), ((55.0, 170.4, 0.2), math.pi / 2, 1.0)]
placer("DH_Chorong", "PR_Det_Hall", P_CHORONG, hall_ch)
placer("DP_Chorong", "PR_Det_Plaza", P_CHORONG, out_ch)
print(report)
