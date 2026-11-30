class CfgPatches
{
	class Flux_UI
	{
		units[] = {};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data","DZ_Scripts","Flux_Core"};
	};
};

class CfgMods
{
	class Flux_UI
	{
		dir = "Flux_UI";
		picture = "";
		action = "";
		hidePicture = "true";
		hideName = "true";
		name = "Flux UI";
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
				files[] = {"Flux_UI/Scripts/3_Game"};
			};
			class missionScriptModule
			{
				value = "";
				files[] = {"Flux_UI/Scripts/5_Mission"};
			};
		};
	};
};
