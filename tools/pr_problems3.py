"""
문제점 5개 → 3개('거실'의 세 가지 문제)로 다시 묶는 스크립트. 여러 번 실행해도 됨.

  ① 주인 없는 광장   = P1(노숙·음주) + P2(전도·집회)        배지: P1_Badge
  ② 끊긴 환승 길     = P3(옆으로·도로) + P4(위아래로·보행 약자) + P5(땅속에서·지하 미로)   배지: P3_Badge
  ③ 지나치기만 하는 역 = P6(새로 만듦)                        배지: P6_Badge

  - P2·P4·P5의 배지(기둥·번호판)는 숨김. 위치 태그는 '노숙 ·', '옆으로 ·' 같은 머리말을 붙여 남김.
  - P4는 옛 '철도 동서 단절' 표시를 지우고 '보행 약자 장애물'(계단·단차·막힌 승하차장)로 새로 만듦.
  - P6: 공항철도에서 올라와 맞이방을 지나 그대로 도시로 빠져나가는 흐름 화살표 + 맞이방·구역사·공항철도 표시.
  - 카메라 CAM_P6_Pass 추가.
좌표는 Blender(z-up). 웹 = (x, z, -y).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

C = bpy.data.collections
O = bpy.data.objects
PROB = C["03_Problems"]


def coll(name, old=None):
    if old and old in C and name not in C:
        C[old].name = name
    c = C.get(name)
    if c is None:
        c = C.new(name); PROB.children.link(c)
    return c


def drop(o):
    d = o.data
    O.remove(o, do_unlink=True)
    if d is not None and getattr(d, "users", 1) == 0:
        if isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)
        elif isinstance(d, bpy.types.Curve): bpy.data.curves.remove(d)


def hide(o, h=True):
    o.hide_viewport = h; o.hide_render = h
    o.hide_set(h) if o.name in bpy.context.view_layer.objects else None


def mat_copy(src, name, rgb):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials[src].copy(); m.name = name
    for n in m.node_tree.nodes:
        if n.type == 'EMISSION':
            n.inputs['Color'].default_value = (*rgb, 1)
    return m


def mesh_obj(name, bm, mat, c):
    if name in O: drop(O[name])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = O.new(name, me); c.objects.link(o)
    return o


def ring_bm(cx, cy, z, rx, ry, w=0.8, seg=96, dash=False):
    bm = bmesh.new()
    for i in range(seg):
        if dash and i % 2: continue
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        pts = []
        for a in (a0, a1):
            ca, sa = math.cos(a), math.sin(a)
            pts.append(((cx + (rx - w / 2) * ca, cy + (ry - w / 2) * sa, z), (cx + (rx + w / 2) * ca, cy + (ry + w / 2) * sa, z)))
        v = [bm.verts.new(pts[0][0]), bm.verts.new(pts[0][1]), bm.verts.new(pts[1][1]), bm.verts.new(pts[1][0])]
        bm.faces.new(v)
    return bm


def disc_bm(cx, cy, z, rx, ry, seg=64):
    bm = bmesh.new()
    c0 = bm.verts.new((cx, cy, z))
    rim = [bm.verts.new((cx + rx * math.cos(2 * math.pi * i / seg), cy + ry * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
    for i in range(seg): bm.faces.new((c0, rim[i], rim[(i + 1) % seg]))
    return bm


def wall_arc_bm(cx, cy, r, h, a0, a1, seg=24, z0=0.2):
    bm = bmesh.new()
    lo, hi = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        lo.append(bm.verts.new((*p, z0))); hi.append(bm.verts.new((*p, z0 + h)))
    for i in range(seg): bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
    return bm


def leader(name, x, y, z0, z1, mat, c):
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((x - 0.25, y, z0), (x + 0.25, y, z0), (x + 0.25, y, z1), (x - 0.25, y, z1))]
    bm.faces.new(v)
    return mesh_obj(name, bm, mat, c)


def text_width(t):
    # dimensions·bound_box는 글자를 바꾼 직후 갱신이 늦어서, 평가된 메시에서 직접 폭을 잼
    bpy.context.view_layer.update()
    ev = t.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh(); xs = [v.co.x for v in me.vertices]; ev.to_mesh_clear()
    return (max(xs) - min(xs)) * t.scale.x if xs else t.dimensions.x


def set_tag_text(key, text):
    """기존 위치 태그(PS_key_*)의 글자와 판 폭을 바꿈"""
    t = O.get(f"PS_{key}_Text")
    if not t: return
    t.data.body = text
    w = text_width(t) + 7
    for part in ("Plate", "Acc"):
        p = O.get(f"PS_{key}_{part}")
        if not p: continue
        for v in p.data.vertices: v.co.x = math.copysign(w / 2, v.co.x)


def make_tag(key, pos, text, line_mat, c, ground=0.4):
    """PS_1_0 태그를 본떠 새 위치 태그를 만듦"""
    for n in [f"PS_{key}_{s}" for s in ("Tag", "Plate", "Acc", "Text", "Leader")]:
        if n in O: drop(O[n])
    src = O["PS_1_0_Tag"]
    tag = src.copy(); tag.name = f"PS_{key}_Tag"; tag.location = pos; c.objects.link(tag)
    for part in ("Plate", "Acc", "Text"):
        s = O[f"PS_1_0_{part}"]
        o = s.copy(); o.data = s.data.copy(); o.name = f"PS_{key}_{part}"
        o.parent = tag; o.matrix_parent_inverse = s.matrix_parent_inverse.copy()
        c.objects.link(o)
        if part == "Acc": o.data.materials[0] = line_mat
        o.hide_render = s.hide_render
    set_tag_text(key, text)
    leader(f"PS_{key}_Leader", pos[0], pos[1], ground, pos[2] - 5, line_mat, c)
    return tag


def set_badge(p, num, title):
    O[f"{p}_Num"].data.body = num
    t = O[f"{p}_Title"]; t.data.body = title
    right = 10.85 + text_width(t) + 4.15
    for part in ("Plate", "Accent"):
        for v in O[f"{p}_{part}"].data.vertices:
            if v.co.x > 0: v.co.x = right


def make_badge(p, src, pos, num, title, line_mat, c):
    for n in [o.name for o in O if o.name.startswith(p + "_") and o.name.split("_")[1] in ("Badge", "Plate", "Accent", "NumDisc", "Title", "Num", "Pole", "PinBase")]:
        drop(O[n])
    b = O[f"{src}_Badge"].copy(); b.name = f"{p}_Badge"; b.location = pos; c.objects.link(b)
    for part in ("Plate", "Accent", "NumDisc", "Title", "Num"):
        s = O[f"{src}_{part}"]
        o = s.copy(); o.data = s.data.copy(); o.name = f"{p}_{part}"
        o.parent = b; o.matrix_parent_inverse = s.matrix_parent_inverse.copy(); c.objects.link(o)
        if part in ("Accent", "NumDisc"): o.data.materials[0] = line_mat
    set_badge(p, num, title)
    # 기둥(땅 → 번호판 아래)과 바닥 핀
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.45, radius2=0.45, depth=pos[2] - 16,
                          matrix=Matrix.Translation((pos[0], pos[1], (pos[2] - 16) / 2)))
    mesh_obj(f"{p}_Pole", bm, line_mat, c)
    mesh_obj(f"{p}_PinBase", disc_bm(pos[0], pos[1], 0.7, 3, 3), line_mat, c)


# ---------------------------------------------------------------------------
# ① 주인 없는 광장 = P1 + P2
set_badge("P1", "1", "주인 없는 광장")
for n in ("P2_Pole", "P2_PinBase", "P2_Badge", "P2_Plate", "P2_Accent", "P2_NumDisc", "P2_Title", "P2_Num"):
    if n in O: hide(O[n])
set_tag_text("1_0", "노숙 · 광장 북측, 구역사 옆")
set_tag_text("1_1", "노숙 · 지하보도 입구 주변")
set_tag_text("1_2", "노숙 · 지하 출입구, 신역사 정문 앞")
set_tag_text("2_3", "집회 · 구역사 앞 광장 중앙")
set_tag_text("2_4", "집회 · 신역사 정문 앞 광장")

# ② 끊긴 환승 길 = P3 + P4 + P5
set_badge("P3", "2", "끊긴 환승 길")
set_tag_text("3_5", "옆으로 · 한강대로와 도로 가운데 정류장")
for p in ("P5",):
    for n in ("Pole", "PinBase", "Badge", "Plate", "Accent", "NumDisc", "Title", "Num"):
        if f"{p}_{n}" in O: hide(O[f"{p}_{n}"])
set_tag_text("5_9", "땅속에서 · 지하 1층 대합실")
set_tag_text("5_10", "땅속에서 · 1·4호선 환승통로")
# '옆으로' 태그와 겹치지 않게 '지하 1층 대합실' 태그를 위로 올림
O["PS_5_9_Tag"].location.z = 31.0
for v in O["PS_5_9_Leader"].data.vertices:
    if v.co.z > 1: v.co.z = 26.0

# P4: 옛 '철도 동서 단절' 지우고 '위아래로 끊긴 길(보행 약자)'로
P4 = coll("P4_Vertical_Barrier", old="P4_Rail_Severance")
for o in list(P4.objects): drop(o)
L4 = bpy.data.materials["MP4_Line"]
F4 = bpy.data.materials["MP4_Fence"]
H4 = mat_copy("MP1_Heat", "MP4_Heat", (0.5, 0.3, 0.92))
BARRIERS = [   # (키, 중심, 반지름, 태그 높이, 글)
    ("4_20", (12.0, -118.0), 16.0, 24.0, "위아래로 · 정문은 계단과 에스컬레이터뿐"),
    ("4_21", (14.0, -30.0), 11.0, 19.0, "위아래로 · 맞이방까지 8m를 계단으로"),
    ("4_22", (42.0, -136.0), 7.0, 15.0, "교통약자 승하차장 · 펜스로 막혀 있어요"),
]
for i, (key, (x, y), r, tz, text) in enumerate(BARRIERS):
    mesh_obj(f"P4_Heat_{i}", disc_bm(x, y, 0.45, r, r), H4, P4)
    mesh_obj(f"P4_Ring_{i}", ring_bm(x, y, 0.5, r, r), L4, P4)
    mesh_obj(f"P4_Wall_{i}", wall_arc_bm(x, y, r, 5.0, math.radians(-20), math.radians(200)), F4, P4)
    make_tag(key, (x, y, tz), text, L4, P4)

# ③ 지나치기만 하는 역 (새로)
P6 = coll("P6_Station_Passthrough")
for o in list(P6.objects): drop(o)
RGB6 = (0.16, 0.5, 1.0)
L6 = mat_copy("MP4_Line", "MP6_Line", RGB6)
B6 = mat_copy("MP4_Band", "MP6_Band", RGB6)
for n in B6.node_tree.nodes:
    if n.type == 'EMISSION': n.inputs['Strength'].default_value = 2.4
H6 = mat_copy("MP1_Heat", "MP6_Heat", RGB6)
F6 = mat_copy("MP4_Fence", "MP6_Fence", RGB6)
W = bpy.data.materials["MP_White"]

# 흐름: 공항철도(지하 52m)에서 올라와 → 맞이방 위를 지나 → 정문 계단으로 내려와 → 그대로 도시로
PATH = [(-147, -165, -46), (-147, -165, 31), (-60, -146, 31), (8, -128, 31), (34, -118, 6), (52, -108, 0.8), (150, -100, 0.8)]


def flow(pts, width=6.0, step=2.0):
    # 꺾인 점을 촘촘히 나눈 뒤, 진행 방향에 수직인 수평 폭으로 띠를 만듦 (수직 구간은 화면을 향한 띠)
    dense = []
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / step))
        dense += [a.lerp(b, i / n) for i in range(n)]
    dense.append(Vector(pts[-1]))
    bm = bmesh.new(); prev = None
    for i, p in enumerate(dense):
        d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)])
        side = Vector((-d.y, d.x, 0))
        if side.length < 1e-3: side = Vector((1, 0, 0))
        side.normalize(); side *= width / 2
        cur = (bm.verts.new(p - side), bm.verts.new(p + side))
        if prev: bm.faces.new((prev[0], prev[1], cur[1], cur[0]))
        prev = cur
    return bm, dense


bm, dense = flow(PATH)
mesh_obj("P6_Flow", bm, B6, P6)
# 흐름 위 화살표(진행 방향 쐐기) 14m마다
bm = bmesh.new()
acc = 0
for i in range(1, len(dense) - 1):
    acc += (dense[i] - dense[i - 1]).length
    if acc < 14: continue
    acc = 0
    p, d = dense[i], (dense[i + 1] - dense[i - 1])
    if abs(d.z) > 0.7 * d.length: continue          # 수직 구간은 건너뜀
    d.z = 0; d.normalize(); s = Vector((-d.y, d.x, 0))
    z = Vector((0, 0, 0.15))
    for sgn in (1, -1):
        a = p + z + d * 2.2
        b = p + z + d * (-0.6) + s * sgn * 2.6
        c2 = p + z + d * (-2.0) + s * sgn * 2.6
        e = p + z + d * 0.8
        bm.faces.new([bm.verts.new(v) for v in ((a, e, c2, b) if sgn > 0 else (a, b, c2, e))])
mesh_obj("P6_FlowArrows", bm, W, P6)

# 맞이방(지붕 위 타원 표시) · 구역사(점선 고리 + 낮은 벽) · 공항철도 올라오는 곳
mesh_obj("P6_Ring_Concourse", ring_bm(-80, -148, 24.6, 96, 36, w=1.0), L6, P6)
mesh_obj("P6_Heat_Concourse", disc_bm(-80, -148, 24.5, 96, 36), H6, P6)
mesh_obj("P6_Ring_OldStation", ring_bm(11, 54, 0.5, 30, 80, w=1.0, seg=72, dash=True), L6, P6)
mesh_obj("P6_Wall_OldStation", wall_arc_bm(11, 54, 30, 3.0, 0, 2 * math.pi, seg=72), F6, P6)
O["P6_Wall_OldStation"].scale = (1, 1, 1)
# 타원 벽: 원으로 만든 뒤 y로 늘림
for v in O["P6_Wall_OldStation"].data.vertices: v.co.y = 54 + (v.co.y - 54) * 80 / 30
mesh_obj("P6_Ring_AREX", ring_bm(-147, -165, 0.6, 9, 9), L6, P6)

make_tag("6_30", (-150.0, -165.0, 44.0), "공항철도 도착 · 맞이하는 장면 없이 통로뿐", L6, P6, ground=32)
make_tag("6_31", (-80.0, -148.0, 40.0), "맞이방 · 앉을 곳은 대합실 의자와 가게뿐", L6, P6, ground=25)
make_tag("6_32", (11.0, 54.0, 52.0), "문화역서울284 · 동선에서 떨어진 전시장", L6, P6, ground=39)
make_tag("6_33", (120.0, -100.0, 16.0), "머물지 않고 그대로 도시로", L6, P6, ground=1)

make_badge("P6", "P1", (-70.0, -150.0, 100.0), "3", "지나치기만 하는 역", L6, P6)

# 카메라: ③ 전경(남동쪽 위에서 신역사·구역사·광장을 함께)
cam = O.get("CAM_P6_Pass")
if cam is None:
    src = O["CAM_P1_Homeless"]
    cam = src.copy(); cam.data = src.data.copy(); cam.name = "CAM_P6_Pass"
    for c in src.users_collection: c.objects.link(cam)
cam.location = (170.0, -330.0, 170.0)
tgt = Vector((-45.0, -60.0, 0.0))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()

print("ok: P4", len(P4.objects), "P6", len(P6.objects))

# 카메라: ② 전경(신역사 정문·광장·한강대로 정류장·지하 대합실 표시를 함께)
cam2 = O.get("CAM_P2_Transfer")
if cam2 is None:
    src = O["CAM_P3_Road"]
    cam2 = src.copy(); cam2.data = src.data.copy(); cam2.name = "CAM_P2_Transfer"
    for c in src.users_collection: c.objects.link(cam2)
cam2.location = (110.0, -390.0, 210.0)
tgt = Vector((50.0, -60.0, 0.0))
cam2.rotation_euler = (tgt - cam2.location).to_track_quat('-Z', 'Y').to_euler()
print("tag target:", O["PS_1_0_Tag"].constraints[0].target.name if O["PS_1_0_Tag"].constraints[0].target else None)
