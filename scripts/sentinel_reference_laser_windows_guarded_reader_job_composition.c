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

/* Compile-time synthetic-only variant of the existing fixture. No new
 * executable entrypoint, input argument, file name, or report selector. */
#ifndef SKOGSSIKT_INVENTORY_JSON_FIXTURE
#define SKOGSSIKT_INVENTORY_JSON_FIXTURE 0
#endif
#if SKOGSSIKT_INVENTORY_JSON_FIXTURE < 0 || SKOGSSIKT_INVENTORY_JSON_FIXTURE > 2
#error Unsupported synthetic fixture variant
#endif

static bool fixed_fixture_bytes(unsigned char *out)
{
#if SKOGSSIKT_INVENTORY_JSON_FIXTURE
    static const char report[] =
        "{\"schema_version\":\"2.1\",\"scan_mode\":\"read-only\",\"generated_at_utc\":\"2026"
        "-12-21T07:00:00.1234567Z\",\"inventory_status\":\"complete\",\"discovery_compl"
        "ete\":true,\"hash_enabled\":false,\"error_count\":0,\"root_count\":3,\"file_coun"
        "t\":1,\"roots\":[{\"root_id\":\"dddddddddddddddddddddddddddddddddddddddddddddd"
        "dddddddddddddddddd\",\"status\":\"complete\",\"error_count\":0,\"file_count\":0},"
        "{\"root_id\":\"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        "aaaa\",\"status\":\"complete\",\"error_count\":0,\"file_count\":1},{\"root_id\":\"bb"
        "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\",\"status\""
        ":\"complete\",\"error_count\":0,\"file_count\":0}],\"files\":[{\"root_id\":\"aaaaaa"
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\",\"relative_pa"
        "th\":\"synthetic-fixture\\\\item-0.zip\",\"size_bytes\":10}]}";
    const size_t offset = SKOGSSIKT_INVENTORY_JSON_FIXTURE == 2 ? 3u : 0u;
    if (sizeof report - 1u + offset >= FIXTURE_BYTES) return false;
    memset(out, ' ', FIXTURE_BYTES);
    if (offset) { out[0] = 0xefu; out[1] = 0xbbu; out[2] = 0xbfu; }
    memcpy(out + offset, report, sizeof report - 1u);
    return out[offset] == '{' && out[FIXTURE_BYTES - 1u] == ' ';
#else
    size_t i;
    for (i = 0u; i < FIXTURE_BYTES; ++i) out[i] = (unsigned char)(i ^ 0x5au);
    return true;
#endif
}

enum selection { DENY_INVALID, DENY_ID, DENY_LINK, DENY_SIZE, ALLOW_READ };

/* Pure decision from two agreeing metadata selectors. No byte authority is
 * derived from an exit code, the selected name or the expected test case. */
static enum selection select_metadata(const struct metadata *created,
                                      const struct metadata *m,
                                      const struct identity *p)
{
    struct metadata single = *m;
    struct identity single_path = *p;
    if (m->volume != p->volume || memcmp(m->index, p->id, 16u) != 0 ||
        m->attributes != p->attrs || m->links != p->links) return DENY_INVALID;
    single.links = 1u; single.size = FIXTURE_BYTES;
    single_path.links = 1u;
    if (!eligible(&single) || !acceptable(&single_path, false)) return DENY_INVALID;
    if (!same_identity(created, m)) return DENY_ID;
    if (m->links != 1u) return DENY_LINK;
    if (m->size != FIXTURE_BYTES) return DENY_SIZE;
    return stable(created, m) ? ALLOW_READ : DENY_INVALID;
}

static bool reader_metadata_fixture(void)
{
    const struct metadata good = {FIXTURE_BYTES, 0x80u, 1u, 7u, {9u}, 11u};
    const struct identity path = {7u, {9u}, 0x80u, 1u, 0u};
    struct metadata m = good;
    struct identity p = path;
    unsigned char fixture[FIXTURE_BYTES];
    if (!fixed_fixture_bytes(fixture) || !path_metadata_fixture() || !base_reader_metadata_fixture() ||
        select_metadata(&good, &m, &p) != ALLOW_READ) return false;
    m.index[15] ^= 1u; p.id[15] ^= 1u;
    if (select_metadata(&good, &m, &p) != DENY_ID) return false;
    m = good; p = path; m.links = 2u; p.links = 2u;
    if (select_metadata(&good, &m, &p) != DENY_LINK) return false;
    m = good; p = path; m.size = 1u;
    if (select_metadata(&good, &m, &p) != DENY_SIZE) return false;
    m.size = FIXTURE_BYTES + 1u;
    if (select_metadata(&good, &m, &p) != DENY_SIZE) return false;
    m = good; p = path; p.tag = 1u;
    if (select_metadata(&good, &m, &p) != DENY_INVALID) return false;
    p = path; p.id[15] ^= 1u;
    if (select_metadata(&good, &m, &p) != DENY_INVALID) return false;
    p = path; m.write_time++;
    return select_metadata(&good, &m, &p) == DENY_INVALID;
}

#ifdef _WIN32
/* Both independently rehearsed selectors observe the very same open handle. */
static bool both_metadata(HANDLE h, const struct ancestor_guard *g,
                          struct metadata *m, struct identity *p)
{
    return guard_valid(g) && observe(h, m) && path_observe(h, p) &&
           m->volume == p->volume && p->volume == g->ids[0].volume &&
           memcmp(m->index, p->id, 16u) == 0 && m->attributes == p->attrs && m->links == p->links;
}

static HANDLE metadata_only(const wchar_t *name)
{
    return CreateFileW(name, FILE_READ_ATTRIBUTES, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                       FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
}

/* Retain the attribute-only handle while requesting content access, and
 * independently validate both handles again before and after the read.
 * Only internally selected owned fixture names are passed here. */
static bool guarded_read(const struct ancestor_guard *g, const wchar_t *name,
                         const struct metadata *created, const unsigned char *expected,
                         enum selection expected_decision)
{
    struct metadata selected, before, after, final_meta;
    struct identity p, q, after_path, final_path;
    unsigned char received[FIXTURE_BYTES];
    DWORD got = 0;
    bool ok = false, content_requested = false, read_attempted = false;
    enum selection decision = DENY_INVALID;
    HANDLE h = INVALID_HANDLE_VALUE, attributes;
    if (!guard_valid(g)) return false;
    attributes = metadata_only(name);
    if (attributes == INVALID_HANDLE_VALUE) return false;
    if (!both_metadata(attributes, g, &selected, &p)) goto cleanup;
    decision = select_metadata(created, &selected, &p);
    if (decision != ALLOW_READ) {
        ok = decision == expected_decision &&
             ((decision == DENY_ID && eligible(&selected) && acceptable(&p, false)) ||
              (decision == DENY_LINK && selected.links == 2u &&
               selected.size == FIXTURE_BYTES && created->size == FIXTURE_BYTES) ||
              (decision == DENY_SIZE && selected.links == 1u &&
               selected.size == 1u && created->size == 1u));
        goto cleanup;
    }
    /* No negative test may request content merely because its expected result
     * is wrong. The decision, not the scenario, controls the gate. */
    if (expected_decision != ALLOW_READ || !guard_valid(g)) goto cleanup;
    content_requested = true;
    h = CreateFileW(name, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING,
                    FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE || !both_metadata(h, g, &before, &q) ||
        select_metadata(&selected, &before, &q) != ALLOW_READ ||
        !same(&p, &q)) goto cleanup;
    read_attempted = true;
    ok = ReadFile(h, received, FIXTURE_BYTES, &got, NULL) && got == FIXTURE_BYTES &&
         memcmp(received, expected, FIXTURE_BYTES) == 0 &&
         both_metadata(h, g, &after, &after_path) &&
         select_metadata(&before, &after, &after_path) == ALLOW_READ &&
         same(&q, &after_path) && both_metadata(attributes, g, &final_meta, &final_path) &&
         select_metadata(&selected, &final_meta, &final_path) == ALLOW_READ &&
         same(&p, &final_path);
cleanup:
    if (h != INVALID_HANDLE_VALUE && !CloseHandle(h)) ok = false;
    if (!CloseHandle(attributes)) ok = false;
    return ok && guard_valid(g) &&
           (expected_decision == ALLOW_READ ? content_requested && read_attempted :
                                              !content_requested && !read_attempted);
}

/* Refresh post-close timestamps without replacing the original creation ID. */
static bool refresh_created(const struct ancestor_guard *g, const wchar_t *name,
                            struct metadata *created)
{
    struct metadata current;
    struct identity p;
    HANDLE h = metadata_only(name);
    bool ok;
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = both_metadata(h, g, &current, &p) && same_identity(created, &current) &&
         eligible(&current) && acceptable(&p, false);
    if (!CloseHandle(h)) ok = false;
    if (ok) *created = current;
    return ok;
}

static bool guarded_content(const struct ancestor_guard *g)
{
    static const wchar_t alias[] = L"native-reader-alias.bin";
    static const wchar_t short_name[] = L"native-reader-short.bin";
    struct metadata created, wrong, short_meta;
    struct identity p;
    unsigned char expected[FIXTURE_BYTES];
    DWORD written = 0;
    bool ok;
    HANDLE h;
    if (!guard_valid(g) || !fixed_fixture_bytes(expected)) return false;
    h = CreateFileW(fixture_name, GENERIC_WRITE | FILE_READ_ATTRIBUTES, 0, NULL, CREATE_NEW,
                    FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = both_metadata(h, g, &created, &p) && acceptable(&p, false) &&
         WriteFile(h, expected, FIXTURE_BYTES, &written, NULL) && written == FIXTURE_BYTES &&
         FlushFileBuffers(h) && both_metadata(h, g, &created, &p) && eligible(&created) &&
         acceptable(&p, false);
    if (!CloseHandle(h)) ok = false;
    if (!ok || !refresh_created(g, fixture_name, &created)) return false;
    wrong = created; wrong.index[15] ^= 1u;
    if (!guarded_read(g, fixture_name, &wrong, expected, DENY_ID)) return false;
    if (!CreateHardLinkW(alias, fixture_name, NULL)) return false;
    ok = guarded_read(g, fixture_name, &created, expected, DENY_LINK) &&
         guarded_read(g, alias, &created, expected, DENY_LINK);
    if (!DeleteFileW(alias)) ok = false;
    if (!ok || !refresh_created(g, fixture_name, &created)) return false;
    h = CreateFileW(short_name, GENERIC_WRITE | FILE_READ_ATTRIBUTES, 0, NULL, CREATE_NEW,
                    FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = WriteFile(h, expected, 1u, &written, NULL) && written == 1u &&
         FlushFileBuffers(h) && both_metadata(h, g, &short_meta, &p) &&
         short_meta.size == 1u && acceptable(&p, false);
    if (!CloseHandle(h)) ok = false;
    if (ok) ok = guarded_read(g, short_name, &short_meta, expected, DENY_SIZE);
    if (!DeleteFileW(short_name)) ok = false;
    return ok && guarded_read(g, fixture_name, &created, expected, ALLOW_READ);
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
