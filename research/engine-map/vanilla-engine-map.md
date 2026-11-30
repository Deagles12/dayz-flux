# Vanilla Engine Map (generated)

Corpus: 3,057 files, 7,270 classes.

## Largest classes by method count

| Class | Base | Methods | File |
|---|---|---:|---|
| `PlayerBase` | `ManBase` | 626 | `4_world/entities/manbase/playerbase.c` |
| `EntityAI` | `Entity` | 416 | `3_game/entities/entityai.c` |
| `ItemBase` | `InventoryItem` | 300 | `4_world/entities/itembase.c` |
| `FireplaceBase` | `ItemBase` | 172 | `4_world/entities/itembase/fireplacebase.c` |
| `PluginDiagMenuClient` | `PluginDiagMenu` | 158 | `4_world/plugins/pluginbase/plugindiagmenu/plugindiagmenuclient.c` |
| `DayZGame` | `CGame` | 150 | `3_game/dayzgame.c` |
| `CarScript` | `Car` | 141 | `4_world/entities/vehicles/carscript.c` |
| `DayZPlayerImplement` | `DayZPlayer` | 140 | `4_world/entities/dayzplayerimplement.c` |
| `Object` | `IEntity` | 126 | `3_game/entities/object.c` |
| `ComponentEnergyManager` | `Component` | 118 | `3_game/tools/component/componentenergymanager.c` |
| `PluginConfigDebugProfile` | `PluginConfigHandler` | 117 | `4_world/plugins/pluginbase/pluginfilehandler/pluginconfighandler/pluginconfigdebugprofile.c` |
| `Weapon_Base` | `Weapon` | 116 | `4_world/entities/firearms/weapon_base.c` |
| `ConstructionBase` | `ConstructionBasic` | 110 | `4_world/classes/constructionbase.c` |
| `ActionBase` | `ActionBase_Basic` | 110 | `4_world/classes/useractionscomponent/actionbase.c` |
| `BaseBuildingBase` | `ItemBase` | 100 | `4_world/entities/itembase/basebuildingbase.c` |
| `Man` | `Person` | 95 | `3_game/entities/man.c` |
| `Container` | `LayoutHolder` | 92 | `5_mission/gui/inventorynew/containers/container.c` |
| `CfgGameplayHandler` | `-` | 90 | `3_game/cfggameplayhandler.c` |
| `MiscGameplayFunctions` | `-` | 89 | `4_world/static/miscgameplayfunctions.c` |
| `MissionGameplay` | `MissionBase` | 86 | `5_mission/mission/missiongameplay.c` |
| `Hologram` | `-` | 84 | `4_world/classes/hologram.c` |
| `Transport` | `Pawn` | 80 | `3_game/vehicles/transport.c` |
| `DayZPlayerInventory` | `HumanInventoryWithFSM` | 77 | `4_world/systems/inventory/dayzplayerinventory.c` |
| `TentBase` | `ItemBase` | 76 | `4_world/entities/itembase/tentbase.c` |
| `Environment` | `-` | 75 | `4_world/classes/environment/environment.c` |
| `PluginSceneManager` | `PluginBase` | 75 | `4_world/plugins/pluginbase/pluginscenemanager.c` |
| `ConstructionPartTypeData` | `-` | 74 | `4_world/classes/basebuilding/typeconstructiondata/constructionparttyped.c` |
| `MotorbikeScript` | `Motorbike` | 74 | `4_world/entities/vehicles/motorbikescript.c` |
| `Icon` | `LayoutHolder` | 74 | `5_mission/gui/inventorynew/containeditems/icon.c` |
| `ConstructionPart` | `-` | 71 | `4_world/classes/basebuilding/constructionpart.c` |
| `Edible_Base` | `ItemBase` | 70 | `4_world/entities/itembase/edible_base.c` |
| `IngameHud` | `Hud` | 66 | `5_mission/gui/ingamehud.c` |
| `SlotsIconBase` | `LayoutHolder` | 65 | `5_mission/gui/inventorynew/containeditems/slotsiconbase.c` |
| `FlammableBase` | `ItemBase` | 64 | `4_world/entities/itembase/torch.c` |
| `BoatScript` | `Boat` | 62 | `4_world/entities/vehicles/boatscript.c` |
| `DustEffectManager` | `-` | 61 | `4_world/classes/dust/dusteffectsmanager.c` |
| `GardenBase` | `ItemBase` | 60 | `4_world/entities/gardenbase.c` |
| `ZombieBase` | `DayZInfected` | 60 | `4_world/entities/creatures/infected/zombiebase.c` |
| `Debug` | `-` | 59 | `3_game/tools/debug.c` |
| `AreaDamageManager` | `AreaDamageEvents` | 59 | `4_world/classes/areadamage/areadamagenew/areadamagemanager.c` |

## Most-derived bases (inheritance hubs)

| Base | Subclasses |
|---|---:|
| `(none)` | 1209 |
| `RecipeBase` | 220 |
| `ActionContinuousBaseCB` | 176 |
| `ActionContinuousBase` | 163 |
| `ItemBase` | 115 |
| `TreeHard` | 114 |
| `Edible_Base` | 110 |
| `Managed` | 87 |
| `Inventory_Base` | 83 |
| `WeaponStableState` | 82 |
| `RockBase` | 81 |
| `ScriptedWidgetEventHandler` | 71 |
| `MagazineStorage` | 67 |
| `ModifierBase` | 61 |
| `ZombieMaleBase` | 61 |
| `BuildingWithFireplace` | 59 |
| `WeaponStateBase` | 57 |
| `ActionSingleUseBase` | 56 |
| `RecoilBase` | 55 |
| `ActionInteractBase` | 55 |
| `CarDoor` | 52 |
| `Top_Base` | 52 |
| `UIScriptedMenu` | 46 |
| `HeadGear_Base` | 42 |
| `EmoteBase` | 40 |
| `ZombieFemaleBase` | 40 |
| `BushHard` | 38 |
| `TreeSoft` | 37 |
| `PluginBase` | 36 |
| `WeaponGuardBase` | 33 |

## `modded class` overrides declared in vanilla

_None in the analyzed tree._

## How to extend this map

The analyzer stores a full class index in `class_index.json`. Per-callsite dependency and client/server flow maps are the next v0.1 deliverable (see `docs/NEXT_TASKS.md`).