class CfgPatches
{
	class Flux_Effects
	{
		units[] = {};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data","DZ_Scripts","Flux_Core"};
	};
};

class CfgMods
{
	class Flux_Effects
	{
		dir = "Flux_Effects";
		picture = "";
		action = "";
		hidePicture = "true";
		hideName = "true";
		name = "Flux Effects";
		credits = "DayZ Flux contributors";
		author = "DayZ Flux";
		version = "0.1.0";
		type = "mod";
		dependencies[] = {"Core"};

		class defs
		{
			class gameScriptModule
			{
				value = "";
				files[] = {"Flux_Effects/Scripts/3_Game"};
			};
			class missionScriptModule
			{
				value = "";
				files[] = {"Flux_Effects/Scripts/5_Mission"};
			};
		};
	};
};
