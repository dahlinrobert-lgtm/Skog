/*
 * Fixed hosted path + reader + Job composition. Reuse the same fixtures,
 * without adding an owner entry point or caller-selected input.
 */
#define metadata_fixture path_metadata_fixture
#define windows_fixture path_windows_fixture
#define observe path_observe
#define receipt path_receipt
#define main path_fixture_main
#include "sentinel_reference_laser_windows_path_fixture.c"
#undef main
#undef receipt
#undef observe
#undef windows_fixture
#undef metadata_fixture

#define SKOGSSIKT_PATH_READER_COMPOSITION 1
#define metadata_fixture reader_metadata_fixture
#define windows_fixture reader_windows_fixture
#define receipt reader_receipt
#define main reader_fixture_main
#include "sentinel_reference_laser_windows_reader_fixture.c"
#undef main
#undef receipt
#undef windows_fixture
#undef metadata_fixture

#define SKOGSSIKT_READER_COMPOSITION 1
#include "sentinel_reference_laser_windows_job_fixture.c"
