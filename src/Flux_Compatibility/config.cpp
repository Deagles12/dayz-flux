class CfgPatches
{
	class Flux_Compatibility
	{
		units[] = {};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data","DZ_Scripts","Flux_Core"};
	};
};

class CfgMods
{
	class Flux_Compatibility
	{
		dir = "Flux_Compatibility";
		picture = "";
		action = "";
		hidePicture = "true";
		hideName = "true";
		name = "Flux Compatibility";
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
				files[] = {"Flux_Compatibility/Scripts/3_Game"};
			};
			class missionScriptModule
			{
				value = "";
				files[] = {"Flux_Compatibility/Scripts/5_Mission"};
			};
		};
	};
};
