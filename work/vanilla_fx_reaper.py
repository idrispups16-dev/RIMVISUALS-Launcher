"""Kill Effect «Жнец»: тело и рука с косой как два item_display, хореография с настоящими точками вращения.

Модель (пиксели 0..16 на блок) центрируется в (8,8,8); item_display рисует её без поворота, если правый кватернион — полуоборот по Y
(в игре встроенный разворот на 180° компенсируется). Итоговая точка: world = T + R·(s·q), q = (p − 8)/16. Все повороты
собраны вокруг двух осей: туловище — вокруг центра стоп, рука с косой — вокруг плеча, затем поворот туловища. След клинка считается
теми же формулами, поэтому частицы идут по лезвию. Тайминги заданы в тиках (20 в секунду) и вынесены в TIMELINE.
"""
import math

SCALE = .99
REST_T = (0.0, .5, 0.0)          # стопы модели (y=0) на уровне земли
FEET = (0.0, -.5, 0.0)           # центр стоп в координатах q
SHOULDER_PX = (12.3, 17.5, 9.0)  # правое плечо в системе тела
BLADE_PX = ((20.9, 29.25, 12.7), (24.1, 27.65, 12.7), (27.1, 25.8, 12.7), (29.2, 23.9, 12.7), (30.05, 21.55, 12.7))  # центры сегментов лезвия, от основания к кончику

# Фазы (тик, длительность интерполяции). Один замах: подъём → быстрый взмах → доводка → возврат → растворение.
TIMELINE = {"rise": (1, 8), "wind": (9, 7), "swing": (17, 5), "follow": (22, 5), "settle": (28, 8), "fade1": (37, 8), "fade2": (45, 6), "end": 52}
POSES = {
    "rest":   {"body": (0, 0, 0, (0, 0, 0)),           "arm": (0, 0)},
    "wind":   {"body": (-18, 4, -5, (0, 0, -.05)),     "arm": (-38, -22)},
    "swing":  {"body": (26, -6, 8, (0, -.02, .14)),    "arm": (112, 14)},
    "follow": {"body": (20, -4, 5, (0, -.02, .10)),    "arm": (122, 12)},
    "settle": {"body": (6, -1, 0, (0, 0, 0)),          "arm": (10, 2)},
}


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)


def qaxis(axis, degrees):
    h = math.radians(degrees) / 2
    s = math.sin(h)
    return (axis[0]*s, axis[1]*s, axis[2]*s, math.cos(h))


def qrot(q, v):
    x, y, z, w = q
    ux, uy, uz = v
    cx = y*uz - z*uy; cy = z*ux - x*uz; cz = x*uy - y*ux
    return (ux + 2*(w*cx + y*cz - z*cy), uy + 2*(w*cy + z*cx - x*cz), uz + 2*(w*cz + x*cy - y*cx))


def qslerp(a, b, t):
    dot = sum(i*j for i, j in zip(a, b))
    if dot < 0:
        b = tuple(-c for c in b); dot = -dot
    if dot > .9995:
        r = tuple(i + t*(j - i) for i, j in zip(a, b))
    else:
        th = math.acos(dot); s = math.sin(th)
        r = tuple((math.sin((1-t)*th)*i + math.sin(t*th)*j) / s for i, j in zip(a, b))
    n = math.sqrt(sum(c*c for c in r))
    return tuple(c / n for c in r)


def add(a, b): return tuple(i + j for i, j in zip(a, b))
def sub(a, b): return tuple(i - j for i, j in zip(a, b))
def mul(a, k): return tuple(i * k for i in a)
def model_q(p): return tuple((c - 8) / 16 for c in p)


def body_quat(yaw_twist, roll, lean):
    return qmul(qaxis((0, 1, 0), yaw_twist), qmul(qaxis((0, 0, 1), roll), qaxis((1, 0, 0), lean)))


def arm_quat(rz, rx):
    return qmul(qaxis((0, 0, 1), rz), qaxis((1, 0, 0), rx))


def state(pose, scale=SCALE, weapon=False):
    """(translation, quaternion) of the body or of the arm+scythe display for a named pose."""
    yaw, roll, lean, shift = POSES[pose]["body"]
    qb = body_quat(yaw, roll, lean)
    uF = mul(FEET, scale)
    if not weapon:
        t = add(add(REST_T, shift), add(qrot(qb, mul(uF, -1)), uF))
        return t, qb
    rz, rx = POSES[pose]["arm"]
    qa = arm_quat(rz, rx)
    uS = mul(model_q(SHOULDER_PX), scale)
    inner = sub(sub(uS, qrot(qa, uS)), uF)
    t = add(add(REST_T, shift), add(qrot(qb, inner), uF))
    return t, qmul(qb, qa)


def apply(translation, quat, point_px, scale=SCALE):
    """Position of a model point (pixels) relative to the body entity."""
    return add(translation, qrot(quat, mul(model_q(point_px), scale)))


def interpolated(from_pose, to_pose, fraction, weapon=True):
    t0, q0 = state(from_pose, weapon=weapon); t1, q1 = state(to_pose, weapon=weapon)
    return add(mul(t0, 1 - fraction), mul(t1, fraction)), qslerp(q0, q1, fraction)


def nbt(scale, translation, quat, number):
    t = ",".join(number(c) + "f" for c in translation)
    q = ",".join(number(c) + "f" for c in quat)
    s = ",".join([number(scale) + "f"] * 3)
    return f"{{translation:[{t}],left_rotation:[{q}],scale:[{s}],right_rotation:[0f,1f,0f,0f]}}"


def trail_commands(number, steps=3, start="wind", end="swing", ticks=5):
    """Dust that follows the blade: for every swing tick, `steps` positions between the previous and the current visual pose."""
    out = {}
    for k in range(1, ticks + 1):
        lines = []
        for j in range(steps):
            f = (k - 1 + (j + 1) / steps) / ticks
            f = min(1.0, f)
            tr, q = interpolated(start, end, f)
            for index, p in enumerate(BLADE_PX):
                x, y, z = apply(tr, q, p)
                heat = index / (len(BLADE_PX) - 1)
                a = (1.0, .36 + .3 * heat, .24)
                b = (.18, .03, .08)
                lines.append(f"particle minecraft:dust_color_transition{{from_color:[{','.join(map(number, a))}],to_color:[{','.join(map(number, b))}],scale:{number(.5 + .25*heat)}}} ^{number(x)} ^{number(y)} ^{number(z)} 0 0 0 0 1 force @a[distance=..40]")
        out[k] = lines
    return out


def weapon_elements(cuboid):
    """Рука и коса в системе координат тела (рукоять уходит от земли выше головы, лезвие целиком в модели)."""
    return [
        cuboid([11.4, 14.4, 8.0], [14.1, 18.6, 11.0], "coat"),
        cuboid([12.7, 11.4, 9.9], [15.4, 15.4, 13.7], "fold"),
        cuboid([13.9, 11.7, 12.0], [16.0, 15.0, 14.0], "bone"),
        cuboid([14.4, -1.2, 12.3], [15.45, 29.8, 13.35], "brown"),
        cuboid([14.35, 26.1, 12.05], [15.9, 30.3, 13.65], "steel"),
        cuboid([14.9, 28.2, 12.1], [19.6, 31.5, 13.3], "steel"),
        cuboid([18.7, 27.8, 12.1], [23.1, 30.7, 13.3], "edge"),
        cuboid([22.0, 26.0, 12.1], [26.15, 29.3, 13.3], "steel"),
        cuboid([25.1, 23.95, 12.1], [29.15, 27.6, 13.25], "edge"),
        cuboid([28.0, 21.9, 12.2], [30.4, 25.9, 13.2], "steel"),
        cuboid([29.3, 19.4, 12.35], [30.8, 23.7, 13.05], "edge"),
    ]


def build_reaper_scene(pack, display_item, paint_ring, number):
    t = TIMELINE
    start = state("rest")
    spawn = nbt(.06, (0, -.10, 0), (0, 0, 0, 1), number)
    pack.function("reaper/scene",
                  "execute summon minecraft:item_display run function rimvisuals:reaper/body",
                  "execute summon minecraft:item_display run function rimvisuals:reaper/weapon")
    common = 'billboard:"fixed",item_display:"none",view_range:1.8f'
    pack.function("reaper/body", "tag @s add rv.reaper", "tp @s ~ ~ ~ ~ 0", "scoreboard players set @s rv.age 0",
                  f"data merge entity @s {{{common},item:{display_item('reaper')},shadow_radius:0.42f,brightness:{{block:10,sky:11}},transformation:{spawn}}}")
    pack.function("reaper/weapon", "tag @s add rv.scythe", "tp @s ~ ~ ~ ~ 0", "scoreboard players set @s rv.age 0",
                  f"data merge entity @s {{{common},item:{display_item('reaper_weapon')},brightness:{{block:13,sky:13}},transformation:{spawn}}}")
    pack.function("reaper/ring", *paint_ring(1.05, (.90, .20, .20), .6, 31))
    cracks = []
    for spoke in range(9):
        angle = spoke * math.tau / 9 + .11
        for point in range(1, 8):
            radius = .145 * point
            bend = math.sin(spoke * 4.2 + point * 2.4) * .18
            cracks.append(f"particle minecraft:dust{{color:[0.94,0.10,0.14],scale:0.5}} ~{number(radius*math.cos(angle+bend))} ~0.075 ~{number(radius*math.sin(angle+bend))} 0 0 0 0 1 force @a[distance=..40]")
    pack.function("reaper/cracks", *cracks)
    for k, lines in trail_commands(number, ticks=TIMELINE["swing"][1]).items():
        pack.function(f"reaper/trail_{k}", *lines)
    pack.function("reaper/hit_burst",
                  "particle minecraft:smoke ~ ~0.5 ~ 0.35 0.25 0.35 0.03 10 force @a[distance=..40]",
                  "particle minecraft:crit ~ ~0.7 ~ 0.4 0.3 0.4 0.25 8 force @a[distance=..40]")

    def move(tick, duration, pose, weapon, scale=SCALE, shape=None):
        tr, q = state(pose, scale, weapon)
        return f"execute if score @s rv.age matches {tick} run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{nbt(scale, tr, q, number)}}}"

    def fade(tick, duration, pose, weapon, scale, rise):
        tr, q = state(pose, scale, weapon)
        tr = add(tr, (0, rise, 0))
        return f"execute if score @s rv.age matches {tick} run data merge entity @s {{start_interpolation:0,interpolation_duration:{duration},transformation:{nbt(scale, tr, q, number)}}}"

    def sequence(weapon):
        return [move(*t["rise"][:1], t["rise"][1], "rest", weapon),
                move(t["wind"][0], t["wind"][1], "wind", weapon),
                move(t["swing"][0], t["swing"][1], "swing", weapon),
                move(t["follow"][0], t["follow"][1], "follow", weapon),
                move(t["settle"][0], t["settle"][1], "settle", weapon),
                fade(t["fade1"][0], t["fade1"][1], "settle", weapon, .55, .22),
                fade(t["fade2"][0], t["fade2"][1], "settle", weapon, .015, .5)]

    swing_start = t["swing"][0]
    pack.function("reaper/tick", "scoreboard players add @s rv.age 1", *sequence(False),
                  "execute if score @s rv.age matches 1 run function rimvisuals:reaper/ring",
                  "execute if score @s rv.age matches 1..8 run particle minecraft:smoke ~ ~0.25 ~ 0.26 0.2 0.26 0.012 3 force @a[distance=..40]",
                  "execute if score @s rv.age matches 6 run function rimvisuals:reaper/cracks",
                  f"execute if score @s rv.age matches {t['follow'][0]} run function rimvisuals:reaper/hit_burst",
                  f"execute if score @s rv.age matches {swing_start + 2} run playsound minecraft:entity.player.attack.sweep player @a[distance=..18] ~ ~ ~ 0.55 0.72",
                  f"execute if score @s rv.age matches {t['fade1'][0]}..{t['fade2'][0] + t['fade2'][1]} run particle minecraft:smoke ~ ~0.8 ~ 0.28 0.35 0.28 0.018 3 force @a[distance=..40]",
                  f"execute if score @s rv.age matches {t['end']}.. run kill @s")
    pack.function("reaper/weapon_tick", "scoreboard players add @s rv.age 1", *sequence(True),
                  *(f"execute if score @s rv.age matches {swing_start + k} run function rimvisuals:reaper/trail_{k}" for k in range(1, t['swing'][1] + 1)),
                  f"execute if score @s rv.age matches {t['end']}.. run kill @s")
