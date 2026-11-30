"""Bounded Minecraft command ray traversal for Block Overlay."""


AXES = "xyz"
GRID = 64
RANGE = 4.9
LIMIT = 16


def set_score(name, value):
    return f"scoreboard players set #bo_{name} rv.var {value}"


def operation(name, operator, source):
    return f"scoreboard players operation #bo_{name} rv.var {operator} #bo_{source} rv.var"


def if_score(name, condition, command):
    return f"execute if score #bo_{name} rv.var {condition} run {command}"


def test_box(box):
    """Intersect a voxel box against the interval already clipped to its cell."""
    commands = [operation("enter", "=", "near"), operation("exit", "=", "far")]
    for index, axis in enumerate(AXES):
        low, high = (int(box[index + side] * (GRID // 16)) for side in (0, 3))
        if (low, high) == (0, GRID):
            continue
        direction = f"direction_{axis}"
        commands.append(f"execute if score #bo_{direction} rv.var matches 0 "
                        f"unless score #bo_origin_{axis} rv.var matches {low}..{high} run return 0")
        for name, coordinate in (("low", low), ("high", high)):
            commands.extend((
                operation(name, "=", f"rate_{axis}"),
                operation(name, "*=", f"constant_{coordinate}"),
                operation(name, "+=", f"plane_{axis}"),
            ))
        for sign, start, end in (("1..", "low", "high"), ("..-1", "high", "low")):
            commands.extend((
                if_score(direction, f"matches {sign}", operation("enter", ">", start)),
                if_score(direction, f"matches {sign}", operation("exit", "<", end)),
            ))
    return (*commands, if_score("enter", "< #bo_exit rv.var", "return 1"), "return 0")


def build_block_ray(pack, families):
    box_functions = {}
    shape_functions = {}
    constants = {-1, 0, GRID}

    def shape_function(boxes):
        key = tuple(sorted(boxes))
        if key in shape_functions:
            return shape_functions[key]
        paths = []
        for box in key:
            if box not in box_functions:
                path = f"world/ray_box_{len(box_functions)}"
                constants.update(int(value * (GRID // 16)) for value in box)
                pack.function(path, *test_box(box))
                box_functions[box] = path
            paths.append(box_functions[box])
        if len(paths) == 1:
            path = paths[0]
        else:
            path = f"world/ray_volume_{len(shape_functions)}"
            pack.function(path, *(command for part in paths for command in (
                f"execute store result score #bo_part rv.var run function rimvisuals:{part}",
                if_score("part", "matches 1", "return 1"),
            )), "return 0")
        shape_functions[key] = path
        return path

    dispatch = []
    for index, (blocks, variants) in enumerate(families):
        path = f"world/ray_family_{index}"
        dispatch.append(f"execute if block ~ ~ ~ {blocks} run return run function rimvisuals:{path}")
        pack.function(path, *(f"execute if block ~ ~ ~ {blocks}{state} "
                              f"run return run function rimvisuals:{shape_function(boxes)}"
                              for state, boxes in variants),
                      "return 1")
    pack.function("world/ray_shape",
                  "execute if block ~ ~ ~ #rimvisuals:ray_pass unless block ~ ~ ~ #rimvisuals:thin_outline run return 0",
                  *dispatch, "return 1")

    # A 1/64-block absolute position fits a scoreboard even at the world border.
    # Splitting off the block coordinate leaves local fractions and short deltas.
    pack.function("world/ray_constants", *(set_score(f"constant_{value}", value) for value in sorted(constants)))
    pack.function("world/block",
                  "execute anchored eyes positioned ^ ^ ^ run return run function rimvisuals:world/ray_begin")
    pack.function("world/ray_begin",
                  f"execute unless score #bo_constant_{GRID} rv.var matches {GRID} run function rimvisuals:world/ray_constants",
                  set_score("ready", 0),
                  "execute store result score #bo_ready rv.var run execute summon minecraft:marker run function rimvisuals:world/ray_probe",
                  if_score("ready", "matches 0", "return 0"),
                  "function rimvisuals:world/ray_init",
                  "execute align xyz run return run function rimvisuals:world/block_step")
    pack.function("world/ray_probe",
                  *(command for index, axis in enumerate(AXES) for command in (
                      f"execute store result score #bo_origin_{axis} rv.var run data get entity @s Pos[{index}] {GRID}",
                      f"execute store result score #bo_cell_{axis} rv.var run data get entity @s Pos[{index}] 1",
                  )),
                  f"tp @s ^ ^ ^{RANGE}",
                  *(command for index, axis in enumerate(AXES) for command in (
                      f"execute store result score #bo_direction_{axis} rv.var run data get entity @s Pos[{index}] {GRID}",
                      operation(f"direction_{axis}", "-=", f"origin_{axis}"),
                      operation(f"cell_{axis}", "*=", f"constant_{GRID}"),
                      operation(f"origin_{axis}", "-=", f"cell_{axis}"),
                  )),
                  "kill @s",
                  "return 1")

    # All boundary times share a denominator: the product of nonzero axis deltas.
    # Advancing into another cell therefore needs only additions and comparisons.
    init = []
    for axis in AXES:
        direction, absolute = f"direction_{axis}", f"abs_{axis}"
        init.extend((
            operation(absolute, "=", direction),
            if_score(direction, "matches ..-1", operation(absolute, "*=", "constant_-1")),
            if_score(direction, "matches 0", set_score(absolute, 1)),
        ))
    init.extend((operation("end", "=", "abs_x"),
                 operation("end", "*=", "abs_y"),
                 operation("end", "*=", "abs_z"),
                 set_score("near", 0), set_score("steps", 0)))
    for axis in AXES:
        other, third = (value for value in AXES if value != axis)
        direction, rate, stride = f"direction_{axis}", f"rate_{axis}", f"stride_{axis}"
        bound, plane = f"next_{axis}", f"plane_{axis}"
        init.extend((
            operation(rate, "=", f"abs_{other}"),
            operation(rate, "*=", f"abs_{third}"),
            operation(stride, "=", rate),
            operation(stride, "*=", f"constant_{GRID}"),
            set_score(bound, 4096),
            if_score(direction, "matches ..-1", operation(bound, "=", f"origin_{axis}")),
            if_score(direction, "matches 1..", set_score(bound, GRID)),
            if_score(direction, "matches 1..", operation(bound, "-=", f"origin_{axis}")),
            operation(bound, "*=", rate),
            operation(plane, "=", bound),
            if_score(direction, "matches 1..", operation(plane, "-=", stride)),
            if_score(direction, "matches ..-1", operation(rate, "*=", "constant_-1")),
        ))
        positive = " ".join("~1" if value == axis else "~" for value in AXES)
        negative = " ".join("~-1" if value == axis else "~" for value in AXES)
        pack.function(f"world/ray_next_{axis}",
                      operation("near", "=", bound),
                      operation(bound, "+=", stride),
                      operation(plane, "+=", stride),
                      if_score(direction, "matches 1..",
                               f"return run execute positioned {positive} run function rimvisuals:world/block_step"),
                      f"return run execute positioned {negative} run function rimvisuals:world/block_step")
    pack.function("world/ray_init", *init)
    pack.function("world/block_step",
                  "scoreboard players add #bo_steps rv.var 1",
                  if_score("steps", f"matches {LIMIT + 1}..", "return 0"),
                  operation("far", "=", "end"),
                  *(operation("far", "<", f"next_{axis}") for axis in AXES),
                  set_score("hit", 0),
                  if_score("near", "< #bo_far rv.var",
                           "execute store result score #bo_hit rv.var run function rimvisuals:world/ray_shape"),
                  if_score("hit", "matches 1", "return run function rimvisuals:world/block_render"),
                  if_score("far", ">= #bo_end rv.var", "return 0"),
                  "execute if score #bo_next_x rv.var <= #bo_next_y rv.var "
                  "if score #bo_next_x rv.var <= #bo_next_z rv.var run return run function rimvisuals:world/ray_next_x",
                  if_score("next_y", "<= #bo_next_z rv.var", "return run function rimvisuals:world/ray_next_y"),
                  "return run function rimvisuals:world/ray_next_z")
