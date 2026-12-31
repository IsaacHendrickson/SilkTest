using System;
using System.Collections;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>
/// Makes sure the passage behind Bone Bottom's breakable wall is open. Architect's map data flips tiles
/// between rock and air, so if the game's own rock differs from what we expect, it can fill the passage in.
/// </summary>
internal sealed class Entrance : MonoBehaviour
{
    // The same tiles as bone_bottom() in tools/build_rooms.py
    private const int Left = 311, Right = 314, Bottom = 16, Top = 20;

    /// <summary>Hornet arrives in front of the wall, clear of the doorway that would send her back.</summary>
    internal static void MoveArrival(GameObject gate) =>
        gate.GetComponent<TransitionPoint>().entryOffset = new Vector2(-2.2f, 0f);

    private Transform? _wall;

    /// <summary>Lives on its own object, because a wall that is already broken switches itself off.</summary>
    internal static void Open(GameObject wall) =>
        new GameObject("Hollowrest entrance").AddComponent<Entrance>()._wall = wall.transform;

    private IEnumerator Start()
    {
        // Architect flips the tiles right after it places this wall.
        yield return null;
        yield return null;

        foreach (var map in FindObjectsByType<tk2dTileMap>(FindObjectsSortMode.None))
        {
            if (!map.gameObject.scene.name.Equals("Bonetown", StringComparison.OrdinalIgnoreCase)) continue;

            var filled = 0;
            for (var x = Left; x <= Right; x++)
            for (var y = Bottom; y <= Top; y++)
            {
                if (map.GetTile(x, y, 0) == -1) continue;
                map.ClearTile(x, y, 0);
                filled++;
            }

            if (filled > 0) map.Build();
            Graveyard.Log.LogInfo($"Entrance: cleared {filled} leftover rock tiles.");
        }

        yield return new WaitForFixedUpdate();

        // For bug reports: anything solid still in the way, apart from the wall itself.
        var solid = Physics2D.OverlapAreaAll(new Vector2(Left + 0.1f, Bottom + 0.5f), new Vector2(Right + 0.9f, Top + 0.5f),
            LayerMask.GetMask("Terrain"));
        foreach (var hit in solid)
        {
            if (hit.isTrigger || (_wall && hit.transform.IsChildOf(_wall))) continue;
            Graveyard.Log.LogWarning($"Entrance: blocked by {hit.name} ({hit.GetType().Name}) at {hit.bounds}.");
        }
    }
}
