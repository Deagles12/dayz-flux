# Vanilla Engine Map (generated)

Corpus: 3,059 files, 6,808 classes.

## Largest classes by method count

| Class | Base | Methods | File |
|---|---|---:|---|
| `PlayerBase` | `ManBase` | 628 | `4_World/Entities/ManBase/PlayerBase.c` |
| `EntityAI` | `Entity` | 416 | `3_Game/Entities/EntityAI.c` |
| `ItemBase` | `InventoryItem` | 300 | `4_World/Entities/ItemBase.c` |
| `FireplaceBase` | `ItemBase` | 172 | `4_World/Entities/ItemBase/FireplaceBase.c` |
| `PluginDiagMenuClient` | `PluginDiagMenu` | 158 | `4_World/Plugins/PluginBase/PluginDiagMenu/PluginDiagMenuClient.c` |
| `DayZGame` | `CGame` | 150 | `3_Game/DayZGame.c` |
| `CarScript` | `Car` | 149 | `4_World/Entities/Vehicles/CarScript.c` |
| `DayZPlayerImplement` | `DayZPlayer` | 140 | `4_World/Entities/DayZPlayerImplement.c` |
| `Object` | `IEntity` | 126 | `3_Game/Entities/Object.c` |
| `ComponentEnergyManager` | `Component` | 118 | `3_Game/tools/Component/ComponentEnergyManager.c` |
| `PluginConfigDebugProfile` | `PluginConfigHandler` | 117 | `4_World/Plugins/PluginBase/PluginFileHandler/PluginConfigHandler/PluginConfigDebugProfile.c` |
| `Weapon_Base` | `Weapon` | 116 | `4_World/Entities/Firearms/Weapon_Base.c` |
| `ConstructionBase` | `ConstructionBasic` | 112 | `4_World/Classes/ConstructionBase.c` |
| `ActionBase` | `ActionBase_Basic` | 110 | `4_World/Classes/UserActionsComponent/ActionBase.c` |
| `BaseBuildingBase` | `ItemBase` | 102 | `4_World/Entities/ItemBase/BaseBuildingBase.c` |
| `Transport` | `Pawn` | 100 | `3_Game/Vehicles/Transport.c` |
| `Man` | `Person` | 95 | `3_Game/Entities/Man.c` |
| `CfgGameplayHandler` | `-` | 92 | `3_Game/CfgGameplayHandler.c` |
| `Container` | `LayoutHolder` | 92 | `5_Mission/GUI/InventoryNew/Containers/Container.c` |
| `MiscGameplayFunctions` | `-` | 90 | `4_World/Static/MiscGameplayFunctions.c` |
| `MissionGameplay` | `MissionBase` | 86 | `5_Mission/mission/missionGameplay.c` |
| `Hologram` | `-` | 84 | `4_World/Classes/Hologram.c` |
| `MotorbikeScript` | `Motorbike` | 84 | `4_World/Entities/Vehicles/MotorbikeScript.c` |
| `ConstructionPartTypeData` | `-` | 79 | `4_World/Classes/BaseBuilding/TypeConstructionData/ConstructionPartTyped.c` |
| `DayZPlayerInventory` | `HumanInventoryWithFSM` | 79 | `4_World/Systems/Inventory/DayZPlayerInventory.c` |
| `ConstructionPart` | `-` | 76 | `4_World/Classes/BaseBuilding/ConstructionPart.c` |
| `TentBase` | `ItemBase` | 76 | `4_World/Entities/ItemBase/TentBase.c` |
| `Environment` | `-` | 75 | `4_World/Classes/Environment/Environment.c` |
| `PluginSceneManager` | `PluginBase` | 75 | `4_World/Plugins/PluginBase/PluginSceneManager.c` |
| `Icon` | `LayoutHolder` | 74 | `5_Mission/GUI/InventoryNew/ContainedItems/Icon.c` |
| `Edible_Base` | `ItemBase` | 70 | `4_World/Entities/ItemBase/Edible_Base.c` |
| `SlotsIconBase` | `LayoutHolder` | 68 | `5_Mission/GUI/InventoryNew/ContainedItems/SlotsIconBase.c` |
| `BoatScript` | `Boat` | 66 | `4_World/Entities/Vehicles/BoatScript.c` |
| `IngameHud` | `Hud` | 66 | `5_Mission/GUI/IngameHud.c` |
| `FlammableBase` | `ItemBase` | 64 | `4_World/Entities/ItemBase/Torch.c` |
| `DustEffectManager` | `-` | 61 | `4_World/Classes/Dust/DustEffectsManager.c` |
| `GardenBase` | `ItemBase` | 60 | `4_World/Entities/GardenBase.c` |
| `ZombieBase` | `DayZInfected` | 60 | `4_World/Entities/Creatures/Infected/ZombieBase.c` |
| `Debug` | `-` | 59 | `3_Game/tools/Debug.c` |
| `AreaDamageManager` | `AreaDamageEvents` | 59 | `4_World/Classes/AreaDamage/AreaDamageNew/AreaDamageManager.c` |

## Most-derived bases (inheritance hubs)

| Base | Subclasses |
|---|---:|
| `(none)` | 741 |
| `RecipeBase` | 220 |
| `ActionContinuousBaseCB` | 176 |
| `ActionContinuousBase` | 163 |
| `ItemBase` | 115 |
| `TreeHard` | 114 |
| `Edible_Base` | 110 |
| `Managed` | 88 |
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