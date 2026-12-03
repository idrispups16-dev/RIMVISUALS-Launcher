import math, re, sys, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import vanilla_fx_figures as F
from vanilla_fx_reaper import qrot, add, sub

def dist(a, b):
    return math.dist(a, b)

class Shahed(unittest.TestCase):
    keys = F.shahed_keys()

    def test_nose_hits_target(self):
        pose = F.pose_at(self.keys, F.SHAHED_IMPACT + 1, self.keys[0])
        self.assertLess(dist(F.local_point(pose, F.NOSE_PX), F.TARGET), .25)

    def test_dives_nose_first(self):
        pose = F.pose_at(self.keys, 8, self.keys[0])
        nose, tail = F.local_point(pose, F.NOSE_PX), F.local_point(pose, F.TAIL_PX)
        self.assertLess(nose[1], tail[1])        # нос ниже хвоста
        self.assertGreater(nose[2], tail[2])     # и впереди

    def test_accelerates_and_is_continuous(self):
        steps = [dist(F.pose_at(self.keys, t + 1, self.keys[0])["t"], F.pose_at(self.keys, t, self.keys[0])["t"])
                 for t in range(1, F.SHAHED_IMPACT)]
        self.assertGreater(steps[-1], steps[0] * 2)
        self.assertLess(max(steps), 2.6)

    def test_prop_stays_on_the_tail(self):
        body = self.keys
        prop = F.shahed_prop_keys(body)
        for tick in (3, 9, 13):
            a = F.local_point(F.pose_at(body, tick, body[0]), F.PROP_PX)
            b = F.local_point(F.pose_at(prop, tick, prop[0]), F.PROP_PX)
            self.assertLess(dist(a, b), .02)

    def test_prop_turns_every_tick(self):
        prop = F.shahed_prop_keys(self.keys)
        a, b = prop[3]["q"], prop[4]["q"]
        self.assertGreater(abs(sum(x * y for x, y in zip(a, b))), 0)   # кватернионы разные
        self.assertNotEqual(a, b)

class Prison(unittest.TestCase):
    def test_cube_closes(self):
        centers = []
        for i in range(6):
            keys = F.seal_panel_keys(i)
            arrive = F.SEAL_ARRIVE[i]
            pose = F.pose_at(keys, arrive + 1, keys[0])
            c = sub(pose["t"], (0, F.SEAL_CENTER_Y, 0))
            self.assertAlmostEqual(math.hypot(*c), F.SEAL_HALF, places=2)
            outward = qrot(pose["q"], (0, 0, 1))                       # внешняя сторона плиты
            self.assertGreater(sum(a * b for a, b in zip(outward, F.NORMALS[i])), .99)
            centers.append(c)
        for i in range(6):
            for j in range(i + 1, 6):
                self.assertGreater(dist(centers[i], centers[j]), F.SEAL_HALF)

    def test_staggered_arrival(self):
        self.assertEqual(list(F.SEAL_ARRIVE), sorted(set(F.SEAL_ARRIVE)))
        self.assertLess(F.SEAL_ARRIVE[-1], F.SEAL_BANDS)

    def test_shrinks_then_vanishes(self):
        k0 = F.seal_group(20)[2]; k1 = F.seal_group(F.SEAL_CRUSH)[2]
        self.assertEqual(F.seal_group(10)[2], 1.0)
        self.assertLess(k1, k0)
        self.assertLess(F.seal_group(F.SEAL_CRUSH + 3)[2], .2)

class Ovulation(unittest.TestCase):
    keys = F.ovum_keys()

    def test_rises_pulses_and_bursts(self):
        shell = self.keys["shell"]
        self.assertGreater(F.pose_at(shell, 10, shell[0])["t"][1], F.pose_at(shell, 1, shell[0])["t"][1] + .8)
        self.assertGreater(F.pose_at(shell, 14, shell[0])["s"], F.pose_at(shell, 17, shell[0])["s"])   # удар сердца
        self.assertGreater(F.pose_at(shell, F.OVUM_RUPTURE + 3, shell[0])["s"], F.pose_at(shell, 30, shell[0])["s"] * 1.5)
        self.assertLess(F.pose_at(shell, F.OVUM_RUPTURE + 12, shell[0])["s"], .1)

    def test_parts_share_center(self):
        for tick in (5, 18, 29):
            centers = [F.pose_at(self.keys[p], tick, self.keys[p][0])["t"] for p in self.keys]
            for c in centers[1:]:
                self.assertLess(dist(c, centers[0]), .15)

class PackChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_vanilla_fx as B
        cls.pack = B.data_pack()
        cls.models = B.models()

    def functions(self):
        base = "data/rimvisuals/function/"
        return {n[len(base):-len(".mcfunction")]: self.pack.entries[n] for n in self.pack.entries if n.startswith(base)}

    def text(self, value):
        return value.decode() if isinstance(value, bytes) else value

    def test_references_resolve(self):
        fns = self.functions()
        for name, body in fns.items():
            for ref in re.findall(r"function rimvisuals:([\w/]+)", self.text(body)):
                self.assertIn(ref, fns, f"{name} -> {ref}")

    def test_every_part_is_ticked_and_killed(self):
        fns = {k: self.text(v) for k, v in self.functions().items()}
        tick = fns["figures/tick"]
        for part in ("shahed/body_tick", "shahed/prop_tick", "ovulation/shell_tick", "ovulation/nucleus_tick",
                     "ovulation/corona_tick", "prison/frame_tick", *(f"prison/panel_{i}_tick" for i in range(6))):
            self.assertIn(part, tick)
            self.assertIn("run kill @s", fns[part])

    def test_scenes_end_in_time(self):
        for name, end in (("shahed/body_tick", F.SHAHED_END), ("ovulation/shell_tick", F.OVUM_END), ("prison/frame_tick", F.SEAL_END)):
            self.assertLessEqual(end, 60)
        self.assertLess(max(k["tick"] + k["duration"] for k in F.shahed_keys()), F.SHAHED_END)
        self.assertLess(max(k["tick"] + k["duration"] for ks in F.ovum_keys().values() for k in ks), F.OVUM_END)
        self.assertLess(max(k["tick"] + k["duration"] for i in range(6) for k in F.seal_panel_keys(i)), F.SEAL_END)

    def test_models_fit_the_item_model_limit(self):
        import json
        for name in ("shahed", "shahed_prop", "ovum_shell", "ovum_nucleus", "ovum_corona", "seal_panel", "seal_frame"):
            data = json.loads(self.text(self.models.entries[f"assets/rimvisuals/models/item/{name}.json"]))
            for e in data["elements"]:
                for v in e["from"] + e["to"]:
                    self.assertTrue(-16 <= v <= 32, (name, v))

    def test_particle_budget(self):
        fns = {k: self.text(v) for k, v in self.functions().items()}
        for name, body in fns.items():
            if name.startswith(("shahed/", "ovulation/", "prison/")):
                counts = [int(m) for m in re.findall(r"force @a\[distance=\.\.\d+\]", body) and
                          re.findall(r" (\d+) force", body)]
                self.assertLessEqual(sum(counts), 140, name)

if __name__ == "__main__":
    unittest.main()
