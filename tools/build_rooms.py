#!/usr/bin/env python3
"""Generates the Hollowrest graveyard for the Architect mod.

Everything under Architect/Scenes and Architect/workshop.json is output of this
script, so change the layout here and run `python3 tools/build_rooms.py`.

No game art is stored in this repository. Scenery entries only name an object in
the player's own copy of Silksong, which Architect loads when the game starts.

Units are Silksong tiles. A room starts as solid rock and is carved out with
rectangles (x0, y0, x1, y1). Tile (x, y) covers x..x+1 and y..y+1.
"""
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "Architect"

# name: (scene, object path) of scenery in the player's own game files
SCENERY = {
    "floor": ("Bone_19", "Bone_floor_02 (12)"),
    "rubble": ("Bone_02", "Bone_rubble_short (6)"),
    "heap": ("Bone_East_18c", "bone_deep_0147_u (39)"),
    "edge": ("Bone_09", "bone_deep_0140_p"),
    "roof": ("Bone_East_05", "bone_deep_0147_u (74)"),
    "back": ("Bone_10", "bone_deep_0206_o (21)"),
    "back_dim": ("Bone_06", "bone_deep_0206_o (3)"),
    "hang": ("Bone_02", "bone_deep_0142_o (6)"),
    "grave_grey": ("Bonegrave", "grave_marker_break_grey (1)"),
    "grave_gold": ("Bonegrave", "grave_marker_break_gold (1)"),
    "grave_front": ("Bone_09", "grave_marker_break_front"),
    "bush": ("Bonegrave", "bone_bush_FG_01 (7)"),
    "plaque": ("Mosstown_02", "lore_tablet/moss_bone_plaque/Inert Sign"),
    "inspect": ("Bone_18", "Inspect Region"),
    "fog": ("Bone_09", "temp fog (2)"),
    "tomb_arch": ("Bonegrave", "crypt_set__0010_1_arch_tall"),
    "tomb_outer": ("Bonegrave", "mausoleum_outer_0001_1"),
    "tomb_skull": ("Bonegrave", "mausoleum_wanderer_crypt_0000_1"),
    "tomb_door": ("Bonegrave", "crypt_door"),
    "tomb_top": ("Bonegrave", "crypt_set__0010_1_arch_tall (4)"),
    "tomb_left": ("Bonegrave", "crypt_set__0010_1_arch_tall (1)"),
    "tomb_right": ("Bonegrave", "crypt_set__0010_1_arch_tall (3)"),
    "tomb_side": ("Bonegrave", "crypt_set__0024_1 (3)"),
}
# Where the mausoleum pieces sit, measured from the middle of its doorstep.
TOMB = {
    "tomb_arch": (0.5, 4.2, 1.47), "tomb_outer": (0.1, 8.4, 0.98), "tomb_skull": (0, 7.8, 0.39),
    "tomb_door": (0.1, 2.7, 3.14), "tomb_top": (0, 9.8, 5.71), "tomb_left": (-4.2, 8.5, 3.16),
    "tomb_right": (4.3, 8.5, 3.14), "tomb_side": (5.2, 4.7, 3.29),
}
# Height of the middle of each grave marker above the ground it stands in.
GRAVE_HEIGHT = {"grave_grey": 1.95, "grave_gold": 1.65, "grave_front": 1.75}

PLATFORM, PLATFORM_TOP = "marrow_plat_02", 0.81


class Room:
    def __init__(self, name, width=0, height=0, carve=(), fill=()):
        self.name, self.width, self.height = name, width, height
        self.placements, self.toggles, self.spawns = [], [], []
        self.platforms, self.gates = [], {}
        self.rng = random.Random(name)
        self.open = {(x, y) for r in carve for x in range(r[0], r[2]) for y in range(r[1], r[3])}
        self.open -= {(x, y) for r in fill for x in range(r[0], r[2]) for y in range(r[1], r[3])}
        if carve:
            self.toggles = [(x, y) for x in range(width) for y in range(height) if (x, y) not in self.open]

    def add(self, kind, x, y, z=0.0, pid=None, rot=0.0, scale=1.0, flip=False, **config):
        pid = pid or f"{self.name.lower()}_{len(self.placements):03}"
        self.placements.append({
            "placement": {"id": kind, "pid": pid, "pos": {"x": round(x, 2), "y": round(y, 2), "z": round(z, 2)},
                          "flipped": flip, "locked": False, "rotation": round(rot, 1), "scale": round(scale, 2),
                          "layer": 0},
            "events": [], "listeners": [], "config": {k: str(v) for k, v in config.items()},
        })

    def prop(self, name, x, y, z=0.0, **kw):
        self.add(f"custom_hr_{name}", x, y, z, **kw)

    def platform(self, x, top):
        self.platforms.append((x, top))
        self.add(PLATFORM, x, top - PLATFORM_TOP)

    def gate(self, side, target_room, target_gate, x, floor, height=5, name=None, width=1.05):
        """Hornet leaves by touching a left or right gate, and by pressing up at a door."""
        name = name or f"{side}1_hollowrest"
        self.gates[name] = (target_room, target_gate, x, floor)
        self.add("transition_gate", x, floor + height / 2, pid=f"{self.name.lower()}_{name}",
                 trans_type={"door": 0, "left": 1, "right": 2}[side], trans_id=name, trans_other_id=target_gate,
                 trans_other_scene=target_room, trans_collide=int(side == "door"),
                 object_scale=json.dumps({"x": round(width / 3, 2), "y": round(height / 3, 2)}))

    def undead(self, number, kind, x, floor, hp, risen_hp, beads=4):
        """One bug and the hidden copy that gets up after it falls."""
        self.spawns.append((x, floor))
        self.add(kind, x, floor + 1.6, 0.004, pid=f"hr_undead_{number:02}", enemy_hp=hp, enemy_stay_dead=1,
                 small_money=beads)
        self.add(kind, x, floor + 1.6, 0.004, pid=f"hr_risen_{number:02}", enemy_hp=risen_hp, enemy_stay_dead=0,
                 small_money=0, shell_shard=0, start_active=False)

    def inspect(self, pid, x, floor):
        """A spot where Hornet can read something. Hollowrest/BurialQuest.cs says what."""
        self.spawns.append((x, floor))
        self.prop("inspect", x, floor + 2.35, 0.01, pid=pid)

    def token(self, number, x, floor):
        self.spawns.append((x, floor))
        self.add("item_pickup", x, floor + 0.9, -0.05, pid=f"hr_token_{number}", item_id="hr_burial_token", item_stay=2)

    def grave(self, name, x, floor, **kw):
        self.prop(name, x, floor + GRAVE_HEIGHT[name] * kw.get("scale", 1), 0.3, **kw)

    def skulls(self, *points):
        for x, floor in points:
            big = self.rng.random() < 0.3
            self.add("bone_goomba_skull_large" if big else "bone_goomba_skull", x, floor + (1.1 if big else 0.7), 0.15,
                     flip=self.rng.random() < 0.5)

    def graves(self, start, end, floor):
        """A crowded, uneven row of markers."""
        x = start
        while x <= end:
            self.grave(self.rng.choice(list(GRAVE_HEIGHT)), x, floor - self.rng.uniform(0, 0.5),
                       rot=self.rng.uniform(-9, 9), flip=self.rng.random() < 0.5, scale=self.rng.uniform(0.85, 1.1))
            x += self.rng.uniform(1.1, 2.6)

    def tomb(self, x, floor):
        for name, (dx, dy, z) in TOMB.items():
            self.prop(name, x + dx, floor + dy, z)

    # ---- scenery that follows the shape of the rock ----
    def runs(self, dx, dy):
        """Straight stretches of open tiles that touch rock in direction (dx, dy)."""
        inside = lambda x, y: 0 <= x < self.width and 0 <= y < self.height
        cells = {(x, y) for x, y in self.open if inside(x + dx, y + dy) and (x + dx, y + dy) not in self.open}
        step = (1, 0) if dy else (0, 1)
        for x, y in sorted(cells):
            if (x - step[0], y - step[1]) in cells:
                continue
            n = 1
            while (x + step[0] * n, y + step[1] * n) in cells:
                n += 1
            yield x, y, n

    def spread(self, length, piece, spacing):
        """Middles of pieces that cover a stretch without poking out of its ends."""
        if length <= piece:
            return [length / 2]
        count = max(2, round((length - piece) / spacing) + 1)
        return [piece / 2 + i * (length - piece) / (count - 1) for i in range(count)]

    def rim(self, x, y, dx, dy, length):
        """Knobbly bone along the rock's edge. The game draws rock as plain black squares, so this has
        to cover the whole edge or a straight black line shows."""
        r = self.rng
        turn = {(0, -1): 0, (0, 1): 180, (-1, 0): -90, (1, 0): 90}[dx, dy]
        scale = min(1.0, max(0.7, length / 4))
        for at in self.spread(length + 0.5, 4 * scale, 2.9 * scale):
            at -= 0.25
            sink = 0.03 + r.random() * 0.05
            if dy:
                px, py = x + at, (y - sink if dy < 0 else y + 1 + sink)
            else:
                px, py = (x - sink if dx < 0 else x + 1 + sink), y + at
            self.prop("heap", px, py, -0.15 - r.random() * 0.1, rot=turn, scale=scale, flip=r.random() < 0.5)

    def dress(self):
        r = self.rng
        for x, y, n in self.runs(0, -1):
            self.rim(x, y, 0, -1, n)
            fit = min(1.0, n / 5.4)
            # In front of the rim and high enough to hide its dark underside.
            for at in self.spread(n, 5.4 * fit, 3.6):
                self.prop("floor", x + at, y - 0.45 * fit, -0.3 - r.random() * 0.1, scale=fit, flip=r.random() < 0.5)
        for x, y, n in self.runs(0, 1):
            self.rim(x, y, 0, 1, n)
            fit = min(1.0, n / 6.5)
            for at in self.spread(n, 6.5 * fit, 4.8):
                name, lift = r.choice([("edge", 0.8), ("roof", 0.95)])
                self.prop(name, x + at, y + 1 + lift * fit, -0.3 - r.random() * 0.2, scale=fit, flip=r.random() < 0.5)
        for dx, turn in ((-1, 90), (1, -90)):
            for x, y, n in self.runs(dx, 0):
                self.rim(x, y, dx, 0, n)
                fit = min(1.0, n / 6.5)
                face = x if dx < 0 else x + 1
                if n > 3:
                    for at in self.spread(n, 6.5 * fit, 4.8):
                        self.prop("edge", face + dx * 0.85 * fit, y + at, -0.3 - r.random() * 0.2, rot=turn, scale=fit,
                                  flip=r.random() < 0.5)

    def backdrop(self, bones, fogs, hanging=()):
        r = self.rng
        for x, y in bones:
            near = r.random() < 0.35
            self.prop("back" if near else "back_dim", x, y, 5 + r.random() * 2 if near else 9 + r.random() * 5,
                      rot=r.uniform(-25, 25), scale=r.uniform(1.1, 1.6), flip=r.random() < 0.5)
        for x, y, scale in fogs:
            self.prop("fog", x, y, 7.5, scale=scale)
        for x, y in hanging:
            self.prop("hang", x, y, 3 + r.random() * 3, flip=r.random() < 0.5)

    def bushes(self, *points):
        for x, floor in points:
            self.prop("bush", x, floor - 1.6, -5, flip=self.rng.random() < 0.5)

    def save(self):
        write(OUT / "Scenes" / f"{self.name}.architect.json", {
            "placements": self.placements, "tilemap": [{"Item1": x, "Item2": y} for x, y in self.toggles],
            "script": []})


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, separators=(",", ":")).replace('{"placement":', '\n{"placement":') + "\n")


def bone_bottom():
    """Opens a gap in the rock on the ledge above Bone Bottom's right-hand exit."""
    room = Room("Bonetown")
    room.toggles = [(x, y) for x in range(311, 315) for y in range(16, 21)]
    room.add("breakable_wall_2", 312.0, 18.85, pid="hr_entrance_wall", breakable_stay=2, breakable_hits=4)
    # Fills the gap from just behind the wall's face (310.65) to the edge of the room (315), so Hornet
    # leaves as soon as she steps through. Hollowrest/Entrance.cs keeps her clear of it on the way back.
    room.gate("right", "Hollowrest_01", "left1_hollowrest", 312.98, 16, name="right_hollowrest", width=4.05)
    # Bones around the passage. The wall's own scenery hides them until it breaks.
    for x in (312.9, 314.6):
        room.prop("heap", x, 21.05, -0.15, rot=180)
        room.prop("heap", x, 16.2, -0.15)
        room.prop("floor", x, 15.6, -0.2)
    return room


def descent():
    room = Room("Hollowrest_01", 70, 34, carve=[
        (0, 20, 14, 25), (10, 17, 22, 26), (18, 14, 28, 27), (24, 11, 34, 27), (30, 8, 62, 26), (62, 8, 70, 13)],
        fill=[(0, 0, 14, 20), (0, 0, 20, 17), (0, 0, 26, 14), (0, 0, 32, 11)])
    room.gate("left", "Bonetown", "right_hollowrest", 0.5, 20)
    room.gate("right", "Hollowrest_02", "left1_hollowrest", 69.5, 8)
    room.prop("plaque", 7.5, 21.4, 0.25, pid="hr_tablet_sign", rot=8)
    room.inspect("hr_tablet", 7.5, 20)
    room.prop("rubble", 6.2, 20.3, 0.1)
    room.prop("rubble", 8.9, 20.25, 0.1, flip=True)
    room.undead(1, "pilgrim_01", 47, 8, 15, 9)
    room.undead(2, "pilgrim_03", 56, 8, 18, 10)
    for name, x, floor in (("grave_grey", 4.6, 20), ("grave_gold", 10.6, 20), ("grave_front", 16.5, 17), ("grave_grey", 37, 8), ("grave_gold", 34, 8),
                           ("grave_grey", 42, 8), ("grave_front", 44, 8), ("grave_grey", 51, 8), ("grave_gold", 60, 8)):
        room.grave(name, x, floor)
    room.graves(53, 58, 8)
    room.skulls((12.6, 20), (25, 14), (40.5, 8), (52, 8), (61, 8))
    room.prop("rubble", 49, 8.35, 0.4)
    room.prop("rubble", 39.6, 8.35, 0.4)
    room.dress()
    room.backdrop([(20, 23), (29, 21), (37, 19), (45, 14), (52, 20), (59, 13), (41, 24)],
                  [(46, 12, 1.9), (24, 20, 1.3)], [(38, 23), (47, 23.5), (57, 23)])
    room.bushes((41, 8), (54, 8))
    return room


def field():
    room = Room("Hollowrest_02", 110, 36, carve=[(0, 8, 12, 13), (10, 8, 98, 28), (98, 8, 110, 13), (98, 19, 106, 25)],
                fill=[(28, 8, 48, 10), (33, 10, 43, 12), (64, 8, 78, 10)])
    room.gate("left", "Hollowrest_01", "right1_hollowrest", 0.5, 8)
    room.gate("right", "Hollowrest_03", "left1_hollowrest", 109.5, 8)
    room.undead(3, "pilgrim_01", 20, 8, 15, 9)
    room.undead(4, "pilgrim_03", 38, 12, 18, 10)
    room.undead(5, "pilgrim_01", 56, 8, 15, 9)
    room.undead(6, "pilgrim_fly", 71, 14, 12, 7)
    room.undead(7, "pilgrim_03", 83, 8, 18, 10)
    room.platform(82, 11.7)
    room.platform(89, 15.4)
    room.platform(94.6, 19)
    room.token(1, 103, 19)
    room.grave("grave_gold", 104.8, 19)
    for name, x, floor in (("grave_grey", 15, 8), ("grave_front", 17.5, 8), ("grave_grey", 24, 8), ("grave_gold", 30.5, 10),
                           ("grave_front", 35, 12), ("grave_grey", 37, 12), ("grave_grey", 41, 12), ("grave_gold", 46, 10),
                           ("grave_grey", 52, 8), ("grave_front", 54, 8), ("grave_grey", 60, 8), ("grave_gold", 67, 10),
                           ("grave_grey", 74, 10), ("grave_front", 81, 8), ("grave_grey", 93, 8)):
        room.grave(name, x, floor)
    for start, end, floor in ((18.5, 23, 8), (34, 42, 12), (55, 62, 8), (68, 76.5, 10), (84, 91, 8)):
        room.graves(start, end, floor)
    room.skulls((13, 8), (26, 8), (31.5, 10), (44.5, 10), (50.5, 8), (58, 8), (65.5, 10), (79.5, 8), (95, 8), (101, 19))
    for x, floor in ((22, 8), (32, 10), (50, 8), (62, 8), (70, 10), (87, 8)):
        room.prop("rubble", x, floor + 0.35, 0.4)
    room.dress()
    room.backdrop([(14, 15), (22, 22), (30, 17), (39, 22), (47, 16), (55, 23), (62, 15), (70, 21), (79, 16), (86, 23), (94, 14)],
                  [(22, 11, 1.8), (52, 11, 2.0), (82, 11, 1.8)], [(18, 25), (34, 25.5), (51, 25), (66, 25), (88, 25.5)])
    room.bushes((26, 8), (57, 8), (79, 8))
    return room


def shaft():
    room = Room("Hollowrest_03", 50, 70, carve=[(0, 40, 14, 45), (10, 8, 40, 62), (4, 8, 10, 13), (38, 54, 46, 60), (40, 8, 50, 13)],
                fill=[(0, 14, 14, 40)])
    room.gate("left", "Hollowrest_02", "right1_hollowrest", 0.5, 40)
    room.gate("right", "Hollowrest_04", "left1_hollowrest", 49.5, 8)
    for i in range(8):  # way back up from the bottom
        room.platform(18.5 if i % 2 else 26, 11.7 + 3.7 * i)
    for x, top in ((19, 43.5), (26, 47), (33, 50.5)):
        room.platform(x, top)
    room.token(2, 6, 8)
    room.token(3, 43, 54)
    room.undead(8, "pilgrim_01", 32, 8, 15, 9)
    room.undead(9, "pilgrim_fly", 32, 30, 12, 7)
    for name, x, floor in (("grave_grey", 7.5, 40), ("grave_gold", 8, 8), ("grave_front", 29, 8), ("grave_grey", 36, 8), ("grave_gold", 44.6, 54)):
        room.grave(name, x, floor)
    room.graves(27.5, 37, 8)
    room.skulls((4.8, 8), (9.3, 8), (11, 8), (14, 8), (24, 8), (38.5, 8), (11.5, 40), (40.5, 54))
    for x in (12, 23, 37):
        room.prop("rubble", x, 8.35, 0.4)
    room.dress()
    room.backdrop([(18, 14), (30, 16), (22, 25), (34, 28), (18, 34), (30, 39), (20, 48), (33, 47), (24, 57), (36, 36)],
                  [(25, 11, 1.8), (25, 34, 1.6), (25, 52, 1.6)], [(18, 59), (31, 59)])
    room.bushes((21, 8), (34, 8))
    return room


def tomb():
    room = Room("Hollowrest_04", 64, 34, carve=[(0, 8, 10, 13), (8, 8, 60, 26)])
    room.gate("left", "Hollowrest_03", "right1_hollowrest", 0.5, 8)
    room.undead(10, "pilgrim_hulk", 26, 8, 45, 24, 10)
    room.undead(11, "pilgrim_03", 34, 8, 22, 12, 6)
    room.tomb(48, 8)
    room.gate("door", "Hollowrest_05", "left1_hollowrest", 48, 8, height=3, width=2.2)
    room.graves(12, 23, 8)
    room.skulls((11, 8), (24.5, 8), (37, 8), (41.2, 8), (42.6, 8), (54.5, 8))
    for name, x in (("grave_grey", 13), ("grave_front", 15.5), ("grave_gold", 18), ("grave_grey", 22),
                    ("grave_gold", 38.5), ("grave_front", 57)):
        room.grave(name, x, 8)
    for x in (20, 30, 36):
        room.prop("rubble", x, 8.35, 0.4)
    room.dress()
    room.backdrop([(13, 16), (20, 21), (28, 15), (35, 22), (56, 21), (42, 22)], [(24, 11, 1.8), (48, 11, 1.8)],
                  [(16, 23), (27, 23.5), (37, 23)])
    room.bushes((19, 8), (32, 8), (56, 8))
    return room


def crypt():
    """Inside the mausoleum: a skull altar that takes the burial tokens."""
    room = Room("Hollowrest_05", 46, 28, carve=[(0, 8, 10, 13), (8, 8, 38, 20)])
    room.gate("left", "Hollowrest_04", "door1_hollowrest", 0.5, 8)
    room.prop("tomb_arch", 27, 12.2, 1.6)
    room.prop("tomb_door", 27, 10.7, 3.1)
    room.prop("tomb_skull", 27, 9.05, 0.3, pid="hr_altar_skull")
    room.inspect("hr_altar", 27, 8)
    room.prop("tomb_side", 14, 11.4, 3.2)
    room.prop("tomb_side", 20, 11.4, 3.4, flip=True)
    room.prop("tomb_side", 34, 11.4, 3.2)
    for name, x in (("grave_gold", 11.5), ("grave_grey", 17), ("grave_gold", 22.4), ("grave_gold", 31.6), ("grave_grey", 35.5)):
        room.grave(name, x, 8)
    room.skulls((13.5, 8), (19, 8), (33.4, 8), (36.6, 8))
    room.dress()
    room.backdrop([(13, 15), (21, 17), (34, 16)], [(18, 11, 1.6), (30, 11, 1.4)], [(16, 17.5), (32, 17.5)])
    return room


def workshop(rooms):
    items = [{"type": "Scene Group", "name": "Hollowrest", "config": {"scene_group_name": "Hollowrest", "scene_group_map": "False"}}]
    for room in rooms:
        if room.width:
            items.append({"type": "Scene", "name": room.name, "config": {
                "scene_group": "Hollowrest", "scene_tilemap_width": str(room.width),
                "scene_tilemap_height": str(room.height), "scene_enviro_type": "2", "grade_marker_base": "PATH_OF_BONE",
                "grade_marker_hero_override": "False", "grade_marker_ambient_override": "False",
                "grade_marker_ambient_intensity_override": "False", "grade_marker_saturation_override": "False"}})
    for name, (scene, path) in SCENERY.items():
        items.append({"type": "Preload", "name": f"hr_{name}", "config": {
            "preload_name": f"Hollowrest {name.replace('_', ' ')}", "preload_scene_id": scene, "preload_path": path}})
    items.append({"type": "Item", "name": "hr_burial_token", "config": {
        "item_display_name": "Burial Token", "item_max": "3", "png_url": "hr_token", "png_ppu": "100",
        "item_desc": "A bone token strung on grave-thread. It should have been buried with its owner."}})
    items.append({"type": "Tool", "name": "hr_mourners_knot", "config": {
        "tool_name": "Mourner's Knot", "tool_type": "2", "png_url": "hr_knot", "png_ppu": "100",
        "tool_desc": "Grave-thread tied in an old pilgrims' knot.<br><br>"
                     "The restless dead of Hollowrest stay down when they fall."}})
    items.append({"type": "Quest", "name": "hr_unburied", "config": {
        "quest_display_name": "Rest for the Unburied", "quest_type": "0", "quest_display_type": "Rite",
        "quest_desc": "Find three burial tokens in Hollowrest and lay them in the mausoleum at its end.",
        "quest_item_desc_done": "All three tokens are found. Lay them on the altar inside the mausoleum.",
        "quest_req_items": "True", "quest_item_id": "hr_burial_token", "quest_item_num": "3",
        "quest_r": "0.8", "quest_g": "0.78", "quest_b": "0.7",
        "png_quest_url": "hr_rite", "png_lquest_url": "hr_rite_large", "png_gquest_url": "hr_rite_glow"}})
    return {"items": items}


def build():
    return [bone_bottom(), descent(), field(), shaft(), tomb(), crypt()]


if __name__ == "__main__":
    rooms = build()
    for built in rooms:
        built.save()
        print(f"{built.name}: {len(built.placements)} objects, {len(built.toggles)} tiles")
    write(OUT / "workshop.json", workshop(rooms))
