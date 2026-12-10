/// action_performance_mode(mode)
/// @arg mode
/// @desc Settings radio callback: -1 auto-detect (follow the test result),
/// 0 normal, 1 low-end PC.

function action_performance_mode(mode)
{
	if (mode != -1 && perf_test_state = 1 && !perf_test_visible)
		performance_test_cancel()

	setting_performance_mode = mode
	perf_adaptive_low_end = (mode = -1 && setting_performance_detected = 1)
	perf_adaptive_frame_count = 0
	perf_adaptive_slow_windows = 0
	perf_adaptive_fast_windows = 0
	perf_autodetect_pending = (mode = -1 && setting_performance_detected = -1 && perf_test_state = 0)
	settings_save()
	
	log("Performance: mode set to", mode = -1 ? "auto" : (mode = 1 ? "low-end" : "normal"))
}
