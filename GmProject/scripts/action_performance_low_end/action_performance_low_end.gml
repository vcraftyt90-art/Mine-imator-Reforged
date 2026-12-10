/// action_performance_low_end(enabled)
/// @arg enabled
/// @desc Settings switch callback (the quick toggle on the Performance
/// section header): turns low-end mode on or off as an explicit choice.

function action_performance_low_end(enabled)
{
	if (perf_test_state = 1 && !perf_test_visible)
		performance_test_cancel()

	setting_performance_mode = (enabled ? 1 : 0)
	perf_adaptive_low_end = false
	perf_adaptive_frame_count = 0
	perf_adaptive_slow_windows = 0
	perf_adaptive_fast_windows = 0
	perf_autodetect_pending = false
	settings_save()
	
	log("Performance: low-end mode", enabled ? "enabled" : "disabled")
}
