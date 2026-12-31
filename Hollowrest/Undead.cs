using System.Collections;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>
/// Makes a bug get back up once after it is killed, unless the Mourner's Knot is equipped.
/// The second life is a separate hidden enemy, so the first death stays an ordinary one.
/// </summary>
internal sealed class Undead : MonoBehaviour
{
    private const float RiseDelay = 2.5f;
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
        yield return new WaitForSeconds(RiseDelay);

        var risen = Graveyard.TakeRisen(_number);
        if (risen != null && !ToolItemManager.IsToolEquipped(Graveyard.KnotTool))
        {
            // The corpse may have been knocked away, so stand up where it lies.
            var corpse = _corpse;
            var lies = corpse && corpse!.activeInHierarchy;
            var at = lies ? corpse!.transform.position : diedAt;
            if (lies) corpse!.SetActive(false);

            risen.transform.position = new Vector3(at.x, at.y + 0.3f, risen.transform.position.z);
            risen.SetActive(true);
        }

        Destroy(gameObject);
    }

    private void OnDestroy()
    {
        if (_health) _health.OnDeath -= OnDeath;
        if (_effects) _effects!.CorpseEmitted -= OnCorpse;
    }
}
