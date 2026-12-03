"""Contact sheet of the kill figures from the real model JSON and keyframes (software renderer, no Minecraft)."""
import json, math, sys, zipfile
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
import vanilla_fx_figures as F
from vanilla_fx_reaper import qrot, model_q, add, mul

PALETTE = {}
def load(zip_path):
    z = zipfile.ZipFile(zip_path)
    models = {}
    for n in z.namelist():
        if n.startswith("assets/rimvisuals/models/item/") and n.endswith(".json"):
            data = json.loads(z.read(n)); models[Path(n).stem] = data.get("elements", [])
    return models

def color_of(key):
    from build_vanilla_fx import PALETTE as P
    return P[key.lstrip("#")]

FACES = {"north": ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, -1)), "south": ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), (0, 0, 1)),
         "west": ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0), (-1, 0, 0)), "east": ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), (1, 0, 0)),
         "down": ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), (0, -1, 0)), "up": ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), (0, 1, 0))}

def draw_part(draw, elements, pose, cam, origin, scale_px):
    polys = []
    for e in elements:
        lo, hi = e["from"], e["to"]
        for name, (a, b, c, d, normal) in FACES.items():
            pts = []
            for corner in (a, b, c, d):
                p = [lo[i] + (hi[i] - lo[i]) * corner[i] for i in range(3)]
                world = add(pose["t"], qrot(pose["q"], mul(model_q(p), pose["s"])))
                pts.append(cam(world))
            n = qrot(pose["q"], normal)
            light = max(0.4, .6 + .4 * (n[1] * .7 + n[0] * .3 + n[2] * -.4))
            col = color_of(e["faces"][name]["texture"])
            depth = sum(p[2] for p in pts) / 4
            polys.append((depth, [(origin[0] + p[0] * scale_px, origin[1] - p[1] * scale_px) for p in pts], tuple(int(min(255, c * light)) for c in col)))
    for _, poly, col in sorted(polys, key=lambda x: x[0]):
        draw.polygon(poly, fill=col)

def make_cam(yaw=-38, pitch=24):
    ya, pa = math.radians(yaw), math.radians(pitch)
    def cam(p):
        x, y, z = p
        x2, z2 = x * math.cos(ya) + z * math.sin(ya), -x * math.sin(ya) + z * math.cos(ya)
        y2, z3 = y * math.cos(pa) - z2 * math.sin(pa), y * math.sin(pa) + z2 * math.cos(pa)
        return (x2, y2, z3)
    return cam

def sheet(name, parts, ticks, out, size=210, scale=62, yaw=-38, ground=-.15, height=None, base=.78, label=None):
    height = height or size
    cam = make_cam(yaw)
    cols = len(ticks)
    img = Image.new("RGB", (size * cols, height + 22), (22, 24, 30))
    d = ImageDraw.Draw(img)
    for i, tick in enumerate(ticks):
        ox, oy = i * size + size / 2, height * base
        x0 = [cam((x, ground, z)) for x, z in ((-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6))]
        d.polygon([(ox + p[0] * scale * .7, oy - p[1] * scale * .7) for p in x0], fill=(36, 40, 48))
        d.ellipse((ox - 4, oy - 4, ox + 4, oy + 4), outline=(90, 90, 110))
        for elements, keys in parts:
            pose = F.pose_at(keys, tick, keys[0])
            if pose["s"] > .03:
                draw_part(d, elements, pose, cam, (ox, oy), scale * .7)
        d.text((i * size + 6, height + 4), f"{label or name} t={tick}", fill=(200, 200, 210))
    img.save(out)

if __name__ == "__main__":
    models = load(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True)
    body = F.shahed_keys()
    sheet("шахед", [(models["shahed"], body), (models["shahed_prop"], F.shahed_prop_keys(body))], [1, 4, 7, 10, 12, 14], out / "shahed.png", size=240, height=330, scale=26, yaw=-78, base=.86, label="shahed")
    ok = F.ovum_keys()
    sheet("овуляция", [(models["ovum_nucleus"], ok["nucleus"]), (models["ovum_shell"], ok["shell"]), (models["ovum_corona"], ok["corona"])], [1, 6, 12, 20, 33, 38, 41, 46], out / "ovulation.png", size=230, scale=84, base=.7, label="ovum")
    pk = [F.seal_panel_keys(i) for i in range(6)]
    parts = [(models["seal_panel"], k) for k in pk] + [(models["seal_frame"], F.seal_frame_keys())]
    sheet("заточение", parts, [2, 6, 9, 12, 14, 16, 22, 28, 34, 36], out / "prison.png", size=170, label="prison")
    print("ok")
