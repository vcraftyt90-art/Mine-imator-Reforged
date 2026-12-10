/// performance_low_end()
/// @desc Whether the app currently runs in low-end mode: explicitly chosen
/// in Settings > Program > Performance, or the current adaptive state when
/// Auto mode is selected.

function performance_low_end()
{
	if (app.setting_performance_mode = 1)
		return true
	if (app.setting_performance_mode = -1 && perf_adaptive_low_end)
		return true
	return false
}
