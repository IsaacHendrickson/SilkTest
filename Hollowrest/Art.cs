using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace MyFirstMod.Hollowrest;

/// <summary>This mod's own pictures, from Architect/Assets.</summary>
internal static class Art
{
    private static readonly Dictionary<string, Sprite?> Loaded = [];

    /// <summary>One unit wide, so that an object's scale is its size.</summary>
    internal static Sprite? Load(string name)
    {
        if (Loaded.TryGetValue(name, out var known)) return known;

        var path = Path.Combine(Graveyard.Folder, "Architect", "Assets", $"{name}.png");
        var texture = new Texture2D(2, 2);
        if (!File.Exists(path) || !texture.LoadImage(File.ReadAllBytes(path)))
        {
            Graveyard.Log.LogError($"Can't load {path}.");
            return Loaded[name] = null;
        }

        texture.wrapMode = TextureWrapMode.Clamp;
        var area = new Rect(0, 0, texture.width, texture.height);
        return Loaded[name] = Sprite.Create(texture, area, new Vector2(0.5f, 0.5f), texture.width);
    }

    internal static SpriteRenderer Show(string name, Transform parent, Vector3 at, float size, Color colour)
    {
        var picture = new GameObject($"Hollowrest {name}").AddComponent<SpriteRenderer>();
        picture.transform.position = at;
        picture.transform.localScale = new Vector3(size, size, 1f);
        picture.transform.SetParent(parent, true);
        picture.sprite = Load(name);
        picture.color = colour;
        return picture;
    }
}
