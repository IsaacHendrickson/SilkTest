#!/usr/bin/env python3
"""Checks the generated graveyard: python3 tools/check_rooms.py

Covers what can be known without the game: doors lead somewhere and back, nothing
is buried in rock, every token and exit can be reached by jumping, and the files in
Architect/ match the generator.
"""
import json
import re
import sys
import tempfile
from pathlib import Path

import build_rooms as b

JUMP_UP, JUMP_ACROSS = 4, 7  # cautious: no double jump, clawline or wall cling
problems = []


def expect(ok, message):
    if not ok:
        problems.append(message)


def footing(room):
    """Tiles Hornet can stand in: open, with rock or a platform right below."""
    stand = {(x, y) for x, y in room.open if (x, y - 1) not in room.open and (x, y + 1) in room.open}
    for x, top in room.platforms:
        stand |= {(tx, round(top)) for tx in range(int(x - 2.5), int(x + 2.6)) if (tx, round(top)) in room.open}
    return stand


def reachable(room, start):
    stand = footing(room)
    todo, seen = [start], {start}
    while todo:
        x, y = todo.pop()
        for spot in stand - seen:
            rise = spot[1] - y
            if abs(spot[0] - x) <= JUMP_ACROSS and rise <= JUMP_UP and clear(room, (x, y), spot):
                seen.add(spot)
                todo.append(spot)
    return seen


def clear(room, a, c):
    """Jump up, move across, then drop, all through open tiles."""
    peak = max(a[1], c[1]) + 1
    step = 1 if c[0] >= a[0] else -1
    path = [(a[0], y) for y in range(a[1], peak + 1)] + [(x, peak) for x in range(a[0], c[0] + step, step)]
    path += [(c[0], y) for y in range(c[1], peak + 1)]
    return all(p in room.open for p in path)


rooms = {r.name: r for r in b.build()}
ids = [p["placement"]["pid"] for r in rooms.values() for p in r.placements]
expect(len(ids) == len(set(ids)), "two objects share an id")

for room in rooms.values():
    for name, (target, target_gate, x, floor) in room.gates.items():
        back = rooms[target].gates.get(target_gate)
        expect(back and back[:2] == (room.name, name), f"{room.name}/{name} has no matching door")
    if not room.width:
        continue
    for x, floor in room.spawns:
        expect((int(x), int(floor)) in room.open, f"{room.name}: spawn at {x},{floor} is inside rock")
    for start in [(int(x), f) for _, _, x, f in room.gates.values()]:
        seen = reachable(room, start)
        for x, floor in room.spawns + [(x, f) for _, _, x, f in room.gates.values()]:
            if (int(x), int(floor) - 1) in room.open:
                continue  # flies
            expect((int(x), int(floor)) in seen, f"{room.name}: can't get from {start} to {x},{floor}")

undead = {i[-2:] for i in ids if i.startswith("hr_undead_")}
expect(undead == {i[-2:] for i in ids if i.startswith("hr_risen_")}, "an undead bug has no risen copy")

items = b.workshop(rooms.values())["items"]
defined = {i["name"] for i in items}
for room in rooms.values():
    for p in room.placements:
        kind = p["placement"]["id"]
        expect(not kind.startswith("custom_") or kind[7:] in defined, f"{kind} isn't defined")
        expect(p["config"].get("item_id", "hr_burial_token") in defined, f"{p['config']} gives an unknown item")
tokens = sum("item_id" in p["config"] for r in rooms.values() for p in r.placements)
quest = next(i for i in items if i["type"] == "Quest")["config"]
expect(str(tokens) == quest["quest_item_num"], "the quest asks for a different number of tokens than exist")
for item in items:
    for key, value in item["config"].items():
        if key.startswith("png_") and key.endswith("url"):
            expect((b.OUT / "Assets" / f"{value}.png").exists(), f"{value}.png is missing")

code = (b.OUT.parent / "Hollowrest" / "Graveyard.cs").read_text()
for name in re.findall(r'"((?:hr|bonetown)_\w+)"', code):
    known = name in defined or any(i.startswith(name) for i in ids)
    expect(known or name.startswith("hr_wisp"), f"Graveyard.cs mentions {name}, which doesn't exist")

# The doorway behind the breakable wall must start behind its face and reach past solid rock.
doorway = next(p for p in rooms["Bonetown"].placements if p["placement"]["id"] == "transition_gate")
half = 1.5 * json.loads(doorway["config"]["object_scale"])["x"]
left = doorway["placement"]["pos"]["x"] - half
expect(310.75 < left < 311, f"the entrance doorway starts at {left:.2f}, not between the wall's face and the rock")

committed = b.OUT
with tempfile.TemporaryDirectory() as tmp:
    b.OUT = Path(tmp)
    for room in rooms.values():
        room.save()
    b.write(b.OUT / "workshop.json", b.workshop(rooms.values()))
    for fresh in b.OUT.rglob("*.json"):
        name = fresh.relative_to(tmp)
        same = (committed / name).exists() and (committed / name).read_text() == fresh.read_text()
        expect(same, f"{name} is out of date, run tools/build_rooms.py")
        json.loads(fresh.read_text())

print("\n".join(problems) or f"OK: {len(rooms)} rooms, {len(ids)} objects, {tokens} tokens")
sys.exit(bool(problems))
