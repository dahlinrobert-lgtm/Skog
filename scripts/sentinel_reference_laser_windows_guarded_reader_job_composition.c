/* Hosted synthetic composition only. No private paths or owner entry point.
 * Hold the reviewed prefix metadata handles through a fixed 4096-byte read.
 * Not a handle-relative traversal, physical residency or no-egress proof. */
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

#define metadata_fixture base_reader_metadata_fixture
#define windows_fixture base_reader_windows_fixture
#define receipt reader_receipt
#define main reader_fixture_main
#include "sentinel_reference_laser_windows_reader_fixture.c"
#undef main
#undef receipt
#undef windows_fixture
#undef metadata_fixture

static bool reader_metadata_fixture(void)
{
    return path_metadata_fixture() && base_reader_metadata_fixture();
}

#ifdef _WIN32
enum read_case { GOOD_READ, WRONG_ID, HARDLINK };
/* Both independently rehearsed selectors observe the very same open handle. */
static bool both_metadata(HANDLE h, const struct ancestor_guard *g,
                          struct metadata *m, struct identity *p)
{
    return guard_valid(g) && observe(h, m) && path_observe(h, p) &&
           m->volume == p->volume && p->volume == g->ids[0].volume &&
           memcmp(m->index, p->id, 16u) == 0 && m->attributes == p->attrs && m->links == p->links;
}

/* Only a good, single-link, matching handle may reach ReadFile. Both negative
 * cases require observed reasons, not merely a generic nonzero return. */
static bool guarded_read(const struct ancestor_guard *g, const struct metadata *created,
                         const unsigned char *expected, enum read_case scenario)
{
    struct metadata before, after, single;
    struct identity p, q, single_path;
    unsigned char received[FIXTURE_BYTES];
    DWORD got = 0;
    bool ok = false;
    HANDLE h;
    if (!guard_valid(g)) return false;
    h = CreateFileW(fixture_name, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                    FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    if (!both_metadata(h, g, &before, &p)) goto cleanup;
    if (scenario == HARDLINK) {
        single = before; single.links = 1u;
        single_path = p; single_path.links = 1u;
        ok = before.links == 2u && p.links == 2u && same_identity(created, &before) &&
             !eligible(&before) && !acceptable(&p, false) && eligible(&single) &&
             acceptable(&single_path, false);
        goto cleanup;
    }
    if (!eligible(&before) || !acceptable(&p, false)) goto cleanup;
    if (scenario == WRONG_ID) {
        ok = !same_identity(created, &before);
        goto cleanup;
    }
    if (scenario != GOOD_READ || !same_identity(created, &before) || !guard_valid(g)) goto cleanup;
    ok = ReadFile(h, received, FIXTURE_BYTES, &got, NULL) && got == FIXTURE_BYTES &&
         memcmp(received, expected, FIXTURE_BYTES) == 0 && both_metadata(h, g, &after, &q) &&
         stable(&before, &after) && acceptable(&q, false) && same(&p, &q);
cleanup:
    if (!CloseHandle(h)) ok = false;
    return ok && guard_valid(g);
}

static bool guarded_content(const struct ancestor_guard *g)
{
    static const wchar_t alias[] = L"native-reader-alias.bin";
    struct metadata created, wrong;
    struct identity p;
    unsigned char expected[FIXTURE_BYTES];
    DWORD written = 0;
    size_t i;
    bool ok;
    HANDLE h;
    if (!guard_valid(g)) return false;
    for (i = 0; i < sizeof expected; ++i) expected[i] = (unsigned char)(i ^ 0x5au);
    h = CreateFileW(fixture_name, GENERIC_WRITE | FILE_READ_ATTRIBUTES, 0, NULL, CREATE_NEW,
                    FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = both_metadata(h, g, &created, &p) && acceptable(&p, false) &&
         WriteFile(h, expected, FIXTURE_BYTES, &written, NULL) && written == FIXTURE_BYTES &&
         FlushFileBuffers(h) && both_metadata(h, g, &created, &p) && eligible(&created) &&
         acceptable(&p, false);
    if (!CloseHandle(h)) ok = false;
    if (!ok) return false;
    wrong = created; wrong.index[15] ^= 1u;
    if (!guarded_read(g, &wrong, expected, WRONG_ID) || !guard_valid(g)) return false;
    if (!CreateHardLinkW(alias, fixture_name, NULL)) return false;
    ok = guarded_read(g, &created, expected, HARDLINK);
    /* Remove only our successfully created synthetic alias. */
    if (!DeleteFileW(alias)) ok = false;
    return ok && guarded_read(g, &created, expected, GOOD_READ);
}

static bool reader_windows_fixture(void)
{
    struct ancestor_guard g = {0};
    bool ok = guard_open(&g) && guard_valid(&g) && guarded_content(&g) && guard_valid(&g);
    if (!guard_close(&g)) ok = false;
    return ok;
}
#endif

#define SKOGSSIKT_READER_COMPOSITION 1
#include "sentinel_reference_laser_windows_job_fixture.c"
