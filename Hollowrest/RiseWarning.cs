using System.Collections;
using System.IO;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>
/// Shows that a dead bug is about to get up: a pale light swells over the body, wisps drift into it
/// and the corpse shakes harder and harder.
/// </summary>
internal sealed class RiseWarning : MonoBehaviour
{
    internal const float Length = 1.4f;

    private const int WispCount = 9;
    private const float Shake = 0.09f;
    private static readonly Color Pale = new(0.8f, 0.95f, 0.95f, 1f);

    private static Sprite? _sprite;

    internal static IEnumerator Play(Vector3 at, GameObject? corpse)
    {
        var warning = new GameObject("Hollowrest rise warning").AddComponent<RiseWarning>();
        warning.transform.position = at;
        yield return warning.Run(corpse);
        Destroy(warning.gameObject);
    }

    private IEnumerator Run(GameObject? corpse)
    {
        var glow = Light("Glow", 0.02f);
        var wisps = new SpriteRenderer[WispCount];
        for (var i = 0; i < WispCount; i++) wisps[i] = Light("Wisp", -0.02f);

        var body = corpse ? corpse!.transform : null;
        var rest = body ? body!.position : Vector3.zero;

        for (var time = 0f; time < Length; time += Time.deltaTime)
        {
            var done = time / Length;

            // Pulses faster as the moment gets closer.
            var pulse = 0.75f + 0.25f * Mathf.Sin(time * Mathf.Lerp(8f, 30f, done));
            Set(glow, Vector3.zero, Mathf.Lerp(1.5f, 4f, done), done * pulse);

            for (var i = 0; i < WispCount; i++)
            {
                // Each wisp starts a little after the last one and falls in from above.
                var own = Mathf.Repeat(done * 2f + i / (float)WispCount, 1f);
                var angle = Mathf.PI * (0.1f + 0.8f * i / (WispCount - 1));
                var from = new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), 0f) * (2.6f * (1f - own));
                Set(wisps[i], from, 0.45f, Mathf.Sin(own * Mathf.PI) * Mathf.Clamp01(done * 4f));
            }

            if (body) body!.position = rest + (Vector3)(Random.insideUnitCircle * (Shake * done));
            yield return null;
        }

        if (body) body!.position = rest;
    }

    private SpriteRenderer Light(string label, float z)
    {
        var part = new GameObject(label).AddComponent<SpriteRenderer>();
        part.transform.SetParent(transform, false);
        part.transform.localPosition = new Vector3(0f, 0f, z);
        part.sprite = _sprite ? _sprite : _sprite = LoadSprite();
        part.color = Color.clear;
        return part;
    }

    private static void Set(SpriteRenderer part, Vector3 offset, float size, float alpha)
    {
        offset.z = part.transform.localPosition.z;
        part.transform.localPosition = offset;
        part.transform.localScale = new Vector3(size, size, 1f);
        part.color = new Color(Pale.r, Pale.g, Pale.b, alpha);
    }

    /// <summary>One unit wide, so that its scale is its size.</summary>
    private static Sprite? LoadSprite()
    {
        var path = Path.Combine(Graveyard.Folder, "Architect", "Assets", "hr_wisp.png");
        var texture = new Texture2D(2, 2);
        if (!File.Exists(path) || !texture.LoadImage(File.ReadAllBytes(path)))
        {
            Graveyard.Log.LogError($"Can't load {path}, so the dead rise with only a shake as a warning.");
            return null;
        }

        texture.wrapMode = TextureWrapMode.Clamp;
        return Sprite.Create(texture, new Rect(0, 0, texture.width, texture.height), new Vector2(0.5f, 0.5f), texture.width);
    }
}
