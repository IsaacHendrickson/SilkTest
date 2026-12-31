using System.IO;
using BepInEx;
using HarmonyLib;
using MyFirstMod.Hollowrest;

namespace MyFirstMod;

// TODO - adjust the plugin guid as needed
[BepInAutoPlugin(id: "io.github.isaachendrickson.myfirstmod")]
[BepInDependency(Graveyard.ArchitectId)]
public partial class MyFirstModPlugin : BaseUnityPlugin
{
    private void Awake()
    {
        
        // Put your initialization logic here
        Logger.LogInfo($"Plugin {Name} ({Id}) has loaded!");
        Logger.LogInfo($"Hello World");
        Harmony.CreateAndPatchAll(typeof(MyFirstModPlugin), null);
        Graveyard.Init(Logger, Path.GetDirectoryName(Info.Location));
    }

    [HarmonyPostfix]
    [HarmonyPatch(typeof(PlayerData), "AddGeo")]
    
    private static void AddGeoPostFix(PlayerData __instance, int amount){
        __instance.geo += amount;
    }
}
