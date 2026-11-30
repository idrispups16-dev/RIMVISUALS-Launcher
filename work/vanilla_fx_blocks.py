"""World-space outlines for narrow blocks and connected block states."""

from itertools import product
from math import ceil


SIDES = ('north', 'east', 'south', 'west')
NORTH_PANEL = (0, 0, 13, 16, 16, 16)


def rotate_box(box, side):
    x1, y1, z1, x2, y2, z2 = box
    return {
        'north': box,
        'east': (16 - z2, y1, x1, 16 - z1, y2, x2),
        'south': (16 - x2, y1, 16 - z2, 16 - x1, y2, 16 - z1),
        'west': (z1, y1, 16 - x2, z2, y2, 16 - x1),
    }[side]


def connected_shapes(post, arm):
    for connected in product((False, True), repeat=4):
        properties = ','.join(f'{side}={str(on).lower()}' for side, on in zip(SIDES, connected))
        boxes = (post, *(rotate_box(arm, side) for side, on in zip(SIDES, connected) if on))
        yield f'[{properties}]', boxes


def door_shapes():
    for index, side in enumerate(SIDES):
        yield f'[facing={side},open=false]', (rotate_box(NORTH_PANEL, side),)
        for hinge, turn in (('left', 1), ('right', -1)):
            panel = rotate_box(NORTH_PANEL, SIDES[(index + turn) % len(SIDES)])
            yield f'[facing={side},open=true,hinge={hinge}]', (panel,)


def bed_shapes():
    mattress = (0, 3, 0, 16, 9, 16)
    head_legs = ((0, 0, 0, 3, 3, 3), (13, 0, 0, 16, 3, 3))
    for index, side in enumerate(SIDES):
        for part, leg_direction in (('head', side), ('foot', SIDES[(index + 2) % len(SIDES)])):
            yield f'[facing={side},part={part}]', (mattress, *(rotate_box(leg, leg_direction) for leg in head_legs))


def chest_shapes():
    for side, (half, box) in product(SIDES, (
        ('left', (1, 0, 1, 16, 14, 15)),
        ('right', (0, 0, 1, 15, 14, 15)),
    )):
        yield f'[facing={side},type={half}]', (rotate_box(box, side),)
    yield '', ((1, 0, 1, 15, 14, 15),)


def wall_shapes():
    heights = {'none': 0, 'low': 14, 'tall': 16}
    for up, *connections in product((True, False), *(heights for _ in SIDES)):
        if not up and all(connection == 'none' for connection in connections):
            continue
        boxes = [(4, 0, 4, 12, 16, 12)] if up else []
        for side, level in zip(SIDES, connections):
            if level != 'none':
                boxes.append(rotate_box((5, 0, 0, 11, heights[level], 11), side))
        properties = ','.join(f'{side}={level}' for side, level in zip(SIDES, connections))
        yield f'[up={str(up).lower()},{properties}]', tuple(boxes)


def thin_shapes(pack):
    tags = {
        'carpets': ['#minecraft:wool_carpets', 'minecraft:moss_carpet'],
        'panes': ['minecraft:glass_pane', 'minecraft:iron_bars', *(
            f'minecraft:{color}_stained_glass_pane' for color in (
                'white', 'orange', 'magenta', 'light_blue', 'yellow', 'lime', 'pink', 'gray',
                'light_gray', 'cyan', 'purple', 'blue', 'brown', 'green', 'red', 'black')), *(
            f'minecraft:{wax}{age}copper_bars' for wax, age in product(
                ('', 'waxed_'), ('', 'exposed_', 'weathered_', 'oxidized_')))],
        'chests': ['minecraft:chest', 'minecraft:trapped_chest', 'minecraft:ender_chest', '#minecraft:copper_chests'],
        'rods': ['minecraft:end_rod', '#minecraft:lightning_rods'],
    }
    for tag, blocks in tags.items():
        pack.json(f'data/rimvisuals/tags/block/{tag}.json', {'values': blocks})

    plate = ((1, 0, 1, 15, 1, 15),)
    vertical_rod = (6, 0, 6, 10, 16, 10)
    horizontal_rod = (6, 6, 0, 10, 10, 16)
    families = (
        ('#rimvisuals:carpets', [('', ((0, 0, 0, 16, 1, 16),))]),
        ('#minecraft:pressure_plates', [
            ('[powered=false]', plate),
            ('[power=0]', plate),
            ('', ((1, 0, 1, 15, .5, 15),)),
        ]),
        ('#minecraft:trapdoors', [
            ('[open=false,half=bottom]', ((0, 0, 0, 16, 3, 16),)),
            ('[open=false,half=top]', ((0, 13, 0, 16, 16, 16),)),
            *((f'[open=true,facing={side}]', (rotate_box(NORTH_PANEL, side),)) for side in SIDES),
        ]),
        ('#rimvisuals:panes', connected_shapes((7, 0, 7, 9, 16, 9), (7, 0, 0, 9, 16, 7))),
        ('#minecraft:fences', connected_shapes((6, 0, 6, 10, 16, 10), (6, 0, 0, 10, 16, 6))),
        ('#minecraft:doors', door_shapes()),
        ('#minecraft:beds', bed_shapes()),
        ('#rimvisuals:chests', chest_shapes()),
        ('#minecraft:rails', [
            *((f'[shape=ascending_{side}]', ((0, 0, 0, 16, 8, 16),)) for side in SIDES),
            ('', ((0, 0, 0, 16, 2, 16),)),
        ]),
        ('#minecraft:fence_gates', [
            (f'[facing={side},in_wall={str(in_wall).lower()}]',
             (rotate_box((0, 0, 6, 16, 13 if in_wall else 16, 10), side),))
            for side, in_wall in product(SIDES, (True, False))
        ]),
        ('minecraft:ladder', [(f'[facing={side}]', (rotate_box(NORTH_PANEL, side),)) for side in SIDES]),
        ('#rimvisuals:rods', [
            *((f'[facing={side}]', (rotate_box(horizontal_rod, side),)) for side in SIDES),
            ('', (vertical_rod,)),
        ]),
        # world/block_shape allots each family 20 IDs. The >20 wall variants belong last.
        ('#minecraft:walls', wall_shapes()),
    )
    pack.json('data/rimvisuals/tags/block/thin_outline.json', {
        'values': ['minecraft:snow', *(tag for tag, _ in families)],
    })
    yield from families


def shape_edges(boxes):
    planes = [sorted({box[axis + offset] for box in boxes for offset in (0, 3)}) for axis in range(3)]
    intervals = [list(zip(axis, axis[1:])) for axis in planes]
    cells = set()
    for indices in product(*(range(len(axis)) for axis in intervals)):
        midpoint = [sum(intervals[axis][index]) / 2 for axis, index in enumerate(indices)]
        if any(all(box[axis] < midpoint[axis] < box[axis + 3] for axis in range(3)) for box in boxes):
            cells.add(indices)

    points = set()
    for axis in range(3):
        first, second = (index for index in range(3) if index != axis)
        for along, a, b in product(range(len(intervals[axis])), range(len(planes[first])), range(len(planes[second]))):
            occupied = []
            for da, db in product((-1, 0), repeat=2):
                cell = [a + da, b + db]
                cell.insert(axis, along)
                occupied.append(tuple(cell) in cells)
            neighbors = sum(occupied)
            if neighbors not in (1, 3) and not (neighbors == 2 and occupied[0] == occupied[3]):
                continue
            start, end = intervals[axis][along]
            steps = ceil((end - start) / 3.2)
            for step in range(steps + 1):
                point = [planes[first][a], planes[second][b]]
                point.insert(axis, start + (end - start) * step / steps)
                points.add(tuple(value / 16 for value in point))
    return points
