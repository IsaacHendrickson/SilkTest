using System;
using System.Collections;
using TeamCherry.Localization;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>Something Hornet can read, followed by a yes or no question.</summary>
internal abstract class ReadingSpot : MonoBehaviour
{
    private BasicNPC _spot = null!;
    private bool _asking;

    internal static void Attach<T>(GameObject obj) where T : ReadingSpot
    {
        var spot = obj.GetComponentInChildren<BasicNPC>(true);
        if (!spot)
        {
            Graveyard.Log.LogError($"{typeof(T).Name} can't be read, so the burial quest won't work.");
            return;
        }

        var reading = obj.AddComponent<T>();
        reading._spot = spot;
        reading.SetText();
        spot.EndedDialogue += reading.OnRead;
    }

    protected abstract string Text { get; }

    /// <summary>Asks the question, if there is one to ask. Call <see cref="Release"/> once it's settled.</summary>
    protected abstract bool TryAsk(FullQuestBase quest);

    /// <summary>Architect shows text from this made-up sheet as it is, instead of looking it up.</summary>
    protected void SetText()
    {
        var text = new LocalisedString("ArchitectMod", Text);
        _spot.talkText = [text];
        _spot.repeatText = text;
        _spot.returnText = default;
    }

    private void OnRead()
    {
        if (!_asking && isActiveAndEnabled) StartCoroutine(Ask());
    }

    private IEnumerator Ask()
    {
        if (!Graveyard.TryGetQuest(out var quest)) yield break;

        // Control comes back a moment after the text closes.
        _asking = true;
        var hornet = HeroController.instance;
        yield return new WaitUntil(() => hornet.CanTakeControl());

        hornet.RelinquishControl();
        if (!TryAsk(quest)) Release();
    }

    protected void Offer(FullQuestBase quest) => QuestYesNoBox.Open(Release, Release, true, quest, true);

    protected void Release()
    {
        if (_asking) StartCoroutine(GiveControlBack());
    }

    private IEnumerator GiveControlBack()
    {
        // Long enough that the button press for the answer doesn't also make Hornet jump.
        yield return new WaitForSeconds(0.1f);
        if (!_asking) yield break;
        _asking = false;
        HeroController.instance.RegainControl();
    }

    private void OnDestroy()
    {
        if (_spot) _spot.EndedDialogue -= OnRead;
    }
}

/// <summary>Offers the quest, a few steps inside the graveyard.</summary>
internal sealed class Tablet : ReadingSpot
{
    protected override string Text =>
        "Here lie the pilgrims whom the road refused.<page>" +
        "Three were buried without their tokens, and none who rest beside them can sleep.<page>" +
        "Carry the tokens into the mausoleum, and let the bones be still.";

    protected override bool TryAsk(FullQuestBase quest)
    {
        if (quest.IsAccepted || quest.IsCompleted) return false;
        Offer(quest);
        return true;
    }

    /// <summary>Wipes the writing off the game's sign and lights it, so that it's hard to miss.</summary>
    internal static void Dress(GameObject sign)
    {
        foreach (var part in sign.GetComponentsInChildren<SpriteRenderer>(true))
        {
            if (part.gameObject != sign) part.enabled = false;
        }

        var at = sign.transform.position;
        Art.Show("hr_wisp", sign.transform, at + new Vector3(0f, 0.3f, 0.1f), 7f, new Color(0.8f, 0.95f, 0.95f, 0.55f));
        Art.Show("hr_rite_large", sign.transform, at + new Vector3(0f, 0f, -0.02f), 1.7f, Color.white);
    }
}

/// <summary>Takes the three tokens inside the mausoleum and gives the Mourner's Knot.</summary>
internal sealed class Altar : ReadingSpot
{
    private const float PromptTimeout = 15f;

    private bool _laid;

    private static bool Finished => Graveyard.TryGetQuest(out var quest) && quest.IsCompleted;

    protected override string Text => Finished
        ? "Three burial tokens lie in the hollows. The bones are still."
        : "Three hollows are worn into the skull, each the size of a burial token.";

    private void Start()
    {
        if (Finished) ShowTokens();
    }

    protected override bool TryAsk(FullQuestBase quest)
    {
        // Also covers a game closed between finishing the quest and receiving the tool.
        if (quest.IsCompleted)
        {
            GiveKnot();
            return false;
        }

        if (!quest.IsAccepted)
        {
            Offer(quest);
            return true;
        }

        if (!quest.CanComplete) return false;

        DialogueYesNoBox.Open(() => StartCoroutine(Lay(quest)), Release, true, "Lay the three burial tokens to rest?", null);
        return true;
    }

    private IEnumerator Lay(FullQuestBase quest)
    {
        // Let the question close before the quest's own message opens.
        yield return new WaitForSeconds(0.3f);

        var closed = false;
        if (quest.TryEndQuest(() => closed = true, true, false, true))
        {
            ShowTokens();
            for (var waited = 0f; !closed && waited < PromptTimeout; waited += Time.unscaledDeltaTime) yield return null;
            GiveKnot();
            SetText();
        }
        else
        {
            Graveyard.Log.LogWarning("The burial quest didn't accept the tokens.");
        }

        Release();
    }

    private void ShowTokens()
    {
        if (_laid) return;
        _laid = true;

        for (var i = -1; i <= 1; i++)
        {
            // The spot is 2.35 above the floor, and the skull is a little over 2 high.
            var at = transform.position + new Vector3(i * 1.3f, i == 0 ? 0.25f : 0f, 0.2f);
            Art.Show("hr_wisp", transform, at + new Vector3(0f, 0f, 0.02f), 2.2f, new Color(0.8f, 0.95f, 0.95f, 0.5f));
            Art.Show("hr_token", transform, at, 0.9f, Color.white);
        }
    }

    private static void GiveKnot()
    {
        var knot = ToolItemManager.GetToolByName(Graveyard.KnotTool);
        if (!knot) Graveyard.Log.LogError("The Mourner's Knot is missing. Is the Architect folder installed?");
        else if (!knot.IsUnlocked) knot.Unlock(null, ToolItem.PopupFlags.Default);
    }
}
