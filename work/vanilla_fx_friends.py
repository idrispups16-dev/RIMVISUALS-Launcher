"""Mutual local friends and explicitly shared positions in one vanilla world."""

import json


STORAGE = 'rimvisuals:friends'
REQUEST_RANGE = 12
REQUEST_TICKS = 1200
MAX_FRIENDS = 12
PEER_ACTIONS = (('rv.friend_ping', 'ping'), ('rv.friend_remove', 'remove'))


def friend_objectives():
    yield 'rv.friends', 'trigger'
    yield from ((name, 'trigger') for name, _ in PEER_ACTIONS)
    for name in ('from', 'to', 'at', 'from_leave', 'to_leave'):
        yield f'rv.fr_{name}', 'dummy'


def component(text, color='gray'):
    return {'text': text, 'color': color}


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def feedback(text, target='@s'):
    return f'tellraw {target} ' + json_text(component(f'RIMVISUALS · {text}'))


def online(role):
    return f'@a[gamemode=!spectator,scores={{rv.id=$({role})}},limit=1]'


def pair_filter(role, side):
    return f'{STORAGE} pairs[{{{side}:$({role})}}]'


def pair_between(reverse=False):
    owner, other = ('b', 'a') if reverse else ('a', 'b')
    return f'{STORAGE} pairs[{{{owner}:$(owner),{other}:$(other)}}]'


def build_friends(pack):
    triggers = (('rv.friends', 'use'), *((objective, f'{action}_request') for objective, action in PEER_ACTIONS))
    pack.function('friends/tick',
                  *(command for objective, name in triggers for command in (
                      f'execute as @a[scores={{{objective}=1..}}] at @s run function rimvisuals:friends/{name}',
                      f'scoreboard players set @a[scores={{{objective}=..-1}}] {objective} 0',
                      f'scoreboard players enable @a[gamemode=!spectator] {objective}',
                  )))
    pack.function('friends/use',
                  'scoreboard players operation #rv_friend_action rv.var = @s rv.friends',
                  'scoreboard players set @s rv.friends 0',
                  'execute unless score #rv_friend_action rv.var matches 1..5 run return 0',
                  'execute unless function rimvisuals:friends/prepare run return 0',
                  *(f'execute if score #rv_friend_action rv.var matches {number} run return run function rimvisuals:friends/{name}'
                    for number, name in enumerate(('request', 'accept', 'manage', 'manage', 'cancel'), 1)))
    pack.function('friends/prepare',
                  'execute if entity @s[gamemode=spectator] run return 0',
                  'execute unless score @s rv.id matches 1.. run function rimvisuals:player/id',
                  'execute unless score @s rv.id matches 1.. run return 0',
                  'scoreboard players operation #rv_friend_owner rv.var = @s rv.id',
                  f'execute store result storage {STORAGE} args.owner int 1 run scoreboard players get @s rv.id',
                  'return 1')

    # Project both orientations of the original durable edge format, including offline peers.
    pack.function('friends/load_own',
                  f'data modify storage {STORAGE} args.peer set from storage {STORAGE} args.owner',
                  f'function rimvisuals:friends/collect_peers with storage {STORAGE} args')
    pack.function('friends/collect_peers',
                  f'data modify storage {STORAGE} peers set value []',
                  *(f'$data modify storage {STORAGE} peers append from storage {pair_filter("peer", own)}.{other}'
                    for own, other in (('a', 'b'), ('b', 'a'))),
                  f'execute store result score #rv_friend_count rv.var run data get storage {STORAGE} peers')
    pack.function('friends/count_own', 'function rimvisuals:friends/load_own',
                  f'data remove storage {STORAGE} peers')
    pack.function('friends/count_other',
                  f'data modify storage {STORAGE} args.peer set from storage {STORAGE} args.other',
                  f'function rimvisuals:friends/collect_peers with storage {STORAGE} args',
                  f'data remove storage {STORAGE} peers')
    build_request(pack)
    build_accept(pack)
    build_management(pack)


def build_request(pack):
    pack.function('friends/request',
                  'function rimvisuals:friends/count_own',
                  f'execute if score #rv_friend_count rv.var matches {MAX_FRIENDS}.. run return run {feedback(f"Список друзей заполнен ({MAX_FRIENDS}).")}',
                  'scoreboard players set #rv_friend_other rv.var 0',
                  f'execute as @a[gamemode=!spectator,distance=..{REQUEST_RANGE},sort=nearest] unless score @s rv.id = #rv_friend_owner rv.var if score #rv_friend_other rv.var matches 0 run function rimvisuals:friends/candidate',
                  f'execute unless score #rv_friend_other rv.var matches 1.. run return run {feedback(f"В радиусе {REQUEST_RANGE} блоков нет игрока, которому можно отправить запрос.")}',
                  f'execute store result storage {STORAGE} args.other int 1 run scoreboard players get #rv_friend_other rv.var',
                  'execute store result score #rv_friend_now rv.var run time query gametime',
                  'function rimvisuals:friends/read_leave',
                  'scoreboard players operation #rv_friend_sent_leave rv.var = #rv_friend_seen_leave rv.var',
                  f'function rimvisuals:friends/offer with storage {STORAGE} args')
    pack.function('friends/candidate',
                  'execute unless score #rv_friend_other rv.var matches 0 run return 0',
                  'execute unless score @s rv.id matches 1.. run function rimvisuals:player/id',
                  f'execute if score @s rv.id matches 1.. store result storage {STORAGE} args.other int 1 run scoreboard players get @s rv.id',
                  f'execute if score @s rv.id matches 1.. run function rimvisuals:friends/free_candidate with storage {STORAGE} args')
    pack.function('friends/free_candidate',
                  *(f'$execute if data storage {pair_between(reverse)} run return 0' for reverse in (False, True)),
                  'function rimvisuals:friends/count_other',
                  f'execute if score #rv_friend_count rv.var matches {MAX_FRIENDS}.. run return 0',
                  'scoreboard players operation #rv_friend_other rv.var = @s rv.id')
    pack.function('friends/read_leave',
                  'scoreboard players set #rv_friend_seen_leave rv.var 0',
                  'execute if score @s rv.fx_leave matches 0.. run scoreboard players operation #rv_friend_seen_leave rv.var = @s rv.fx_leave')
    offer = [component('RIMVISUALS · Запрос от ', 'aqua'), {'selector': online('owner')},
             component(' · /trigger rv.friends set 2')]
    pack.function('friends/offer',
                  f'$execute unless entity {online("other")} run return run {feedback("Игрок вышел из игры.")}',
                  'scoreboard players set #rv_friend_delivered rv.var 0',
                  f'$execute as {online("other")} run function rimvisuals:friends/receive with storage {STORAGE} args',
                  f'execute unless score #rv_friend_delivered rv.var matches 1 run return run {feedback("У игрока уже есть действующий запрос.")}',
                  'scoreboard players operation @s rv.fr_to = #rv_friend_other rv.var',
                  feedback('Запрос отправлен. Он действует одну игровую минуту.'))
    pack.function('friends/receive',
                  'scoreboard players set #rv_friend_valid rv.var 0',
                  'execute if score @s rv.fr_from matches 1.. if score @s rv.fr_at matches 0.. if score @s rv.fr_from_leave matches 0.. run function rimvisuals:friends/check_inbox',
                  'execute if score #rv_friend_valid rv.var matches 1 run return 0',
                  'scoreboard players operation @s rv.fr_from = #rv_friend_owner rv.var',
                  'scoreboard players operation @s rv.fr_at = #rv_friend_now rv.var',
                  'scoreboard players operation @s rv.fr_from_leave = #rv_friend_sent_leave rv.var',
                  'function rimvisuals:friends/read_leave',
                  'scoreboard players operation @s rv.fr_to_leave = #rv_friend_seen_leave rv.var',
                  'scoreboard players set #rv_friend_delivered rv.var 1',
                  '$tellraw @s ' + json_text(offer))
    # Keep the sender shown to the recipient stable until that offer is answered or invalid.
    pack.function('friends/check_inbox',
                  'scoreboard players operation #rv_friend_age rv.var = #rv_friend_now rv.var',
                  'scoreboard players operation #rv_friend_age rv.var -= @s rv.fr_at',
                  f'execute unless score #rv_friend_age rv.var matches 0..{REQUEST_TICKS} run return 0',
                  'function rimvisuals:friends/read_leave',
                  'execute unless score @s rv.fr_to_leave = #rv_friend_seen_leave rv.var run return 0',
                  'scoreboard players operation #rv_friend_pending_target rv.var = @s rv.id',
                  'scoreboard players operation #rv_friend_expected_leave rv.var = @s rv.fr_from_leave',
                  f'execute store result storage {STORAGE} args.pending int 1 run scoreboard players get @s rv.fr_from',
                  f'function rimvisuals:friends/pending_online with storage {STORAGE} args')
    pack.function('friends/pending_online',
                  f'$execute as {online("pending")} if score @s rv.fr_to = #rv_friend_pending_target rv.var run function rimvisuals:friends/validate_sender')


def build_accept(pack):
    invalid = feedback('Нет действующего запроса от игрока в этой игре.')
    pack.function('friends/accept',
                  f'execute unless score @s rv.fr_from matches 1.. run return run {invalid}',
                  f'execute if score @s rv.fr_from = @s rv.id run return run {invalid}',
                  f'execute unless score @s rv.fr_at matches 0.. run return run {invalid}',
                  f'execute unless score @s rv.fr_from_leave matches 0.. run return run {invalid}',
                  'execute store result score #rv_friend_age rv.var run time query gametime',
                  'scoreboard players operation #rv_friend_age rv.var -= @s rv.fr_at',
                  f'execute unless score #rv_friend_age rv.var matches 0..{REQUEST_TICKS} run return run {invalid}',
                  'function rimvisuals:friends/read_leave',
                  f'execute unless score @s rv.fr_to_leave = #rv_friend_seen_leave rv.var run return run {invalid}',
                  'scoreboard players operation #rv_friend_expected_leave rv.var = @s rv.fr_from_leave',
                  'scoreboard players operation #rv_friend_other rv.var = @s rv.fr_from',
                  f'execute store result storage {STORAGE} args.other int 1 run scoreboard players get @s rv.fr_from',
                  f'function rimvisuals:friends/accept_from with storage {STORAGE} args')
    pack.function('friends/accept_from',
                  'scoreboard players set #rv_friend_valid rv.var 0',
                  f'$execute as {online("other")} if score @s rv.fr_to = #rv_friend_owner rv.var run function rimvisuals:friends/validate_sender',
                  f'execute unless score #rv_friend_valid rv.var matches 1 run return run {invalid}',
                  'scoreboard players set #rv_friend_pair_written rv.var 0',
                  f'function rimvisuals:friends/store_pair with storage {STORAGE} args',
                  'execute unless score #rv_friend_pair_written rv.var matches 1 run return 0',
                  'scoreboard players set @s rv.fr_from 0',
                  'execute if score @s rv.fr_to = #rv_friend_other rv.var run scoreboard players set @s rv.fr_to 0',
                  f'$execute as {online("other")} run function rimvisuals:friends/finish_sender',
                  '$' + feedback('Дружба подтверждена.', online('other')),
                  feedback('Дружба подтверждена. Список и действия · /trigger rv.friends set 3'))
    # A single edge is written after rechecking both capacities and both orientations.
    pack.function('friends/store_pair',
                  'execute if score #rv_friend_owner rv.var = #rv_friend_other rv.var run return 0',
                  *(f'$execute if data storage {pair_between(reverse)} run return run {feedback("Этот игрок уже в списке друзей.")}'
                    for reverse in (False, True)),
                  'function rimvisuals:friends/count_own',
                  f'execute if score #rv_friend_count rv.var matches {MAX_FRIENDS}.. run return run {feedback(f"Список друзей заполнен ({MAX_FRIENDS}).")}',
                  'function rimvisuals:friends/count_other',
                  f'execute if score #rv_friend_count rv.var matches {MAX_FRIENDS}.. run return run {feedback("У другого игрока заполнен список друзей.")}',
                  f'execute unless data storage {STORAGE} pairs run data modify storage {STORAGE} pairs set value []',
                  f'$execute store success score #rv_friend_pair_written rv.var run data modify storage {STORAGE} pairs append value {{a:$(owner),b:$(other)}}',
                  f'execute unless score #rv_friend_pair_written rv.var matches 1 run {feedback("Не удалось сохранить дружбу.")}')
    pack.function('friends/validate_sender',
                  'function rimvisuals:friends/read_leave',
                  'execute if score #rv_friend_seen_leave rv.var = #rv_friend_expected_leave rv.var run scoreboard players set #rv_friend_valid rv.var 1')
    pack.function('friends/finish_sender',
                  'scoreboard players set @s rv.fr_to 0',
                  'execute if score @s rv.fr_from = #rv_friend_owner rv.var run scoreboard players set @s rv.fr_from 0')
    pack.function('friends/clear_pending',
                  'scoreboard players set @s rv.fr_from 0',
                  'scoreboard players set @s rv.fr_to 0')


def build_management(pack):
    pack.function('friends/cancel',
                  'function rimvisuals:friends/clear_pending',
                  feedback('Ожидающие запросы отменены.'))

    pack.function('friends/manage',
                  'function rimvisuals:friends/load_own',
                  f'execute unless score #rv_friend_count rv.var matches 1.. run return run {feedback("В этом мире пока нет подтверждённых друзей.")}',
                  feedback('Друзья в этом мире. Откройте чат и выберите действие рядом с другом.'),
                  f'scoreboard players set #rv_friend_rows rv.var {MAX_FRIENDS}',
                  'function rimvisuals:friends/list_peers',
                  f'data remove storage {STORAGE} peers')
    pack.function('friends/list_peers',
                  f'execute unless data storage {STORAGE} peers[0] run return 0',
                  'execute unless score #rv_friend_rows rv.var matches 1.. run return 0',
                  f'execute store result score #rv_friend_other rv.var run data get storage {STORAGE} peers[0]',
                  f'execute if score #rv_friend_other rv.var matches 1.. unless score #rv_friend_other rv.var = @s rv.id run function rimvisuals:friends/list_pick',
                  f'data remove storage {STORAGE} peers[0]',
                  'scoreboard players remove #rv_friend_rows rv.var 1',
                  'function rimvisuals:friends/list_peers')
    pack.function('friends/list_pick',
                  f'execute store result storage {STORAGE} args.other int 1 run scoreboard players get #rv_friend_other rv.var',
                  f'function rimvisuals:friends/list_row with storage {STORAGE} args')
    remove = peer_link('Удалить друга', 'rv.friend_remove', 'red')
    ping = peer_link('Поделиться позицией', 'rv.friend_ping', 'green')
    online_row = [{'selector': online('other'), 'color': 'aqua'}, component(' #$(other) · '), ping, component(' · '), remove]
    offline_row = [component('Друг #$(other) · недоступен · '), remove]
    pack.function('friends/list_row',
                  f'$execute unless entity {online("other")} run return run tellraw @s {json_text(offline_row)}',
                  '$tellraw @s ' + json_text(online_row))

    invalid = feedback('Дружба с этим игроком больше не подтверждена.')
    for objective, action in PEER_ACTIONS:
        pack.function(f'friends/{action}_request',
                      f'scoreboard players operation #rv_friend_other rv.var = @s {objective}',
                      f'scoreboard players set @s {objective} 0',
                      'execute unless score #rv_friend_other rv.var matches 1.. run return 0',
                      'execute unless function rimvisuals:friends/prepare run return 0',
                      f'execute if score #rv_friend_other rv.var = @s rv.id run return run {invalid}',
                      f'execute store result storage {STORAGE} args.other int 1 run scoreboard players get #rv_friend_other rv.var',
                      f'function rimvisuals:friends/{action} with storage {STORAGE} args')
    must_be_friends = f'$execute unless data storage {pair_between()} unless data storage {pair_between(True)} run return run {invalid}'
    pack.function('friends/remove', must_be_friends,
                  *(f'$data remove storage {pair_between(reverse)}' for reverse in (False, True)),
                  feedback('Выбранная дружба завершена для обоих игроков.'))
    pack.function('friends/ping', must_be_friends,
                  f'function rimvisuals:friends/ping_online with storage {STORAGE} args')
    pack.function('friends/ping_online',
                  f'$execute unless entity {online("other")} run return run {feedback("Друг сейчас недоступен.")}',
                  f'data remove storage {STORAGE} args.dimension',
                  f'data modify storage {STORAGE} args.dimension set from entity @s Dimension',
                  f'execute unless data storage {STORAGE} args.dimension run return run {feedback("Не удалось определить измерение.")}',
                  *(f'execute store result score #rv_friend_{axis} rv.var run data get entity @s Pos[{index}]'
                    for index, axis in enumerate('xyz')),
                  f'function rimvisuals:friends/ping_show with storage {STORAGE} args',
                  *(f'scoreboard players reset #rv_friend_{axis} rv.var' for axis in 'xyz'),
                  f'data remove storage {STORAGE} args.dimension',
                  feedback('Позиция показана только вашему другу.'))
    coords = [component('XYZ ', 'aqua')]
    for index, axis in enumerate('xyz'):
        if index:
            coords.append(component(' / '))
        coords.append({'score': {'name': f'#rv_friend_{axis}', 'objective': 'rv.var'}})
    coords.append(component(' · $(dimension)'))
    source = [component('Позиция · ', 'aqua'), {'selector': online('owner')}]
    pack.function('friends/ping_show',
                  f'$title {online("other")} subtitle {json_text(coords)}',
                  f'$title {online("other")} title {json_text(source)}')


def peer_link(label, objective, color):
    return {**component(f'[{label}]', color),
            'click_event': {'action': 'run_command', 'command': f'/trigger {objective} set $(other)'}}
