/*
 * Separate hosted synthetic translation unit. Namespaces fixture helpers
 * from the independently tested reader and enables one fixed job mode.
 * No owner path, external command input or real-data entry point.
 */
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
