using System.Collections;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>Offers the quest after Hornet reads the tablet, with the game's own yes or no prompt.</summary>
internal sealed class BurialQuestOffer : MonoBehaviour
{
    private NPCControlBase _tablet = null!;
    private bool _open;

    internal static void Attach(GameObject tablet)
    {
        var talk = tablet.GetComponentInChildren<NPCControlBase>(true);
        if (!talk)
        {
            Graveyard.Log.LogError("The tablet can't be read, so the burial quest can't be offered.");
            return;
        }

        var offer = tablet.AddComponent<BurialQuestOffer>();
        offer._tablet = talk;
        talk.EndedDialogue += offer.OnRead;
    }

    private void OnRead()
    {
        if (!_open && isActiveAndEnabled) StartCoroutine(Offer());
    }

    private IEnumerator Offer()
    {
        if (!Graveyard.TryGetQuest(out var quest) || quest.IsAccepted || quest.IsCompleted) yield break;

        _open = true;

        // The tablet gives control back a moment after its text closes.
        var hornet = HeroController.instance;
        yield return new WaitUntil(() => hornet.CanTakeControl());

        hornet.RelinquishControl();
        QuestYesNoBox.Open(Close, Close, true, quest, true);
    }

    private void Close() => StartCoroutine(GiveControlBack());

    private IEnumerator GiveControlBack()
    {
        // Long enough that the button press for the answer doesn't also make Hornet jump.
        yield return new WaitForSeconds(0.1f);
        HeroController.instance.RegainControl();
        _open = false;
    }

    private void OnDestroy()
    {
        if (_tablet) _tablet.EndedDialogue -= OnRead;
    }
}

/// <summary>Takes the three tokens when Hornet stands at the tomb, and gives the Mourner's Knot.</summary>
internal sealed class BurialQuestEnd : MonoBehaviour
{
    private const float ReachX = 2.5f;
    private const float ReachY = 4f;

    private void Update()
    {
        var hornet = HeroController.SilentInstance;
        if (!hornet || !hornet.CanTakeControl()) return;

        var gap = hornet.transform.position - transform.position;
        if (Mathf.Abs(gap.x) > ReachX || Mathf.Abs(gap.y) > ReachY) return;

        enabled = false;
        if (!Graveyard.TryGetQuest(out var quest)) return;

        // Also covers a game closed between finishing the quest and receiving the tool.
        if (quest.IsCompleted) GiveKnot();
        else if (quest.IsAccepted && quest.CanComplete) quest.TryEndQuest(GiveKnot, true, false, true);
    }

    private static void GiveKnot()
    {
        var knot = ToolItemManager.GetToolByName(Graveyard.KnotTool);
        if (!knot) Graveyard.Log.LogError("The Mourner's Knot is missing. Is the Architect folder installed?");
        else if (!knot.IsUnlocked) knot.Unlock(null, ToolItem.PopupFlags.Default);
    }
}
