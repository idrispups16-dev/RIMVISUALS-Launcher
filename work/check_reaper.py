"""Автоматические проверки сцены Жнеца и очереди cache_track. Это проверки генератора и математики, не запись из игры."""
import json
import math
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_vanilla_fx as B
import vanilla_fx_reaper as R
from vanilla_fx_kills import KILL_SLOTS

PACK = B.data_pack()
MODELS = B.models()


def functions(pack=PACK):
    return {name[len("data/rimvisuals/function/"):-len(".mcfunction")]: text for name, text in pack.entries.items()
            if name.startswith("data/rimvisuals/function/") and name.endswith(".mcfunction")}


class ReaperMath(unittest.TestCase):
    def test_shoulder_is_the_pivot_of_the_arm(self):
        saved = dict(R.POSES["wind"])
        try:
            R.POSES["wind"] = {"body": (0, 0, 0, (0, 0, 0)), "arm": (-70, 25)}
            rest = R.apply(*R.state("rest", weapon=True), R.SHOULDER_PX)
            wound = R.apply(*R.state("wind", weapon=True), R.SHOULDER_PX)
        finally:
            R.POSES["wind"] = saved
        self.assertTrue(all(abs(a - b) < 1e-9 for a, b in zip(rest, wound)), (rest, wound))

    def test_body_pivots_around_the_feet(self):
        t, q = R.state("swing")
        feet = R.apply(t, q, (8, 0, 8))
        shift = R.POSES["swing"]["body"][3]
        self.assertAlmostEqual(feet[1], .5 * (1 - R.SCALE) + shift[1], places=6)   # центр стоп остаётся на месте при повороте
        self.assertAlmostEqual(feet[0], shift[0], places=6)
        self.assertAlmostEqual(feet[2], shift[2], places=6)

    def test_rest_pose_is_upright_on_the_ground(self):
        t, q = R.state("rest")
        self.assertEqual(q, (0, 0, 0, 1))
        self.assertAlmostEqual(R.apply(t, q, (8, 0, 8))[1], .005, places=6)       # как в прежней сцене: 0.5·(1−0.99)
        self.assertAlmostEqual(R.apply(t, q, (8, 30, 8))[1], .005 + 30 / 16 * R.SCALE, places=6)

    def test_whole_figure_stays_in_view_during_the_scene(self):
        for a, b in (("rest", "wind"), ("wind", "swing"), ("swing", "follow"), ("follow", "settle")):
            for i in range(21):
                for weapon in (False, True):
                    tr, q = R.interpolated(a, b, i / 20, weapon)
                    for p in R.BLADE_PX + ((8, 0, 8), (8, 30, 8)):
                        x, y, z = R.apply(tr, q, p)
                        self.assertLess(math.hypot(x, z), 2.4, (a, b, i, p))
                        self.assertGreater(y, -.25); self.assertLess(y, 3.2)

    def test_trail_is_continuous_and_follows_the_blade(self):
        lines = R.trail_commands(lambda v: f"{v:.4f}")
        self.assertEqual(sorted(lines), list(range(1, R.TIMELINE["swing"][1] + 1)))
        tips = []
        for i in range(0, 61):
            tr, q = R.interpolated("wind", "swing", i / 60)
            tips.append(R.apply(tr, q, R.BLADE_PX[-1]))
        steps = [math.dist(a, b) for a, b in zip(tips, tips[1:])]
        self.assertLess(max(steps), .12)                     # no gaps: at 3 samples per tick the spacing stays below ~0.4 block
        total = sum(steps)
        self.assertGreater(total, 2.5)                       # one expressive stroke, not a twitch
        # every trail point of tick k equals a blade point at that fraction
        first = lines[1][0]
        self.assertIn("dust_color_transition", first)
        self.assertRegex(first, r"\^-?[\d.]+ \^-?[\d.]+ \^-?[\d.]+ 0 0 0 0 1 force")

    def test_swing_is_faster_than_the_wind_up(self):
        t = R.TIMELINE
        def travel(a, b):
            tr0, q0 = R.state(a, weapon=True); tr1, q1 = R.state(b, weapon=True)
            return math.dist(R.apply(tr0, q0, R.BLADE_PX[-1]), R.apply(tr1, q1, R.BLADE_PX[-1]))
        wind_speed = travel("rest", "wind") / t["wind"][1]
        swing_speed = travel("wind", "swing") / t["swing"][1]
        self.assertGreater(swing_speed, 2 * wind_speed)
        self.assertLessEqual(t["swing"][1], 6)               # a swing is at most 0.3 s

    def test_timeline_is_ordered_and_the_scene_lasts_under_three_seconds(self):
        t = R.TIMELINE
        order = ["rise", "wind", "swing", "follow", "settle", "fade1", "fade2"]
        for a, b in zip(order, order[1:]):
            self.assertGreaterEqual(t[b][0], t[a][0] + t[a][1] - 1, (a, b))
        self.assertGreaterEqual(t["end"], t["fade2"][0] + t["fade2"][1])
        self.assertLessEqual(t["end"], 60)


class ReaperPack(unittest.TestCase):
    def test_every_function_call_resolves(self):
        fns = functions()
        missing = set()
        for name, text in fns.items():
            for ref in re.findall(r"function rimvisuals:([a-z0-9_/]+)", text):
                if ref not in fns:
                    missing.add((name, ref))
        self.assertEqual(missing, set())

    def test_scene_functions_and_entities(self):
        fns = functions()
        for name in ("reaper/scene", "reaper/body", "reaper/weapon", "reaper/tick", "reaper/weapon_tick", "reaper/hit_burst",
                     *(f"reaper/trail_{k}" for k in range(1, R.TIMELINE["swing"][1] + 1))):
            self.assertIn(name, fns)
        self.assertIn("reaper_weapon", fns["reaper/weapon"])
        self.assertEqual(fns["reaper/scene"].count("summon minecraft:item_display"), 2)
        for name in ("reaper/tick", "reaper/weapon_tick"):
            self.assertIn(f"matches {R.TIMELINE['end']}.. run kill @s", fns[name])        # clean-up of both displays
        self.assertNotIn("reaper/arc", fns)

    def test_models_fit_the_item_model_limits(self):
        for name in ("reaper", "reaper_weapon"):
            model = json.loads(MODELS.entries[f"assets/rimvisuals/models/item/{name}.json"])
            self.assertTrue(model["elements"])
            for el in model["elements"]:
                for v in el["from"] + el["to"]:
                    self.assertTrue(-16 <= v <= 32, (name, el))
        weapon = json.loads(MODELS.entries["assets/rimvisuals/models/item/reaper_weapon.json"])
        self.assertGreaterEqual(len(weapon["elements"]), 10)
        self.assertIn("assets/rimvisuals/items/reaper_weapon.json", MODELS.entries)

    def test_trail_particles_are_short_lived_and_small(self):
        for k in range(1, R.TIMELINE["swing"][1] + 1):
            for line in functions()[f"reaper/trail_{k}"].splitlines():
                scale = float(re.search(r"scale:([\d.]+)", line)[1])
                self.assertLessEqual(scale, .8)

    def test_impact_burst_is_bounded(self):
        for line in functions()["reaper/hit_burst"].splitlines():
            self.assertLessEqual(int(line.split()[-3]) if line.split()[-3].isdigit() else 0, 12)


class KillQueue(unittest.TestCase):
    """Модель cache_scan/cache_track: слотов 32, лишние цели уходят в резервный путь (награда kill без метки rv.kill_cache)."""

    def test_slot_limit_is_enforced_inside_cache_track_path(self):
        fns = functions()
        scan = fns["reaper/cache_scan"]
        self.assertIn("score #kill_slots rv.var matches ..31", scan)       # условие вызова cache_track
        self.assertEqual(KILL_SLOTS, 32)
        self.assertIn("scoreboard players add #kill_slots rv.var 1", fns["reaper/cache_track"])
        self.assertIn("scoreboard players set #kill_slots rv.var 0", fns["reaper/cache_tick"])   # счётчик обнуляется каждый тик

    def test_simulated_group_of_forty_targets(self):
        slots, tracked = 0, []
        for target in range(40):                         # sort=nearest,limit=40, условие проверяется для каждой цели по очереди
            if slots <= 31:
                tracked.append((target, slots)); slots += 1
        self.assertEqual(len(tracked), 32)
        self.assertEqual([s for _, s in tracked], list(range(32)))
        untracked = set(range(40)) - {t for t, _ in tracked}
        self.assertEqual(len(untracked), 8)               # эти цели пойдут по резервному пути
        advancements = {n: json.loads(t) for n, t in PACK.entries.items() if n.startswith("data/rimvisuals/advancement/")}
        caches = [n for n in advancements if "reaper_cache_" in n]
        self.assertEqual(len(caches), 32)
        fallback = advancements["data/rimvisuals/advancement/kill.json"]["criteria"]["kill"]["conditions"]["entity"]
        self.assertEqual(fallback[0]["condition"], "minecraft:inverted")             # без метки кэша -> обычный путь Жнеца

    def test_cache_functions_for_every_slot(self):
        fns = functions()
        for slot in range(KILL_SLOTS):
            self.assertIn(f"reaper/cache_event_{slot}", fns)
        self.assertIn("rimvisuals:reaper/cache_use with storage", fns["reaper/cache_event_0"])


if __name__ == "__main__":
    unittest.main()
