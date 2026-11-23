"""
가구 2순위: 툇마루 벤치 · 조각보 러그 · 레일 파크 정자. pr_furniture_kr.py 다음에 실행. 여러 번 실행해도 됨.

  1) 툇마루 벤치: 등받이 벤치(P_BenchBack, 115개)는 띠살 등받이 툇마루 의자로, 등받이 없는 벤치(P_BenchOak, 59개)는
     널 마루 툇마루 벤치로 바꿈. 크기·방향은 그대로라 배치(점)는 건드리지 않고 원본만 바꿔 끼움.
  2) 조각보 러그: 홀 대청마루 10곳 밑(마루보다 60cm 넓게)과 맞이방 라운지 3곳에 조각보 문양 깔개.
  3) 정자: 레일 파크 잔디 위 4곳. 마루 높이 50cm, 둥근 기둥 넷, 낮은 우진각 지붕(짙은 기와색), 처마 밑 띠살.
웹 반영은 전체 내보내기(masters.glb + instances.json) 필요.
"""
import bpy, os
exec(open(__import__("os").path.join(__import__("os").path.dirname(bpy.data.filepath), "web", "tools", "kr_helpers.py")).read())
import random


def flat_mat(name, rgb, rough=0.7):
    m = M.get(name)
    if m is None:
        m = M.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m


# ---------------------------------------------------------------------------
# 1) 툇마루 벤치 원본 (기존 벤치와 같은 크기·축: 길이 x, 등받이 +y)
def toemaru_back(name):
    b = B([OAK, DARK])
    for i in range(5):                                   # 앉음판: 널 다섯 줄
        y = -0.22 + i * 0.1
        b.box((0, y, 0.43), (1.96, 0.088, 0.05), 0)
    b.box((0, -0.27, 0.41), (2.0, 0.06, 0.08), 1)        # 앞 귀틀
    for sx in (-1, 1):                                   # 다리 + 옆판
        b.box((sx * 0.92, 0.0, 0.2), (0.08, 0.5, 0.4), 1)
    b.box((0, 0.27, 0.66), (2.0, 0.05, 0.05), 1)         # 등받이 아래 띠
    b.box((0, 0.27, 0.9), (2.0, 0.06, 0.06), 1)          # 등받이 위 테
    for sx in (-1, 1): b.box((sx * 0.97, 0.27, 0.66), (0.06, 0.06, 0.5), 1)
    n = 19                                               # 띠살(세로살)
    for k in range(n):
        x = -0.9 + k * 1.8 / (n - 1)
        b.box((x, 0.27, 0.78), (0.022, 0.03, 0.22), 0)
    return b.done(name)


def toemaru(name):
    b = B([OAK, DARK])
    for i in range(6):
        y = -0.25 + i * 0.1
        b.box((0, y, 0.52), (2.37, 0.088, 0.06), 0)
    for sy in (-1, 1): b.box((0, sy * 0.27, 0.48), (2.41, 0.05, 0.1), 1)
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            b.box((sx * 1.1, sy * 0.22, 0.22), (0.09, 0.09, 0.44), 1)
    return b.done(name)


P_TB = toemaru_back("P_ToemaruBack")
P_TM = toemaru("P_Toemaru")
for o in (P_TB, P_TM): o.location = (0, 0, 0)
# 원본을 다시 만들면 예전 원본을 가리키던 참조가 끊기므로, 배치 오브젝트 이름으로 직접 지정
BACK = ("DB_Benches", "DC_Benches", "DP_Benches", "DX_Benches")       # 등받이 벤치였던 것
OAKB = ("DH_Benches", "DH_LibBenches", "UG3_Benches")                # 등받이 없는 벤치였던 것
swapped = []
for names, master in ((BACK, P_TB), (OAKB, P_TM)):
    for n in names:
        o = O.get(n)
        if o: o.modifiers[0].properties.inputs.Socket_1.value = master; swapped.append(n)

# ---------------------------------------------------------------------------
# 2) 조각보 러그: 나눌 때마다 비율을 조금씩 달리한 사각 조각들 + 사이 짙은 솔기
JOG = [flat_mat(f"MPR_Jogak_{i}", c) for i, c in enumerate([
    (0.72, 0.62, 0.46), (0.36, 0.5, 0.55), (0.75, 0.42, 0.32), (0.84, 0.76, 0.5), (0.45, 0.52, 0.36), (0.88, 0.84, 0.76), (0.55, 0.3, 0.32)])]
SEAM = flat_mat("MPR_Jogak_Seam", (0.25, 0.2, 0.18))


def jogakbo(name, W, D, seed):
    rnd = random.Random(seed)
    b = B(JOG + [SEAM])
    b.box((0, 0, 0.004), (W, D, 0.008), len(JOG))        # 솔기(바탕)
    cells = [(-W / 2, -D / 2, W / 2, D / 2)]
    out = []
    while cells:
        x0, y0, x1, y1 = cells.pop()
        w, h = x1 - x0, y1 - y0
        if max(w, h) < 0.7 or (max(w, h) < 1.4 and rnd.random() < 0.35):
            out.append((x0, y0, x1, y1)); continue
        t = rnd.uniform(0.32, 0.68)
        if w > h: xm = x0 + w * t; cells += [(x0, y0, xm, y1), (xm, y0, x1, y1)]
        else: ym = y0 + h * t; cells += [(x0, y0, x1, ym), (x0, ym, x1, y1)]
    last = -1
    for (x0, y0, x1, y1) in out:
        k = rnd.randrange(len(JOG))
        if k == last: k = (k + 1) % len(JOG)
        last = k
        b.box(((x0 + x1) / 2, (y0 + y1) / 2, 0.012), (x1 - x0 - 0.035, y1 - y0 - 0.035, 0.008), k)
    return b.done(name)


P_JA = jogakbo("P_Jogakbo_A", 5.2, 4.2, 7)
P_JB = jogakbo("P_Jogakbo_B", 3.6, 2.8, 11)
for o in (P_JA, P_JB): o.location = (0, 0, 0)
hall = []
for n in ("DH_Maru_A", "DH_Maru_B"):
    o = O[n]; me = o.data; r = me.attributes["rot"]
    for i, v in enumerate(me.vertices):
        p = o.matrix_world @ v.co
        hall.append(((p.x, p.y, 16.045), r.data[i].vector.z, 1.0))
placer("DH_Jogakbo", "PR_Det_Hall", P_JA, hall)
lounge = []
for n in ("DC_CT_2", "DC_CT_4", "DC_CT_6"):
    o = O[n]; me = o.data; r = me.attributes["rot"]
    for i, v in enumerate(me.vertices):
        p = o.matrix_world @ v.co
        lounge.append(((p.x, p.y, 8.645), r.data[i].vector.z, 1.0))
placer("DC_Jogakbo", "PR_Det_Concourse", P_JB, lounge)

# ---------------------------------------------------------------------------
# 3) 정자 (레일 파크 +16): 원점은 바닥 가운데
GIWA = flat_mat("MPR_Giwa", (0.24, 0.25, 0.27), 0.6)


def jeongja(name):
    b = B([OAK, DARK, GIWA, M["MPR_CF_Fin"]])
    S = 4.2; H = 0.5
    n = 14
    for i in range(n):                                   # 마루
        x = -S / 2 + (i + 0.5) * S / n
        b.box((x, 0, H - 0.04), (S / n - 0.012, S - 0.2, 0.08), 0)
    for sx in (-1, 1):
        b.box((sx * (S / 2 - 0.06), 0, H - 0.07), (0.12, S, 0.14), 1)
        b.box((0, sx * (S / 2 - 0.06), H - 0.07), (S, 0.12, 0.14), 1)
    b.box((0, 0, (H - 0.14) / 2), (S - 0.6, S - 0.6, H - 0.14), 1)   # 기단(그림자 속)
    for sx in (-1, 1):                                   # 둥근 기둥
        for sy in (-1, 1):
            b.cyl((sx * (S / 2 - 0.25), sy * (S / 2 - 0.25), H + 1.3), 0.12, 2.6, 0, seg=14)
            b.cyl((sx * (S / 2 - 0.25), sy * (S / 2 - 0.25), H + 0.04), 0.18, 0.08, 1, seg=14)   # 주춧돌 느낌
    zt = H + 2.6
    for sx in (-1, 1):                                   # 창방(기둥 위 보) + 처마 밑 띠살
        b.box((0, sx * (S / 2 - 0.25), zt + 0.1), (S - 0.3, 0.16, 0.22), 1)
        b.box((sx * (S / 2 - 0.25), 0, zt + 0.1), (0.16, S - 0.3, 0.22), 1)
    k = 0
    x = -S / 2 + 0.45
    while x < S / 2 - 0.4:
        for sy in (-1, 1):
            b.box((x, sy * (S / 2 - 0.25), zt - 0.15), (0.03, 0.05, 0.28), 3)
            b.box((sy * (S / 2 - 0.25), x, zt - 0.15), (0.05, 0.03, 0.28), 3)
        x += 0.18
    # 낮은 우진각 지붕: 처마 5.8m 정사각에서 용마루 1.4m로 오름 + 얇은 처마판
    E, R, z0, z1 = 2.9, 0.7, zt + 0.25, zt + 1.35
    bm = b.bm
    vs = [bm.verts.new(p) for p in ((-E, -E, z0), (E, -E, z0), (E, E, z0), (-E, E, z0), (-R, 0, z1), (R, 0, z1))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)):
        face = bm.faces.new([vs[i] for i in f]); face.material_index = 2
    under = bm.faces.new([vs[3], vs[2], vs[1], vs[0]]); under.material_index = 1
    b.box((0, 0, z0 - 0.06), (2 * E + 0.1, 2 * E + 0.1, 0.12), 1)
    b.box((0, 0, z1 + 0.05), (2 * R + 0.3, 0.22, 0.12), 2)                  # 용마루
    return b.done(name)


P_JJ = jeongja("P_Jeongja")
P_JJ.location = (0, 0, 0)
dg = bpy.context.evaluated_depsgraph_get()
want = [(-120.0, 120.0), (-60.0, 140.0), (-150.0, -280.0), (-60.0, -300.0)]
spots = []
for (x, y) in want:
    s = find_spot(x, y, 16.0, 3.0, 3.0, 0.0, reach=30, step=2.0)
    if s and all(math.dist(s, q) > 20 for q in spots): spots.append(s)
placer("PR_Park_Jeongja", "PR_Det_Plaza", P_JJ, [((sx, sy, 16.0), 0.0, 1.0) for (sx, sy) in spots])
# 정자마다 걸터앉은 두 사람
sit = []
for (sx, sy) in spots:
    sit += [((sx + 1.9, sy - 0.6, 16.52), -math.pi / 2, 1.0), ((sx - 0.6, sy - 1.9, 16.52), math.pi, 1.0)]
placer("PR_Park_JeongjaSit", "PR_Det_Plaza", O["PRA_Person_sit_4"], sit)
print({"swapped": swapped, "hall rugs": len(hall), "lounge rugs": len(lounge), "jeongja": spots})
