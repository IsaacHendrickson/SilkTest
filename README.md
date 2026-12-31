# MyFirstMod

A Hollow Knight: Silksong mod that adds **Hollowrest**, a graveyard of bones and restless pilgrims hidden behind a breakable wall near Bone Bottom.

- Four connected rooms and the inside of a mausoleum
- Undead pilgrims that get back up once after you kill them, with a pale glow and a shake as a warning
- A short quest offered at the glowing tablet near the entrance, *Rest for the Unburied*: find three burial tokens and lay them on the altar in the mausoleum
- A yellow tool, the *Mourner's Knot*, that keeps the dead down

Hollowrest has no bench and no map yet. Rest at Bone Bottom, so that your save never depends on a room this mod adds.

## Installing

You need BepInEx and [Architect](https://thunderstore.io/c/hollow-knight-silksong/p/cometcake575/Architect/) 3.52.14 or newer, with everything Architect depends on. The easiest way is to install Architect with a mod manager, then import this mod's zip from `thunderstore/dist` as a local mod.

If you copy files by hand, keep `MyFirstMod.dll` and the `Architect` folder together in the same folder inside `BepInEx/plugins`.

Back up your save before testing.

## Finding it

Go to the far right of Bone Bottom. On the ledge above the exit, hit the wall on the right.

## Changing it

The rooms, items and text come from `tools/build_rooms.py`. Edit it, then run:

```
python3 tools/build_rooms.py
python3 tools/check_rooms.py
dotnet build -c Release
```

The behaviour of the undead, quest and tool is in `Hollowrest/`. The icons are drawn in `tools/icons` and exported to `Architect/Assets`.

This repository contains no Silksong art. The rooms name scenery and enemies that Architect loads from the player's own copy of the game.
