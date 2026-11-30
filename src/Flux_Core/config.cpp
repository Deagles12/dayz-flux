class CfgPatches
{
	class Flux_Core
	{
		units[] = {};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data","DZ_Scripts"};
	};
};

class CfgMods
{
	class Flux_Core
	{
		dir = "Flux_Core";
		picture = "";
		action = "";
		hidePicture = "true";
		hideName = "true";
		name = "Flux Core";
		credits = "DayZ Flux contributors";
		author = "DayZ Flux";
		version = "0.1.0";
		type = "mod";
		dependencies[] = {};

		class defs
		{
			class gameScriptModule
			{
				value = "";
				files[] = {"Flux_Core/Scripts/3_Game"};
			};
			class missionScriptModule
			{
				value = "";
				files[] = {"Flux_Core/Scripts/5_Mission"};
			};
		};
	};
};
