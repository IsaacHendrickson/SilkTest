using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>Does something once when Hornet stands next to this object and is free to act.</summary>
internal abstract class NearHornet : MonoBehaviour
{
    private const float ReachX = 2.5f;
    private const float ReachY = 4f;

    private void Update()
    {
        var hornet = HeroController.SilentInstance;
        if (!hornet || !hornet.CanTakeControl()) return;

        var gap = hornet.transform.position - transform.position;
        if (Mathf.Abs(gap.x) > ReachX || Mathf.Abs(gap.y) > ReachY) return;

        if (QuestManager.TryGetFullQuestBase(Graveyard.BurialQuest, out var quest)) Reach(quest);
        else Graveyard.Log.LogError("The burial quest is missing. Is the Architect folder installed next to the mod?");

        enabled = false;
    }

    protected abstract void Reach(FullQuestBase quest);
}

/// <summary>Starts the quest at the tablet in the first room.</summary>
internal sealed class BurialQuestStart : NearHornet
{
    protected override void Reach(FullQuestBase quest)
    {
        if (!quest.IsAccepted && !quest.IsCompleted) quest.BeginQuest(null, true);
    }
}

/// <summary>Takes the three tokens at the tomb and gives the Mourner's Knot.</summary>
internal sealed class BurialQuestEnd : NearHornet
{
    protected override void Reach(FullQuestBase quest)
    {
        if (!quest.IsCompleted)
        {
            if (!quest.CanComplete) return;

            // Hornet may have walked past the tablet with every token in hand.
            if (!quest.IsAccepted) quest.BeginQuest(null, false);
            if (quest.TryEndQuest(GiveKnot, true, false, true)) return;
        }

        // Also covers a game closed between finishing the quest and receiving the tool.
        if (quest.IsCompleted) GiveKnot();
    }

    private static void GiveKnot()
    {
        var knot = ToolItemManager.GetToolByName(Graveyard.KnotTool);
        if (!knot) Graveyard.Log.LogError("The Mourner's Knot is missing. Is the Architect folder installed?");
        else if (!knot.IsUnlocked) knot.Unlock(null, ToolItem.PopupFlags.Default);
    }
}
