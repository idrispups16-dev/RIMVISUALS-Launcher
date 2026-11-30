"""Bounded own-inventory snapshots for the linked vanilla overlay."""

import json


STORAGE = 'rimvisuals:inventory_wire'
VIEWER = '@a[gamemode=!spectator,tag=rv.fx_link,tag=rv.inventory_hud_on,limit=1]'
PREFIX = 'RIMVISUALS FX 1 INV '


def build_inventory_wire(pack):
    pack.function('inventory_wire/tick',
                  'execute if score #rv_invwire_wait rv.var matches 1.. run scoreboard players remove #rv_invwire_wait rv.var 1',
                  f'execute unless entity {VIEWER} run return run function rimvisuals:inventory_wire/invalidate',
                  'execute store result score #rv_invwire_players rv.var if entity @a',
                  'execute unless score #rv_invwire_players rv.var matches 1 run return run function rimvisuals:inventory_wire/invalidate',
                  f'execute unless score {VIEWER} rv.fx_leave = {VIEWER} rv.fx_join run return run function rimvisuals:inventory_wire/invalidate',
                  'execute if score #rv_invwire_wait rv.var matches 1.. run return 0',
                  f'execute as {VIEWER} run function rimvisuals:inventory_wire/collect')
    pack.function('inventory_wire/relink',
                  f'execute if data storage {STORAGE} latest run data remove storage {STORAGE} latest',
                  f'execute if data storage {STORAGE} scratch run data remove storage {STORAGE} scratch')
    pack.function('inventory_wire/reset',
                  'function rimvisuals:inventory_wire/relink',
                  'scoreboard players set #rv_invwire_owner rv.var 0')
    off = json.dumps({'text': PREFIX + 'OFF', 'color': 'dark_gray'}, separators=(',', ':'))
    pack.function('inventory_wire/invalidate',
                  'execute unless score #rv_invwire_owner rv.var matches 1.. run return 0',
                  'execute as @a[tag=rv.fx_link] if score @s rv.id = #rv_invwire_owner rv.var '
                  'if score @s rv.fx_leave = #rv_invwire_leave rv.var if score @s rv.fx_leave = @s rv.fx_join '
                  f'run tellraw @s {off}',
                  'function rimvisuals:inventory_wire/reset')
    # Project IDs and byte slots directly from the inventory. Custom stack components never enter storage.
    # Read the count from the matching live slot, including items whose saved count defaults to one.
    pack.function('inventory_wire/collect',
                  'scoreboard players set #rv_invwire_wait rv.var 10',
                  f'data modify storage {STORAGE} scratch set value {{slots:[],ids:[],rows:[]}}',
                  f'data modify storage {STORAGE} scratch.slots append from entity @s Inventory[].Slot',
                  f'data modify storage {STORAGE} scratch.ids append from entity @s Inventory[].id',
                  f'execute store result score #rv_invwire_slots rv.var run data get storage {STORAGE} scratch.slots',
                  f'execute store result score #rv_invwire_ids rv.var run data get storage {STORAGE} scratch.ids',
                  'execute if score #rv_invwire_slots rv.var matches 0..36 if score #rv_invwire_slots rv.var = #rv_invwire_ids rv.var run function rimvisuals:inventory_wire/snapshot',
                  f'data remove storage {STORAGE} scratch')
    pack.function('inventory_wire/snapshot',
                  'function rimvisuals:inventory_wire/scan',
                  'scoreboard players set #rv_invwire_changed rv.var 0',
                  f'execute store success score #rv_invwire_changed rv.var run data modify storage {STORAGE} latest set from storage {STORAGE} scratch.rows',
                  'execute if score #rv_invwire_changed rv.var matches 1 run function rimvisuals:inventory_wire/send')
    pack.function('inventory_wire/scan',
                  f'execute unless data storage {STORAGE} scratch.slots[0] run return 0',
                  f'execute store result score #rv_invwire_slot rv.var run data get storage {STORAGE} scratch.slots[0]',
                  'execute if score #rv_invwire_slot rv.var matches 0..35 run function rimvisuals:inventory_wire/row',
                  f'data remove storage {STORAGE} scratch.slots[0]',
                  f'data remove storage {STORAGE} scratch.ids[0]',
                  'function rimvisuals:inventory_wire/scan')
    pack.function('inventory_wire/row',
                  f'data modify storage {STORAGE} scratch.row set value {{}}',
                  f'data modify storage {STORAGE} scratch.row.namespace set string storage {STORAGE} scratch.ids[0] 0 10',
                  f'execute unless data storage {STORAGE} scratch.row{{namespace:"minecraft:"}} run return 0',
                  f'data modify storage {STORAGE} scratch.row.id set from storage {STORAGE} scratch.ids[0]',
                  f'execute store result storage {STORAGE} scratch.row.slot int 1 run scoreboard players get #rv_invwire_slot rv.var',
                  'scoreboard players set #rv_invwire_count rv.var 0',
                  f'execute if score #rv_invwire_slot rv.var matches 0..8 run function rimvisuals:inventory_wire/hotbar with storage {STORAGE} scratch.row',
                  'execute if score #rv_invwire_slot rv.var matches 9..35 run function rimvisuals:inventory_wire/main',
                  'execute unless score #rv_invwire_count rv.var matches 1..99 run return 0',
                  f'execute store result storage {STORAGE} scratch.row.count int 1 run scoreboard players get #rv_invwire_count rv.var',
                  f'function rimvisuals:inventory_wire/append with storage {STORAGE} scratch.row')
    pack.function('inventory_wire/hotbar',
                  '$execute store result score #rv_invwire_count rv.var if items entity @s hotbar.$(slot) *')
    pack.function('inventory_wire/main',
                  'scoreboard players operation #rv_invwire_index rv.var = #rv_invwire_slot rv.var',
                  'scoreboard players remove #rv_invwire_index rv.var 9',
                  f'execute store result storage {STORAGE} scratch.row.index int 1 run scoreboard players get #rv_invwire_index rv.var',
                  f'function rimvisuals:inventory_wire/main_count with storage {STORAGE} scratch.row')
    pack.function('inventory_wire/main_count',
                  '$execute store result score #rv_invwire_count rv.var if items entity @s inventory.$(index) *')
    pack.function('inventory_wire/append',
                  f'$data modify storage {STORAGE} scratch.rows append value "$(slot),$(id),$(count)"')
    empty = json.dumps({'text': PREFIX + '-', 'color': 'dark_gray'}, separators=(',', ':'))
    snapshot = json.dumps([
        {'text': PREFIX, 'color': 'dark_gray'},
        {'nbt': 'latest[]', 'storage': STORAGE, 'interpret': False, 'separator': {'text': ';'}, 'color': 'dark_gray'},
    ], separators=(',', ':'))
    pack.function('inventory_wire/send',
                  'execute unless score @s rv.id matches 1.. run function rimvisuals:player/id',
                  'execute unless score @s rv.id matches 1.. run return 0',
                  'scoreboard players operation #rv_invwire_owner rv.var = @s rv.id',
                  'scoreboard players operation #rv_invwire_leave rv.var = @s rv.fx_leave',
                  f'execute unless data storage {STORAGE} latest[0] run return run tellraw @s {empty}',
                  f'tellraw @s {snapshot}')
