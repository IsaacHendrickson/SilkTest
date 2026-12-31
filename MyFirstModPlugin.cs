using BepInEx;
using HarmonyLib;

namespace MyFirstMod;

// TODO - adjust the plugin guid as needed
[BepInAutoPlugin(id: "io.github.isaachendrickson.myfirstmod")]
public partial class MyFirstModPlugin : BaseUnityPlugin
{
    private void Awake()
    {
        
        // Put your initialization logic here
        Logger.LogInfo($"Plugin {Name} ({Id}) has loaded!");
        Logger.LogInfo($"Hello World");
        Harmony.CreateAndPatchAll(typeof(MyFirstModPlugin), null);
    }

    [HarmonyPostfix]
    [HarmonyPatch(typeof(PlayerData), "AddGeo")]
    
    private static void AddGeoPostFix(PlayerData __instance, int amount){
        __instance.geo += amount;
    }
}
