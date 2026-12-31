using System;
using System.Collections.Generic;
using BepInEx.Bootstrap;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>
/// Adds behaviour to the Hollowrest rooms. The rooms themselves are data that the Architect mod loads
/// from the Architect folder next to this plugin; tools/build_rooms.py generates them.
/// </summary>
internal static class Graveyard
{
    internal const string ArchitectId = "com.cometcake575.architect";
    internal const string KnotTool = "hr_mourners_knot";
    internal const string BurialQuest = "hr_unburied";

    // Placement ids shared with tools/build_rooms.py
    private const string UndeadPrefix = "hr_undead_";
    private const string RisenPrefix = "hr_risen_";
    private const string TabletSpot = "hr_tablet";
    private const string TabletSign = "hr_tablet_sign";
    private const string AltarSpot = "hr_altar";
    private const string EntranceWall = "hr_entrance_wall";
    private const string EntranceGate = "bonetown_right_hollowrest";

    private static readonly Dictionary<string, GameObject> Risen = [];

    internal static ManualLogSource Log { get; private set; } = null!;

    /// <summary>The plugin's own folder, which also holds the Architect folder.</summary>
    internal static string Folder { get; private set; } = "";

    internal static void Init(ManualLogSource log, string folder)
    {
        Log = log;
        Folder = folder;

        // Architect isn't published as a package to compile against, so its hook is found by name.
        var architect = Chainloader.PluginInfos[ArchitectId].Instance.GetType().Assembly;
        var onPlace = AccessTools.Field(architect.GetType("Architect.Placements.PlacementManager"), "OnPlace");
        if (onPlace?.FieldType != typeof(Action<string, string, GameObject>))
        {
            Log.LogError("This version of Architect isn't supported: the dead won't rise and the quest won't start.");
            return;
        }

        onPlace.SetValue(null, Delegate.Combine((Delegate?)onPlace.GetValue(null), OnPlace));
    }

    /// <summary>Runs each time Architect puts an object into a room.</summary>
    private static readonly Action<string, string, GameObject> OnPlace = (_, id, obj) =>
    {
        if (!obj) return;

        if (id.StartsWith(UndeadPrefix, StringComparison.Ordinal))
        {
            Undead.Pale(obj);
            Undead.Watch(obj, id[UndeadPrefix.Length..]);
        }
        else if (id.StartsWith(RisenPrefix, StringComparison.Ordinal))
        {
            Undead.Pale(obj);
            Risen[id[RisenPrefix.Length..]] = obj;
        }
        else if (id == TabletSpot) ReadingSpot.Attach<Tablet>(obj);
        else if (id == TabletSign) Tablet.Dress(obj);
        else if (id == AltarSpot) ReadingSpot.Attach<Altar>(obj);
        else if (id == EntranceWall) Entrance.Open(obj);
        else if (id == EntranceGate) Entrance.MoveArrival(obj);
    };

    internal static bool TryGetQuest(out FullQuestBase quest)
    {
        if (QuestManager.TryGetFullQuestBase(BurialQuest, out quest)) return true;
        Log.LogError("The burial quest is missing. Is the Architect folder installed next to the mod?");
        return false;
    }

    internal static GameObject? TakeRisen(string number)
    {
        Risen.Remove(number, out var risen);
        return risen ? risen : null;
    }
}
