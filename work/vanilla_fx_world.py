"""World-space highlights and a compact target health readout."""

import math
from itertools import product

from vanilla_fx_block_ray import build_block_ray
from vanilla_fx_blocks import shape_edges, thin_shapes


def build_world_visuals(pack, number):
    pack.json('data/rimvisuals/tags/block/ray_pass.json', {'values': [
        '#minecraft:replaceable', 'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air',
    ]})
    pack.function('world/block_render',
                  'execute align xyz run function rimvisuals:world/block_shape', 'return 1')

    shapes = [('#minecraft:slabs[type=bottom]', 0, .5), ('#minecraft:slabs[type=top]', .5, 1)]
    shapes.extend((f'minecraft:snow[layers={layer}]', 0, layer / 8) for layer in range(1, 8))
    choices = []
    ray_families = {}
    for shape_id, (block, low, high) in enumerate(shapes, 1):
        function = f'world/block_edges_{shape_id}'
        choices.append(f'execute if block ~ ~ ~ {block} run return run function rimvisuals:{function} with storage rimvisuals:block_fx')
        pack.function(function, *block_edges(low, high, number), f'return {shape_id}')
        blocks, state = block.split('[', 1)
        ray_families.setdefault(blocks, []).append(('[' + state, ((0, low * 16, 0, 16, high * 16, 16),)))
    stairs = product(('bottom', 'top'), ('north', 'east', 'south', 'west'),
                     ('straight', 'inner_left', 'inner_right', 'outer_left', 'outer_right'))
    for shape_id, (half, facing, shape) in enumerate(stairs, len(shapes) + 1):
        function = f'world/block_edges_{shape_id}'
        state = f'[half={half},facing={facing},shape={shape}]'
        block = '#minecraft:stairs' + state
        choices.append(f'execute if block ~ ~ ~ {block} run return run function rimvisuals:{function} with storage rimvisuals:block_fx')
        pack.function(function, *edge_particles(stair_edges(half, facing, shape), number), f'return {shape_id}')
        boxes = tuple((x * 8, y * 8, z * 8, (x + 1) * 8, (y + 1) * 8, (z + 1) * 8)
                      for x, y, z in stair_cells(half, facing, shape))
        ray_families.setdefault('#minecraft:stairs', []).append((state, boxes))
    for family, (tag, variants) in enumerate(thin_shapes(pack), 1):
        group = f'world/block_family_{family}'
        choices.append(f'execute if block ~ ~ ~ {tag} run return run function rimvisuals:{group}')
        states = []
        ray_families[tag] = []
        for variant, (properties, boxes) in enumerate(variants, 1):
            shape_id = 100 + family * 20 + variant
            function = f'world/block_edges_{shape_id}'
            states.append(f'execute if block ~ ~ ~ {tag}{properties} run return run function rimvisuals:{function} with storage rimvisuals:block_fx')
            pack.function(function, *edge_particles(shape_edges(boxes), number), f'return {shape_id}')
            ray_families[tag].append((properties, boxes))
        pack.function(group, *states, 'function rimvisuals:world/block_edges with storage rimvisuals:block_fx', 'return 0')
    pack.function('world/block_shape', 'function rimvisuals:tune/block_prepare', *choices,
                  'function rimvisuals:world/block_edges with storage rimvisuals:block_fx', 'return 0')
    pack.function('world/block_edges', *block_edges(0, 1, number))
    build_block_ray(pack, ray_families.items())

    pack.function('world/health_read',
                  'function rimvisuals:hud/target_distance',
                  'execute store result score #health10 rv.var run data get entity @s Health 10',
                  'execute store result score #max10 rv.var run attribute @s minecraft:max_health get 10',
                  'function rimvisuals:target_wire/observe',
                  'scoreboard players operation #health_fraction rv.var = #health10 rv.var',
                  'scoreboard players operation #health_fraction rv.var %= #ten rv.var',
                  'scoreboard players operation #health10 rv.var /= #ten rv.var',
                  'scoreboard players operation #max10 rv.var /= #ten rv.var',
                  'execute store result storage rimvisuals:target hp int 1 run scoreboard players get #health10 rv.var',
                  'execute store result storage rimvisuals:target fraction int 1 run scoreboard players get #health_fraction rv.var',
                  'execute store result storage rimvisuals:target max int 1 run scoreboard players get #max10 rv.var',
                  'execute as @a[tag=rv.watch_source,tag=rv.health_on,limit=1] at @s run function rimvisuals:world/health_display with storage rimvisuals:target')
    pack.function('world/health_display', 'tag @s add rv.health_visible',
                  '$scoreboard players set @s rv.target_hp $(hp)',
                  '$scoreboard players set @s rv.target_frac $(fraction)',
                  '$scoreboard players set @s rv.target_max $(max)',
                  'scoreboard players operation @s rv.target_near = #hud_range rv.var',
                  'scoreboard players operation @s rv.target_rem = #hud_range_tail rv.var',
                  'tag @s add rv.target_hud_sent',
                  'function rimvisuals:hud/tick')
    pack.function('world/health_clear', 'tag @s remove rv.health_visible', 'function rimvisuals:target_wire/lost')

    for index, radius in enumerate((.46, .60)):
        points = []
        for dot in range(16):
            angle = math.tau * (dot + index / 2) / 16
            x, z = number(radius * math.cos(angle)), number(radius * math.sin(angle))
            points.append(f'$particle minecraft:dust{{color:$(aim_color),scale:0.61}} ~{x} ~0.07 ~{z} 0 0 0 0 1 normal @s')
        pack.function(f'world/target_ring_{index}', *points)
    pack.function('world/target_ring',
                  'execute unless score #clock rv.var matches 0 unless score #clock rv.var matches 3 run return 0',
                  'function rimvisuals:tune/focus_prepare',
                  'execute if score #clock rv.var matches 0 run return run function rimvisuals:world/target_ring_0 with storage rimvisuals:focus',
                  'function rimvisuals:world/target_ring_1 with storage rimvisuals:focus')
    pack.function('world/last_focus_enabled', 'execute on attacker if entity @s[tag=rv.last_focus_on] run return 1', 'return 0')
    pack.function('world/last_focus_record',
                  'execute unless score @s rv.id matches 1.. run function rimvisuals:player/id',
                  'scoreboard players operation #last_entity rv.var = @s rv.id',
                  'execute on attacker run function rimvisuals:world/last_focus_set')
    pack.function('world/last_focus_set', 'scoreboard players operation @s rv.focus_id = #last_entity rv.var',
                  'function rimvisuals:tune/focus_prepare',
                  'scoreboard players operation @s rv.focus_age = #focus_hold rv.var')
    pack.function('world/last_focus_view', 'tag @s add rv.last_focus_viewer',
                  'function rimvisuals:tune/focus_prepare',
                  'scoreboard players operation #last_entity rv.var = @s rv.focus_id',
                  'execute as @e[distance=..18,scores={rv.id=1..},sort=nearest] if score @s rv.id = #last_entity rv.var if data entity @s Health at @s run function rimvisuals:world/last_focus_render',
                  'tag @s remove rv.last_focus_viewer')
    pack.function('world/last_focus_render',
                  'function rimvisuals:world/last_focus_ring with storage rimvisuals:focus',
                  'function rimvisuals:world/last_silhouette')
    pack.function('world/last_focus_ring',
                  *(f'$particle minecraft:dust{{color:$(hit_color),scale:0.63}} ~{number(.67*math.cos(math.tau*dot/16))} ~0.1 ~{number(.67*math.sin(math.tau*dot/16))} 0 0 0 0 1 normal @a[tag=rv.last_focus_viewer,distance=..20]'
                    for dot in range(16)))
    build_focus_silhouettes(pack)

    pack.function('world/items',
                  'execute at @e[type=minecraft:item,distance=..16,nbt={OnGround:1b},sort=nearest,limit=12] run function rimvisuals:world/item_marker')
    pack.function('world/item_marker',
                  'particle minecraft:dust{color:[0.63,0.91,0.77],scale:0.78} ~ ~0.26 ~ 0.055 0.03 0.055 0.013 2 normal @s',
                  'particle minecraft:dust{color:[0.70,0.91,0.85],scale:0.43} ~ ~0.44 ~ 0.025 0.035 0.025 0.008 2 normal @s')


def build_focus_silhouettes(pack):
    # Native Glowing uses an entity's current team color. The particle rings remain viewer-specific.
    for path, source, enabled in (
        ('aim', 'watch_source', 'target_on'), ('last', 'last_focus_viewer', 'last_focus_on'),
    ):
        viewer = f'@a[gamemode=!spectator,tag=rv.fx_link,tag=rv.{source},tag=rv.{enabled},limit=1]'
        pack.function(f'world/{path}_silhouette',
                      'execute unless score #clock rv.var matches 0 run return 0',
                      f'execute unless entity {viewer} run return 0',
                      f'execute unless score {viewer} rv.fx_leave = {viewer} rv.fx_join run return 0',
                      'function rimvisuals:world/focus_glow')
    pack.function('world/focus_glow',
                  'execute store result score #rv_focus_players rv.var if entity @a',
                  'execute if score #rv_focus_players rv.var matches 1 run function rimvisuals:hitbox/native_glow')


def block_edges(low, high, number):
    bounds = ((-.028, 1.028), (low-.028, high+.028), (-.028, 1.028))
    points = set()
    for axis, (start, end) in enumerate(bounds):
        fixed = [index for index in range(3) if index != axis]
        for a in bounds[fixed[0]]:
            for b in bounds[fixed[1]]:
                for step in range(6):
                    point = [a, b]
                    point.insert(axis, start + (end - start) * step / 5)
                    points.add(tuple(point))
    yield from edge_particles(points, number)


def stair_cells(half, facing, shape):
    base = int(half == 'top')
    cells = {(x, base, z) for x, z in product(range(2), repeat=2)}
    axis, side = {'north': (1, 0), 'east': (0, 1), 'south': (1, 1), 'west': (0, 0)}[facing]
    left = {'north': 0, 'east': 0, 'south': 1, 'west': 1}[facing]
    for x, z in product(range(2), repeat=2):
        horizontal = (x, z)
        forward = horizontal[axis] == side
        corner = horizontal[1 - axis] == (left if shape.endswith('left') else 1 - left)
        occupied = {'straight': forward, 'inner': forward or corner, 'outer': forward and corner}[shape.split('_')[0]]
        if occupied:
            cells.add((x, 1 - base, z))
    return cells


def stair_edges(half, facing, shape):
    # A stair is a full half-block plus a subset of four quarter-blocks.
    cells = stair_cells(half, facing, shape)
    points = set()
    for axis in range(3):
        for along, a, b in product(range(2), range(3), range(3)):
            occupancy = []
            for da, db in product((-1, 0), repeat=2):
                cell = [a + da, b + db]
                cell.insert(axis, along)
                occupancy.append(tuple(cell) in cells)
            # Flat boundaries and internal seams contribute no outline.
            if sum(occupancy) not in (1, 3) and not (sum(occupancy) == 2 and occupancy[0] == occupancy[3]):
                continue
            boundary = (-.028, .5, 1.028)
            start, end = boundary[along:along + 2]
            for step in range(4):
                point = [boundary[a], boundary[b]]
                point.insert(axis, start + (end - start) * step / 3)
                points.add(tuple(point))
    return points


def edge_particles(points, number):
    for point in sorted({tuple(number(value) for value in point) for point in points}):
        position = ' '.join(f'~{value}' for value in point)
        yield f'$particle minecraft:dust{{color:$(rgb),scale:$(scale)}} {position} 0 0 0 0 1 normal @s'
