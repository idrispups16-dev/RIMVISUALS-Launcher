"""Kill Effect: «Шахед», «Овуляция», «Заточение».

Каждая фигура — набор item_display с ключевыми кадрами (тик, длительность интерполяции, положение,
поворот, масштаб). Формулы те же, что у Жнеца: world = T + R·(s·q), q = (p − 8)/16 для точки p модели
в пикселях, правый кватернион [0,1,0,0] гасит встроенный разворот предмета. Координаты частиц
``^лево ^верх ^вперёд`` равны x/y/z модели, поэтому следы идут по тем же точкам, что и модели.

Шахед — пикирующий дрон-камикадзе: дельта-крыло, винт, ускорение к цели, крен от рыскания, след дыма и
пламени, вспышка и дымный столб. Овуляция — жемчужная клетка поднимается из точки гибели, дважды в такт
пульсирует, оболочка раскрывается, корона и лепестки расходятся. Заточение — шесть печатных плит
слетаются в куб вокруг цели, смыкаются рамой печати, куб вращается и схлопывается. Это собственный
дизайн, не копия предмета из аниме.
"""
import math

from vanilla_fx_reaper import add, mul, nbt, qaxis, qmul, qrot, qslerp, sub, model_q

CENTER = (0.0, 0.0, 0.0)
UP, RIGHT, FWD = (0, 1, 0), (1, 0, 0), (0, 0, 1)
IDENTITY = (0.0, 0.0, 0.0, 1.0)

EXTRA_PALETTE = {
    "drab": (150, 146, 124), "drab_dark": (92, 94, 82), "metal": (58, 62, 66),
    "flame": (255, 168, 60), "warhead": (176, 48, 40),
    "pearl": (247, 236, 232), "rose": (232, 150, 170), "gold": (240, 196, 110),
    "seal_dark": (28, 22, 44), "seal_edge": (110, 92, 150), "seal_glow": (170, 130, 255),
}


# ---------------------------------------------------------------- keyframes

def euler(yaw=0.0, pitch=0.0, roll=0.0):
    """Поворот модели: рыскание вокруг Y, затем тангаж (положительный — носом вниз) и крен вокруг оси z."""
    return qmul(qaxis(UP, yaw), qmul(qaxis(RIGHT, pitch), qaxis(FWD, roll)))


def keyframe(tick, duration, translation, quat, scale):
    return {"tick": tick, "duration": duration, "t": tuple(translation), "q": tuple(quat), "s": scale}


def pose_at(keys, tick, start):
    """Положение, которое игра показывает на тике ``tick``: линейный переход от предыдущей цели к новой."""
    previous = start
    for key in sorted(keys, key=lambda item: item["tick"]):
        if tick < key["tick"]:
            break
        done = min(1.0, (tick - key["tick"]) / max(1, key["duration"]))
        if done >= 1.0:
            previous = key
            continue
        return {"t": add(mul(previous["t"], 1 - done), mul(key["t"], done)),
                "q": qslerp(previous["q"], key["q"], done),
                "s": previous["s"] * (1 - done) + key["s"] * done}
    return previous


def keyframe_lines(keys, number):
    return [f"execute if score @s rv.age matches {key['tick']} run data merge entity @s "
            f"{{start_interpolation:0,interpolation_duration:{key['duration']},"
            f"transformation:{nbt(key['s'], key['t'], key['q'], number)}}}"
            for key in sorted(keys, key=lambda item: item["tick"])]


def local_point(pose, point_px):
    """Положение точки модели (пиксели) относительно места сцены."""
    return add(pose["t"], qrot(pose["q"], mul(model_q(point_px), pose["s"])))


def about_pivot(base, extra_q, pivot_px):
    """Поворот части вокруг своей точки: точка остаётся на месте, меняется только ориентация."""
    pivot = mul(model_q(pivot_px), base["s"])
    t = add(base["t"], qrot(base["q"], sub(pivot, qrot(extra_q, pivot))))
    return {"t": t, "q": qmul(base["q"], extra_q), "s": base["s"]}


def dust(color_from, color_to, size):
    return (f"minecraft:dust_color_transition{{from_color:[{','.join(f'{c:.2f}' for c in color_from)}],"
            f"to_color:[{','.join(f'{c:.2f}' for c in color_to)}],scale:{size}}}")


def at(point, number):
    return " ".join("^" + number(c) for c in (point[0], point[1], point[2]))


# ---------------------------------------------------------------- models

def shahed_elements(cuboid):
    parts = [cuboid([6.3, 6.3, -6], [9.7, 9.7, 26], "drab", down="drab_dark"),
             cuboid([6.9, 6.9, 26], [9.1, 9.1, 28.4], "drab_dark"),
             cuboid([7.45, 7.45, 28.4], [8.55, 8.55, 30.4], "warhead"),
             cuboid([6.6, 6.6, -9], [9.4, 9.4, -6], "metal"),
             cuboid([5.8, 5.8, 6], [10.2, 6.3, 9.5], "drab_dark"),
             cuboid([7.3, 9.7, 3], [8.7, 10.9, 6.5], "metal")]
    for index in range(10):                       # дельта-крыло ступенями: от широкого заднего края к носу
        z0 = -4 + index * 2.8
        half = 14.5 * (24 - z0) / 28
        paint = "drab" if index % 2 == 0 else "drab_dark"
        parts.append(cuboid([8 - half, 7.55, z0], [8 + half, 8.4, z0 + 2.8], paint, down="drab_dark"))
    for side in (-1, 1):                          # шайбы на концах крыла
        x = 8 + side * 14.2
        parts.append(cuboid([x - .45, 4.3, -4], [x + .45, 11.7, 1.8], "drab_dark"))
        parts.append(cuboid([x - .5, 7.2, -4.2], [x + .5, 8.8, -3], "flame"))
    return parts


def prop_elements(cuboid):
    return [cuboid([3.6, 7.7, -10.2], [12.4, 8.3, -9.4], "metal"),
            cuboid([7.7, 3.6, -10.2], [8.3, 12.4, -9.4], "metal"),
            cuboid([7.2, 7.2, -10.6], [8.8, 8.8, -9.4], "flame")]


def ovum_shell_elements(cuboid):
    """Шесть гранёных пластин клетки с зазором на рёбрах: сквозь зазоры видно ядро."""
    out = []
    plates = [([6, 6, 12.0], [10, 10, 12.9]), ([6, 6, 3.1], [10, 10, 4.0]),
              ([12.0, 6, 6], [12.9, 10, 10]), ([3.1, 6, 6], [4.0, 10, 10]),
              ([6, 12.0, 6], [10, 12.9, 10]), ([6, 3.1, 6], [10, 4.0, 10])]
    for start, end in plates:
        out.append(cuboid(start, end, "pearl"))
    for sx in (-1, 1):                            # угловые бусины
        for sy in (-1, 1):
            for sz in (-1, 1):
                x, y, z = 8 + sx * 4.4, 8 + sy * 4.4, 8 + sz * 4.4
                out.append(cuboid([x - 1.0, y - 1.0, z - 1.0], [x + 1.0, y + 1.0, z + 1.0], "gold"))
    return out


def ovum_nucleus_elements(cuboid):
    return [cuboid([4.4, 6.2, 6.2], [11.6, 9.8, 9.8], "rose"), cuboid([6.2, 4.4, 6.2], [9.8, 11.6, 9.8], "rose"),
            cuboid([6.2, 6.2, 4.4], [9.8, 9.8, 11.6], "rose"), cuboid([6.6, 6.6, 6.6], [9.4, 9.4, 9.4], "gold")]


def ovum_corona_elements(cuboid):
    out = []
    for index in range(14):
        angle = math.tau * index / 14
        x, z = 8 + 8.6 * math.cos(angle), 8 + 8.6 * math.sin(angle)
        size = .9 if index % 2 else 1.35
        out.append(cuboid([x - size, 8 - size, z - size], [x + size, 8 + size, z + size], "gold" if index % 2 else "pearl"))
    return out


def seal_panel_elements(cuboid):
    parts = [cuboid([0, 0, 7.3], [16, 16, 8.7], "seal_dark")]
    for start, end in (([0, 0, 8.7], [16, 1.3, 9.3]), ([0, 14.7, 8.7], [16, 16, 9.3]),
                       ([0, 1.3, 8.7], [1.3, 14.7, 9.3]), ([14.7, 1.3, 8.7], [16, 14.7, 9.3])):
        parts.append(cuboid(start, end, "seal_edge"))
    parts += [cuboid([7.2, 3.2, 8.7], [8.8, 12.8, 9.4], "seal_glow"), cuboid([3.2, 7.2, 8.7], [12.8, 8.8, 9.4], "seal_glow"),
              cuboid([6.2, 6.2, 8.7], [9.8, 9.8, 9.6], "seal_edge")]
    for x, y in ((3.2, 3.2), (12.8, 3.2), (3.2, 12.8), (12.8, 12.8)):
        parts.append(cuboid([x - .9, y - .9, 8.7], [x + .9, y + .9, 9.5], "seal_glow"))
    return parts


def seal_frame_elements(cuboid):
    lo, hi, w = -.2, 16.2, 1.5
    out = []
    for a in (lo, hi - w):
        for b in (lo, hi - w):
            out.append(cuboid([lo, a, b], [hi, a + w, b + w], "seal_edge"))
            out.append(cuboid([a, lo, b], [a + w, hi, b + w], "seal_edge"))
            out.append(cuboid([a, b, lo], [a + w, b + w, hi], "seal_edge"))
    for x in (lo - .4, hi - w + .4):
        for y in (lo - .4, hi - w + .4):
            for z in (lo - .4, hi - w + .4):
                out.append(cuboid([x, y, z], [x + w + .0, y + w, z + w], "seal_glow"))
    return out


def build_figure_models(pack, cuboid, make_model):
    make_model(pack, "shahed", shahed_elements(cuboid))
    make_model(pack, "shahed_prop", prop_elements(cuboid))
    make_model(pack, "ovum_shell", ovum_shell_elements(cuboid))
    make_model(pack, "ovum_nucleus", ovum_nucleus_elements(cuboid))
    make_model(pack, "ovum_corona", ovum_corona_elements(cuboid))
    make_model(pack, "seal_panel", seal_panel_elements(cuboid))
    make_model(pack, "seal_frame", seal_frame_elements(cuboid))


# ---------------------------------------------------------------- Шахед

SHAHED_SCALE = .99
SHAHED_PITCH = 38.0
SHAHED_IMPACT = 14
SHAHED_END = 36
NOSE_PX = (8, 8, 30.4)
TAIL_PX = (8, 8, -10.6)
PROP_PX = (8, 8, -9.8)
TARGET = (0.0, .9, 0.0)


def shahed_keys():
    q_dir = euler(0, SHAHED_PITCH, 0)
    nose = mul(qrot(q_dir, mul(model_q(NOSE_PX), SHAHED_SCALE)), 1)
    end = sub(TARGET, nose)
    forward = qrot(q_dir, (0, 0, 1))
    start = sub(end, mul(forward, 16.5))
    keys = [keyframe(1, 1, start, euler(0, SHAHED_PITCH - 4, 8), SHAHED_SCALE)]
    for tick in range(2, SHAHED_IMPACT + 1):
        k = ((tick - 1) / (SHAHED_IMPACT - 1)) ** 1.55
        position = add(mul(start, 1 - k), mul(end, k))
        wobble = 1 - .75 * k                           # к цели дрон выравнивается и перестаёт качаться
        roll = 9 * math.sin(tick * .95) * wobble
        yaw = 2.6 * math.sin(tick * 1.4 + .8) * wobble
        pitch = SHAHED_PITCH + 3 * math.sin(tick * 1.1) * wobble + 4 * k
        position = add(position, (.05 * math.sin(tick * 1.7) * wobble, 0, 0))
        keys.append(keyframe(tick, 1, position, euler(yaw, pitch, roll), SHAHED_SCALE))
    keys.append(keyframe(SHAHED_IMPACT + 1, 1, end, euler(0, SHAHED_PITCH + 4, 0), .01))
    return keys


def shahed_prop_keys(body_keys):
    out = []
    for key in body_keys:
        spin = qaxis(FWD, 70 * key["tick"])
        base = {"t": key["t"], "q": key["q"], "s": key["s"]}
        moved = about_pivot(base, spin, PROP_PX)
        out.append(keyframe(key["tick"], key["duration"], moved["t"], moved["q"], key["s"]))
    return out


def shahed_trail(keys, number):
    start = keys[0]
    lines = {}
    for tick in range(1, SHAHED_IMPACT + 1):
        row = []
        for step in range(3):
            t = tick - 1 + (step + 1) / 3
            pose = pose_at(keys, t, start)
            tail = local_point(pose, TAIL_PX)
            row.append(f"particle minecraft:smoke {at(tail, number)} 0.02 0.02 0.02 0.002 1 force @a[distance=..48]")
            row.append(f"particle minecraft:flame {at(tail, number)} 0.01 0.01 0.01 0.012 1 force @a[distance=..48]")
            if step == 1:
                row.append(f"particle minecraft:dust_color_transition{{from_color:[1.0,0.62,0.2],to_color:[0.25,0.25,0.25],scale:0.6}} "
                           f"{at(tail, number)} 0.04 0.04 0.04 0 1 force @a[distance=..48]")
        lines[tick] = row
    return lines


def build_shahed(pack, display_item, paint_ring, number):
    body = shahed_keys()
    prop = shahed_prop_keys(body)
    first = body[0]
    spawn = nbt(.01, first["t"], first["q"], number)
    common = 'billboard:"fixed",item_display:"none",view_range:3.0f'
    pack.function("shahed/start", "execute summon minecraft:item_display run function rimvisuals:shahed/body",
                  "execute summon minecraft:item_display run function rimvisuals:shahed/prop")
    for name, model in (("body", "shahed"), ("prop", "shahed_prop")):
        pack.function(f"shahed/{name}", "tag @s add rv.figure", f"tag @s add rv.shahed_{name}",
                      "tp @s ~ ~ ~ ~ 0", "scoreboard players set @s rv.age 0",
                      f"data merge entity @s {{{common},item:{display_item(model)},brightness:{{block:9,sky:12}},transformation:{spawn}}}")
    trail = shahed_trail(body, number)
    for tick, row in trail.items():
        pack.function(f"shahed/trail_{tick}", *row)
    flash = ["particle minecraft:explosion ~ ~0.9 ~ 0.25 0.2 0.25 0 2 force @a[distance=..48]",
             "particle minecraft:flame ~ ~0.9 ~ 0.35 0.3 0.35 0.13 34 force @a[distance=..48]",
             "particle minecraft:smoke ~ ~0.9 ~ 0.45 0.4 0.45 0.07 26 force @a[distance=..48]",
             "particle minecraft:lava ~ ~0.9 ~ 0.4 0.3 0.4 0 10 force @a[distance=..48]",
             "playsound minecraft:entity.generic.explode player @a[distance=..28] ~ ~ ~ 0.55 1.25",
             "playsound minecraft:entity.firework_rocket.blast player @a[distance=..28] ~ ~ ~ 0.5 0.6"]
    pack.function("shahed/impact", *flash, "function rimvisuals:shahed/ring_a")
    pack.function("shahed/ring_a", *paint_ring(1.3, (1.0, .55, .2), .8, 28))
    pack.function("shahed/ring_b", *paint_ring(2.5, (.55, .5, .46), .7, 40))
    pack.function("shahed/scorch", *(line for radius in (.45, .9, 1.35)
                                     for line in paint_ring(radius, (.12, .1, .1), .85, 9 + int(radius * 8))))
    body_lines = keyframe_lines(body, number)
    prop_lines = keyframe_lines(prop, number)
    ticks = lambda: [f"execute if score @s rv.age matches {tick} run function rimvisuals:shahed/trail_{tick}"
                     for tick in range(1, SHAHED_IMPACT + 1)]
    pack.function("shahed/body_tick", "scoreboard players add @s rv.age 1", *body_lines, *ticks(),
                  *(f"execute if score @s rv.age matches {tick} run playsound minecraft:entity.bee.loop_aggressive player @a[distance=..30] ~ ~1 ~ 0.35 {1.55 - tick * .02:.2f}"
                    for tick in (1, 5, 9)),
                  f"execute if score @s rv.age matches {SHAHED_IMPACT + 1} run function rimvisuals:shahed/impact",
                  f"execute if score @s rv.age matches {SHAHED_IMPACT + 5} run function rimvisuals:shahed/ring_b",
                  f"execute if score @s rv.age matches {SHAHED_IMPACT + 2} run function rimvisuals:shahed/scorch",
                  f"execute if score @s rv.age matches {SHAHED_IMPACT + 3}..{SHAHED_END - 4} run particle minecraft:campfire_cosy_smoke ~ ~0.5 ~ 0.14 0.05 0.14 0.02 1 force @a[distance=..48]",
                  f"execute if score @s rv.age matches {SHAHED_IMPACT + 3}..{SHAHED_END - 8} run particle minecraft:large_smoke ~ ~0.3 ~ 0.3 0.1 0.3 0.01 1 force @a[distance=..48]",
                  f"execute if score @s rv.age matches {SHAHED_END}.. run kill @s")
    pack.function("shahed/prop_tick", "scoreboard players add @s rv.age 1", *prop_lines,
                  f"execute if score @s rv.age matches {SHAHED_END}.. run kill @s")


# ---------------------------------------------------------------- Овуляция

OVUM_END = 58
OVUM_SIZE = 1.6
OVUM_RUPTURE = 37


def ovum_keys():
    shell, nucleus, corona = [], [], []
    base_y = .35
    top_y = 1.5
    center = lambda y: (0.0, y, 0.0)
    shell.append(keyframe(1, 1, center(base_y), euler(0, 0, 0), .05))
    nucleus.append(keyframe(1, 1, center(base_y), euler(0, 0, 0), .05))
    corona.append(keyframe(1, 1, center(base_y), euler(0, 0, 0), .05))
    shell.append(keyframe(2, 9, center(top_y), euler(80, 10, 0), .95))
    nucleus.append(keyframe(2, 9, center(top_y), euler(-120, 25, 15), .62))
    corona.append(keyframe(2, 9, center(top_y), euler(140, 64, 8), .8))
    beat = [(12, 2, 1.13, .78), (14, 3, .98, .62), (20, 2, 1.14, .80), (22, 3, .98, .62), (28, 2, 1.16, .86), (30, 3, .97, .60)]
    yaw_shell, yaw_nucleus, yaw_corona = 80, -120, 140
    for tick, duration, shell_scale, nucleus_scale in beat:
        yaw_shell += 34; yaw_nucleus -= 46; yaw_corona += 60
        bob = .05 * math.sin(tick * .5)
        shell.append(keyframe(tick, duration, center(top_y + bob), euler(yaw_shell, 10, 0), shell_scale))
        nucleus.append(keyframe(tick, duration, center(top_y + bob), euler(yaw_nucleus, 25, 15), nucleus_scale))
        corona.append(keyframe(tick, duration, center(top_y + bob), euler(yaw_corona, 64 + 6 * math.sin(tick), 8), .85 + .05 * math.cos(tick)))
    shell.append(keyframe(34, 3, center(top_y - .04), euler(yaw_shell + 20, 10, 0), .8))            # сжатие перед разрывом
    nucleus.append(keyframe(34, 3, center(top_y - .04), euler(yaw_nucleus - 30, 25, 15), .5))
    corona.append(keyframe(34, 3, center(top_y - .04), euler(yaw_corona + 40, 64, 8), .66))
    shell.append(keyframe(OVUM_RUPTURE, 3, center(top_y + .05), euler(yaw_shell + 90, 12, 0), 1.85))  # разрыв
    nucleus.append(keyframe(OVUM_RUPTURE, 4, center(top_y + .1), euler(yaw_nucleus - 120, 25, 15), .95))
    corona.append(keyframe(OVUM_RUPTURE, 5, center(top_y), euler(yaw_corona + 140, 62, 8), 2.9))
    shell.append(keyframe(OVUM_RUPTURE + 3, 6, center(top_y + .15), euler(yaw_shell + 170, 12, 0), .02))
    nucleus.append(keyframe(OVUM_RUPTURE + 5, 10, center(top_y + .75), euler(yaw_nucleus - 200, 25, 15), .02))
    corona.append(keyframe(OVUM_RUPTURE + 6, 8, center(top_y + .3), euler(yaw_corona + 260, 60, 8), .02))
    grown = {"shell": shell, "nucleus": nucleus, "corona": corona}
    for part in grown.values():                    # крупный план: клетка около метра в поперечнике
        for key in part:
            if key["s"] > .1:
                key["s"] *= OVUM_SIZE
    return grown


def ovum_core_position(keys, tick):
    pose = pose_at(keys["shell"], tick, keys["shell"][0])
    return pose["t"]


def build_ovulation(pack, display_item, paint_ring, number):
    keys = ovum_keys()
    models = {"shell": "ovum_shell", "nucleus": "ovum_nucleus", "corona": "ovum_corona"}
    common = 'billboard:"fixed",item_display:"none",view_range:3.0f'
    pack.function("ovulation/start", *(f"execute summon minecraft:item_display run function rimvisuals:ovulation/{part}" for part in models),
                  "playsound minecraft:block.amethyst_block.resonate player @a[distance=..24] ~ ~ ~ 0.5 0.7")
    for part, model in models.items():
        first = keys[part][0]
        pack.function(f"ovulation/{part}", "tag @s add rv.figure", f"tag @s add rv.ovum_{part}", "tp @s ~ ~ ~ ~ 0",
                      "scoreboard players set @s rv.age 0",
                      f"data merge entity @s {{{common},item:{display_item(model)},brightness:{{block:14,sky:14}},transformation:{nbt(first['s'], first['t'], first['q'], number)}}}")
    sparkle = "particle minecraft:end_rod ~ ~1.5 ~ 0.38 0.38 0.38 0.004 1 force @a[distance=..40]"
    pink = "particle minecraft:dust{color:[0.95,0.55,0.7],scale:0.7} ~ ~1.5 ~ 0.42 0.42 0.42 0 2 force @a[distance=..40]"
    gold = "particle minecraft:dust{color:[0.96,0.80,0.45],scale:0.6} ~ ~1.5 ~ 0.45 0.45 0.45 0 2 force @a[distance=..40]"
    rise_glow = "particle minecraft:glow ~ ~0.7 ~ 0.12 0.35 0.12 0.01 2 force @a[distance=..40]"
    pack.function("ovulation/burst",
                  "particle minecraft:end_rod ~ ~1.6 ~ 0.1 0.1 0.1 0.2 26 force @a[distance=..40]",
                  "particle minecraft:cherry_leaves ~ ~1.6 ~ 0.7 0.5 0.7 0.02 24 force @a[distance=..40]",
                  "particle minecraft:dust{color:[0.95,0.55,0.7],scale:0.9} ~ ~1.6 ~ 0.55 0.45 0.55 0 22 force @a[distance=..40]",
                  "particle minecraft:dust{color:[0.96,0.80,0.45],scale:0.8} ~ ~1.6 ~ 0.55 0.45 0.55 0 18 force @a[distance=..40]",
                  "playsound minecraft:block.amethyst_cluster.break player @a[distance=..24] ~ ~ ~ 0.7 1.3",
                  "playsound minecraft:entity.experience_orb.pickup player @a[distance=..24] ~ ~ ~ 0.5 1.5")
    pack.function("ovulation/ring_a", *paint_ring(1.0, (.95, .55, .7), .75, 26))
    pack.function("ovulation/ring_b", *paint_ring(2.0, (.96, .80, .45), .7, 38))
    pack.function("ovulation/wave", *(f"particle minecraft:dust{{color:[0.95,0.6,0.75],scale:0.7}} ~{math.cos(a):.3f} ~1.55 ~{math.sin(a):.3f} 0 0 0 0 1 force @a[distance=..40]"
                                      for a in (math.tau * i / 16 for i in range(16))))
    beats = [12, 20, 28]
    shell_lines = keyframe_lines(keys["shell"], number)
    pack.function("ovulation/shell_tick", "scoreboard players add @s rv.age 1", *shell_lines,
                  f"execute if score @s rv.age matches 3..33 run {sparkle}",
                  f"execute if score @s rv.age matches 1..10 run {rise_glow}",
                  f"execute if score @s rv.age matches 6..33 run {pink}",
                  f"execute if score @s rv.age matches 10..33 run {gold}",
                  *(f"execute if score @s rv.age matches {tick} run function rimvisuals:ovulation/ring_a" for tick in beats),
                  *(f"execute if score @s rv.age matches {tick} run playsound minecraft:block.amethyst_block.chime player @a[distance=..22] ~ ~ ~ 0.45 {.62 + n * .1:.2f}"
                    for n, tick in enumerate((12, 14, 20, 22, 28, 30))),
                  f"execute if score @s rv.age matches {OVUM_RUPTURE} run function rimvisuals:ovulation/burst",
                  f"execute if score @s rv.age matches {OVUM_RUPTURE} run function rimvisuals:ovulation/ring_b",
                  f"execute if score @s rv.age matches {OVUM_RUPTURE + 3} run function rimvisuals:ovulation/wave",
                  f"execute if score @s rv.age matches {OVUM_RUPTURE + 3}..{OVUM_END - 6} run particle minecraft:cherry_leaves ~ ~1.9 ~ 0.8 0.3 0.8 0.01 1 force @a[distance=..40]",
                  f"execute if score @s rv.age matches {OVUM_END}.. run kill @s")
    for part in ("nucleus", "corona"):
        pack.function(f"ovulation/{part}_tick", "scoreboard players add @s rv.age 1", *keyframe_lines(keys[part], number),
                      f"execute if score @s rv.age matches {OVUM_END}.. run kill @s")


# ---------------------------------------------------------------- Заточение

SEAL_SCALE = 1.7
SEAL_HALF = SEAL_SCALE / 2 + .012
SEAL_CENTER_Y = .95
SEAL_ARRIVE = (9, 10, 11, 12, 13, 14)
SEAL_BANDS = 15
SEAL_SPIN = 18
SEAL_CRUSH = 34
SEAL_END = 45
NORMALS = ((0, 0, 1), (1, 0, 0), (0, 0, -1), (-1, 0, 0), (0, 1, 0), (0, -1, 0))
ORIENT = (euler(), euler(90), euler(180), euler(-90), qaxis(RIGHT, -90), qaxis(RIGHT, 90))


def seal_group(tick):
    """Общее движение куба: подъём, вращение и сжатие (центр, поворот, множитель размера)."""
    lift = .22 * max(0.0, min(1.0, (tick - SEAL_SPIN) / 8))
    spin = 0.0
    if tick > SEAL_SPIN:
        spin = 220 * ((tick - SEAL_SPIN) / (SEAL_CRUSH - SEAL_SPIN)) ** 1.35
    shrink = 1.0
    if tick >= 24:
        shrink = 1 - .45 * min(1.0, (tick - 24) / (SEAL_CRUSH - 24)) ** 1.4
    if tick >= SEAL_CRUSH:
        shrink = .55 - .38 * min(1.0, (tick - SEAL_CRUSH) / 3)
    return (0.0, SEAL_CENTER_Y + lift, 0.0), qaxis(UP, spin), shrink


def seal_panel_key(index, tick, duration):
    center, spin, shrink = seal_group(tick)
    n = NORMALS[index]
    offset = mul(n, SEAL_HALF * shrink)
    return keyframe(tick, duration, add(center, qrot(spin, offset)), qmul(spin, ORIENT[index]), SEAL_SCALE * shrink)


def seal_panel_keys(index):
    n = NORMALS[index]
    arrive = SEAL_ARRIVE[index]
    center = (0.0, SEAL_CENTER_Y, 0.0)
    far = add(center, mul(n, 3.5))
    near = add(center, mul(n, SEAL_HALF + 1.15))
    twist = qaxis(n, 38 if index % 2 == 0 else -38)
    keys = [keyframe(1, 1, far, qmul(twist, ORIENT[index]), SEAL_SCALE * .5),
            keyframe(2, arrive - 5, near, qmul(qaxis(n, 12 if index % 2 == 0 else -12), ORIENT[index]), SEAL_SCALE * .9),
            keyframe(arrive - 3, 3, add(center, mul(n, SEAL_HALF)), ORIENT[index], SEAL_SCALE),
            ]
    keys.append(keyframe(arrive, 1, add(center, mul(n, SEAL_HALF)), ORIENT[index], SEAL_SCALE * 1.04))
    keys.append(keyframe(arrive + 1, 1, add(center, mul(n, SEAL_HALF)), ORIENT[index], SEAL_SCALE))
    for tick in range(SEAL_SPIN, SEAL_CRUSH + 1, 2):
        keys.append(seal_panel_key(index, tick, 2))
    keys.append(seal_panel_key(index, SEAL_CRUSH, 3))
    center, spin, shrink = seal_group(SEAL_CRUSH + 3)
    keys.append(keyframe(SEAL_CRUSH + 3, 1, center, qmul(spin, ORIENT[index]), .02))
    return keys


def seal_frame_keys():
    center = (0.0, SEAL_CENTER_Y, 0.0)
    keys = [keyframe(1, 1, center, qaxis(UP, 45), .01),
            keyframe(SEAL_BANDS, 1, center, qaxis(UP, 45), SEAL_SCALE * 1.5),
            keyframe(SEAL_BANDS + 1, 4, center, IDENTITY, SEAL_SCALE * 1.02)]
    for tick in range(SEAL_SPIN, SEAL_CRUSH + 1, 2):
        c, spin, shrink = seal_group(tick)
        keys.append(keyframe(tick, 2, c, spin, SEAL_SCALE * 1.02 * shrink))
    c, spin, shrink = seal_group(SEAL_CRUSH + 3)
    keys.append(keyframe(SEAL_CRUSH + 3, 1, c, spin, .02))
    return keys


def seal_trails(index, keys, number):
    """Фиолетовая пыль за пластиной на подлёте (до смыкания)."""
    arrive = SEAL_ARRIVE[index]
    start = keys[0]
    lines = {}
    for tick in range(2, arrive):
        row = []
        for step in range(2):
            t = tick - 1 + (step + 1) / 2
            pose = pose_at(keys, t, start)
            row.append(f"particle {dust((.7, .5, 1.0), (.15, .08, .25), .55)} {at(pose['t'], number)} 0.05 0.05 0.05 0 1 force @a[distance=..40]")
        lines[tick] = row
    return lines


def build_prison(pack, display_item, paint_ring, number):
    common = 'billboard:"fixed",item_display:"none",view_range:3.0f'
    panel_keys = [seal_panel_keys(i) for i in range(6)]
    frame_keys = seal_frame_keys()
    pack.function("prison/start", *(f"execute summon minecraft:item_display run function rimvisuals:prison/panel_{i}" for i in range(6)),
                  "execute summon minecraft:item_display run function rimvisuals:prison/frame",
                  "playsound minecraft:block.chain.place player @a[distance=..24] ~ ~ ~ 0.4 0.5")
    for i, keys in enumerate(panel_keys):
        first = keys[0]
        pack.function(f"prison/panel_{i}", "tag @s add rv.figure", f"tag @s add rv.prison_{i}", "tp @s ~ ~ ~ ~ 0",
                      "scoreboard players set @s rv.age 0",
                      f"data merge entity @s {{{common},item:{display_item('seal_panel')},brightness:{{block:10,sky:10}},transformation:{nbt(first['s'], first['t'], first['q'], number)}}}")
    first = frame_keys[0]
    pack.function("prison/frame", "tag @s add rv.figure", "tag @s add rv.prison_frame", "tp @s ~ ~ ~ ~ 0",
                  "scoreboard players set @s rv.age 0",
                  f"data merge entity @s {{{common},item:{display_item('seal_frame')},brightness:{{block:15,sky:15}},transformation:{nbt(first['s'], first['t'], first['q'], number)}}}")
    slam = [f"particle minecraft:dust{{color:[0.62,0.45,1.0],scale:0.8}} ~ ~{SEAL_CENTER_Y} ~ 0.7 0.7 0.7 0 10 force @a[distance=..40]"]
    pack.function("prison/slam", *slam, "particle minecraft:smoke ~ ~0.95 ~ 0.6 0.6 0.6 0.01 4 force @a[distance=..40]")
    pack.function("prison/lock",
                  "particle minecraft:witch ~ ~0.95 ~ 0.7 0.7 0.7 0.02 22 force @a[distance=..40]",
                  "particle minecraft:dust{color:[0.7,0.55,1.0],scale:1.0} ~ ~0.95 ~ 0.8 0.8 0.8 0 22 force @a[distance=..40]",
                  "playsound minecraft:block.end_portal_frame.fill player @a[distance=..24] ~ ~ ~ 0.6 0.55",
                  "playsound minecraft:block.iron_door.close player @a[distance=..24] ~ ~ ~ 0.5 0.6",
                  "function rimvisuals:prison/ring")
    pack.function("prison/ring", *paint_ring(1.35, (.62, .45, 1.0), .8, 30))
    pack.function("prison/ring_wide", *paint_ring(2.2, (.35, .22, .6), .75, 40))
    pack.function("prison/crush",
                  "particle minecraft:reverse_portal ~ ~1.1 ~ 0.55 0.55 0.55 0.07 30 force @a[distance=..40]",
                  "particle minecraft:dust{color:[0.65,0.5,1.0],scale:0.9} ~ ~1.1 ~ 0.5 0.5 0.5 0 24 force @a[distance=..40]",
                  "particle minecraft:end_rod ~ ~1.1 ~ 0.05 0.05 0.05 0.22 20 force @a[distance=..40]",
                  "playsound minecraft:block.beacon.deactivate player @a[distance=..24] ~ ~ ~ 0.7 0.5",
                  "playsound minecraft:entity.generic.explode player @a[distance=..24] ~ ~ ~ 0.3 0.55",
                  "function rimvisuals:prison/ring_wide")
    for i, keys in enumerate(panel_keys):
        trails = seal_trails(i, keys, number)
        for tick, row in trails.items():
            pack.function(f"prison/trail_{i}_{tick}", *row)
        arrive = SEAL_ARRIVE[i]
        pack.function(f"prison/panel_{i}_tick", "scoreboard players add @s rv.age 1", *keyframe_lines(keys, number),
                      *(f"execute if score @s rv.age matches {tick} run function rimvisuals:prison/trail_{i}_{tick}" for tick in trails),
                      f"execute if score @s rv.age matches {arrive} run function rimvisuals:prison/slam",
                      f"execute if score @s rv.age matches {arrive} run playsound minecraft:block.chain.place player @a[distance=..24] ~ ~ ~ 0.5 {.7 + i * .08:.2f}",
                      *([f"execute if score @s rv.age matches {SEAL_CRUSH + 3} run function rimvisuals:prison/crush"] if i == 0 else []),
                      f"execute if score @s rv.age matches {SEAL_END}.. run kill @s")
    pack.function("prison/frame_tick", "scoreboard players add @s rv.age 1", *keyframe_lines(frame_keys, number),
                  f"execute if score @s rv.age matches {SEAL_BANDS} run function rimvisuals:prison/lock",
                  *(f"execute if score @s rv.age matches {tick} run particle minecraft:witch ~ ~0.95 ~ 0.5 0.5 0.5 0.01 2 force @a[distance=..40]"
                    for tick in range(SEAL_BANDS + 2, SEAL_CRUSH, 3)),
                  f"execute if score @s rv.age matches {SEAL_END}.. run kill @s")


# ---------------------------------------------------------------- общая диспетчеризация

FIGURES = {"shahed": "Шахед", "ovulation": "Овуляция", "prison": "Заточение"}


def build_figure_scenes(pack, display_item, paint_ring, number):
    build_shahed(pack, display_item, paint_ring, number)
    build_ovulation(pack, display_item, paint_ring, number)
    build_prison(pack, display_item, paint_ring, number)
    branches = ["execute if entity @s[tag=rv.shahed_body] run return run function rimvisuals:shahed/body_tick",
                "execute if entity @s[tag=rv.shahed_prop] run return run function rimvisuals:shahed/prop_tick",
                "execute if entity @s[tag=rv.ovum_shell] run return run function rimvisuals:ovulation/shell_tick",
                "execute if entity @s[tag=rv.ovum_nucleus] run return run function rimvisuals:ovulation/nucleus_tick",
                "execute if entity @s[tag=rv.ovum_corona] run return run function rimvisuals:ovulation/corona_tick",
                "execute if entity @s[tag=rv.prison_frame] run return run function rimvisuals:prison/frame_tick",
                *(f"execute if entity @s[tag=rv.prison_{i}] run return run function rimvisuals:prison/panel_{i}_tick" for i in range(6))]
    pack.function("figures/tick", *branches)
    pack.function("figures/start", *(f"execute if entity @s[tag=rv.fig_{name}] run return run function rimvisuals:{name}/start"
                                      for name in FIGURES))
