class CfgPatches
{
	class Flux_Runtime
	{
		units[] = {};
		weapons[] = {};
		requiredVersion = 0.1;
		requiredAddons[] = {"DZ_Data","DZ_Scripts","Flux_Core"};
	};
};

class CfgMods
{
	class Flux_Runtime
	{
		dir = "Flux_Runtime";
		picture = "";
		action = "";
		hidePicture = "true";
		hideName = "true";
		name = "Flux Runtime";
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
				files[] = {"Flux_Runtime/Scripts/3_Game"};
			};
			class missionScriptModule
			{
				value = "";
				files[] = {"Flux_Runtime/Scripts/5_Mission"};
			};
		};
	};
};
