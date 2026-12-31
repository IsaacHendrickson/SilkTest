using System.Collections;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>
/// Makes a bug get back up once after it is killed, unless the Mourner's Knot is equipped.
/// The second life is a separate hidden enemy, so the first death stays an ordinary one.
/// </summary>
internal sealed class Undead : MonoBehaviour
{
    private const float LieStill = 1.2f;
    private static readonly Color DeadColour = new(0.7f, 0.78f, 0.8f, 1f);

    private string _number = "";
    private HealthManager _health = null!;
    private EnemyDeathEffects? _effects;
    private GameObject? _corpse;

    /// <summary>Lives on its own object, because the game switches an enemy off when it dies.</summary>
    internal static void Watch(GameObject enemy, string number)
    {
        var health = enemy.GetComponentInChildren<HealthManager>(true);
        if (!health)
        {
            Graveyard.Log.LogWarning($"Undead {number} has no health, so it can't rise.");
            return;
        }

        var watcher = new GameObject($"Hollowrest undead {number}").AddComponent<Undead>();
        watcher._number = number;
        watcher._health = health;
        watcher._effects = health.GetComponent<EnemyDeathEffects>();

        health.OnDeath += watcher.OnDeath;
        if (watcher._effects) watcher._effects!.CorpseEmitted += watcher.OnCorpse;
    }

    internal static void Pale(GameObject enemy)
    {
        foreach (var sprite in enemy.GetComponentsInChildren<tk2dBaseSprite>(true)) sprite.color *= DeadColour;
    }

    private void OnCorpse(GameObject corpse) => _corpse = corpse;

    private void OnDeath()
    {
        _health.OnDeath -= OnDeath;
        StartCoroutine(Rise(_health.transform.position));
    }

    private IEnumerator Rise(Vector3 diedAt)
    {
        yield return new WaitForSeconds(LieStill);

        // Corpses can be knocked a long way or fall from the air, so wait for this one to settle.
        for (var waited = 0f; waited < 2f && Corpse is { } falling; waited += 0.1f)
        {
            var before = falling.transform.position;
            yield return new WaitForSeconds(0.1f);
            if (!falling || (falling.transform.position - before).sqrMagnitude < 0.0004f) break;
        }

        var risen = Graveyard.TakeRisen(_number);
        if (risen != null && !ToolItemManager.IsToolEquipped(Graveyard.KnotTool))
        {
            var at = Corpse is { } lying ? lying.transform.position : diedAt;
            yield return RiseWarning.Play(at, Corpse);

            if (Corpse is { } body) body.SetActive(false);
            if (risen)
            {
                risen.transform.position = new Vector3(at.x, at.y + 0.3f, risen.transform.position.z);
                risen.SetActive(true);
            }
        }

        Destroy(gameObject);
    }

    /// <summary>The body, if there is one that is still in the room.</summary>
    private GameObject? Corpse => _corpse && _corpse!.activeInHierarchy ? _corpse : null;

    private void OnDestroy()
    {
        if (_health) _health.OnDeath -= OnDeath;
        if (_effects) _effects!.CorpseEmitted -= OnCorpse;
    }
}
