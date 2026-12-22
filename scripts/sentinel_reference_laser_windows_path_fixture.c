/* Hosted-only synthetic path/identity rehearsal; no owner entry point.
 * Fixed empty CREATE_NEW files in disposable CI cwd; no byte reads.
 * Ancestor handles are retained without delete sharing. This is not a
 * handle-relative traversal, physical residency or no-egress proof.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0602
#endif
#include <windows.h>
#endif

#define LIMIT 260u
#define DEPTH 16u
#define DIR UINT32_C(0x10)
#define BLOCKED UINT32_C(0x441400)
struct identity { uint64_t volume; unsigned char id[16]; uint32_t attrs, links, tag; };

static bool acceptable(const struct identity *i, bool directory)
{
    const unsigned char zero[16] = {0};
    return !(i->attrs & BLOCKED) && i->tag == 0u &&
           ((i->attrs & DIR) != 0u) == directory &&
           (directory || i->links == 1u) && memcmp(i->id, zero, 16u) != 0;
}
static bool same(const struct identity *a, const struct identity *b)
{
    return a->volume == b->volume && memcmp(a->id, b->id, 16u) == 0;
}

/* Fixed drive-letter grammar, excludes UNC/device/ADS, ambiguous components,
 * alternate separators and unbounded depth. Not a general Windows parser. */
static bool path_shape(const wchar_t *s, size_t *depth)
{
    size_t n = wcslen(s), start = 3u, j, count = 0u;
    if (n < 3u || n >= LIMIT || s[1] != L':' || s[2] != L'\\' ||
        !((s[0] >= L'A' && s[0] <= L'Z') || (s[0] >= L'a' && s[0] <= L'z'))) return false;
    if (n == 3u) { *depth = 0u; return true; }
    for (j = start; j <= n; ++j) {
        wchar_t c = s[j];
        if (c == L'\\' || c == L'\0') {
            if (j == start || s[j-1u] == L'.' || s[j-1u] == L' ' || ++count > DEPTH) return false;
            start = j + 1u;
        } else if (c < 32 || wcschr(L"/:*?\"<>|", c)) return false;
    }
    *depth = count;
    return true;
}

static bool metadata_fixture(void)
{
    struct identity good = {7u, {4u}, 0x80u, 1u, 0u}, bad = good;
    const uint32_t blocked[] = {0x400u, 0x1000u, 0x40000u, 0x400000u};
    const wchar_t *bad_paths[] = {L"relative", L"\\\\server\\share", L"\\\\?\\C:\\a", L"C:a",
        L"C:\\a\\..\\b", L"C:\\a\\.\\b", L"C:\\a ", L"C:\\a.", L"C:\\a:b",
        L"C:\\a/b", L"C:\\a\\\\b", L"C:\\a\\", L"C:\\a*", L"C:\\1\\2\\3\\4\\5\\6\\7\\8\\9\\a\\b\\c\\d\\e\\f\\g\\h"};
    size_t i, depth = 99u;
    if (!path_shape(L"C:\\", &depth) || depth != 0u ||
        !path_shape(L"C:\\fixed dir\\fixture", &depth) || depth != 2u ||
        !acceptable(&good, false) || !same(&good, &good)) return false;
    for (i = 0u; i < sizeof bad_paths / sizeof bad_paths[0]; ++i)
        if (path_shape(bad_paths[i], &depth)) return false;
    for (i = 0u; i < sizeof blocked / sizeof blocked[0]; ++i) {
        bad = good; bad.attrs |= blocked[i];
        if (acceptable(&bad, false)) return false;
        bad.attrs |= DIR;
        if (acceptable(&bad, true)) return false;
    }
    bad = good; bad.tag = 1u; if (acceptable(&bad, false)) return false;
    bad = good; bad.links = 2u; if (acceptable(&bad, false)) return false;
    bad = good; bad.attrs |= DIR; if (acceptable(&bad, false) || !acceptable(&bad, true)) return false;
    bad = good; memset(bad.id, 0, sizeof bad.id); if (acceptable(&bad, false)) return false;
    bad = good; bad.id[15] ^= 1u; if (same(&good, &bad)) return false;
    bad = good; bad.volume++; if (same(&good, &bad)) return false;
    return true;
}

#ifdef _WIN32
static bool observe(HANDLE h, struct identity *i)
{
    BY_HANDLE_FILE_INFORMATION basic;
    FILE_ID_INFO id;
    FILE_ATTRIBUTE_TAG_INFO tag;
    if (GetFileType(h) != FILE_TYPE_DISK || !GetFileInformationByHandle(h, &basic) ||
        !GetFileInformationByHandleEx(h, FileIdInfo, &id, (DWORD)sizeof id) ||
        !GetFileInformationByHandleEx(h, FileAttributeTagInfo, &tag, (DWORD)sizeof tag) ||
        basic.dwFileAttributes != tag.FileAttributes) return false;
    i->volume = id.VolumeSerialNumber;
    memcpy(i->id, id.FileId.Identifier, sizeof i->id);
    i->attrs = tag.FileAttributes; i->tag = tag.ReparseTag; i->links = basic.nNumberOfLinks;
    return true;
}
static HANDLE open_metadata(const wchar_t *name, bool directory, DWORD creation)
{
    return CreateFileW(name, FILE_READ_ATTRIBUTES | (creation == CREATE_NEW ? GENERIC_WRITE : 0u),
                       FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                       creation, FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OPEN_NO_RECALL |
                       (directory ? FILE_FLAG_BACKUP_SEMANTICS : FILE_ATTRIBUTE_NORMAL), NULL);
}
static bool file_observation(const wchar_t *name, DWORD creation, struct identity *i)
{
    HANDLE h = open_metadata(name, false, creation);
    bool ok;
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = observe(h, i);
    return CloseHandle(h) && ok;
}
struct ancestor_guard {
    HANDLE dirs[DEPTH + 1u];
    struct identity ids[DEPTH + 1u];
    size_t count;
};

/* Caller must close even a partially acquired chain. */
static bool guard_open(struct ancestor_guard *g)
{
    wchar_t cwd[LIMIT], prefix[LIMIT], root[4];
    DWORD n = GetCurrentDirectoryW(LIMIT, cwd);
    size_t depth = 0u, j;
    if (g->count != 0u || n < 4u || n >= LIMIT || !path_shape(cwd, &depth) || !depth) return false;
    memcpy(root, cwd, 3u * sizeof(wchar_t)); root[3] = L'\0';
    if (GetDriveTypeW(root) != DRIVE_FIXED) return false;
    /* Open root then each complete prefix. No descendant after refusal. */
    for (j = 3u; j <= (size_t)n; ++j) {
        if (j != 3u && cwd[j] != L'\\' && cwd[j] != L'\0') continue;
        if (g->count >= DEPTH + 1u) return false;
        memcpy(prefix, cwd, j * sizeof(wchar_t)); prefix[j] = L'\0';
        g->dirs[g->count] = open_metadata(prefix, true, OPEN_EXISTING);
        if (g->dirs[g->count] == INVALID_HANDLE_VALUE) return false;
        ++g->count;
        if (!observe(g->dirs[g->count-1u], &g->ids[g->count-1u]) ||
            !acceptable(&g->ids[g->count-1u], true) ||
            (g->count > 1u && g->ids[g->count-1u].volume != g->ids[0].volume)) return false;
    }
    return g->count == depth + 1u;
}
static bool guard_valid(const struct ancestor_guard *g)
{
    struct identity check;
    size_t j;
    if (g->count < 2u || g->count > DEPTH + 1u) return false;
    for (j = 0u; j < g->count; ++j)
        if (!observe(g->dirs[j], &check) || !acceptable(&check, true) ||
            !same(&g->ids[j], &check) || check.attrs != g->ids[j].attrs) return false;
    return true;
}
static bool guard_close(struct ancestor_guard *g)
{
    bool ok = true;
    while (g->count) if (!CloseHandle(g->dirs[--g->count])) ok = false;
    return ok;
}
static bool windows_fixture(void)
{
    struct ancestor_guard guard = {0};
    struct identity a, b, reopened, alias, check;
    bool ok = false;
    if (!guard_open(&guard) || !guard_valid(&guard)) goto cleanup;
    if (!file_observation(L"path-fixture-a.bin", CREATE_NEW, &a) || !acceptable(&a, false) ||
        !file_observation(L"path-fixture-b.bin", CREATE_NEW, &b) || !acceptable(&b, false) ||
        same(&a, &b) || a.volume != guard.ids[0].volume || b.volume != guard.ids[0].volume ||
        !file_observation(L"path-fixture-a.bin", OPEN_EXISTING, &reopened) ||
        !acceptable(&reopened, false) || !same(&a, &reopened)) goto cleanup;
    /* Actual same-volume hard-link refusal, metadata only, before any read. */
    if (!CreateHardLinkW(L"path-fixture-alias.bin", L"path-fixture-a.bin", NULL) ||
        !file_observation(L"path-fixture-alias.bin", OPEN_EXISTING, &alias) ||
        !same(&a, &alias) || alias.links != 2u || acceptable(&alias, false) ||
        !file_observation(L"path-fixture-a.bin", OPEN_EXISTING, &check) ||
        !same(&a, &check) || check.links != 2u || acceptable(&check, false)) goto cleanup;
    ok = guard_valid(&guard);
cleanup:
    if (!guard_close(&guard)) ok = false;
    return ok;
}
#endif

static int receipt(const char *reason, bool metadata, bool handles, int code)
{
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\",\"metadata_fixture_passed\":%s,"
           "\"windows_path_fixture_passed\":%s,\"owner_entrypoint\":false,\"private_files_read\":0,"
           "\"fixture_bytes_read\":0,\"network_requests\":0,\"physical_residency_verified\":false,"
           "\"actual_network_isolation_verified\":false,\"actual_runtime_provenance_verified\":false,"
           "\"native_binding_authorized\":false,\"census_authorized\":false,\"listing_authorized\":false,"
           "\"download_authorized\":false}\n", reason, metadata ? "true" : "false", handles ? "true" : "false");
    return code;
}
int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--plan") == 0) return receipt("path_plan_only", false, false, 0);
    if (argc == 2 && strcmp(argv[1], "--fixture") == 0) {
        if (!metadata_fixture()) return receipt("path_metadata_failed", false, false, 2);
#ifdef _WIN32
        if (!windows_fixture()) return receipt("path_windows_failed", true, false, 2);
        return receipt("path_windows_complete", true, true, 0);
#else
        return receipt("path_metadata_complete", true, false, 0);
#endif
    }
    return receipt("path_owner_held", false, false, 2);
}
