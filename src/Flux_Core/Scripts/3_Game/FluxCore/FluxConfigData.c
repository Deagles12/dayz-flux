class FluxConfigData
{
	bool Enabled = true;
	bool SafeMode = false;
	bool Diagnostics = false;
	bool VerboseLog = false;
	ref array<string> DisabledModules = new array<string>();
};
