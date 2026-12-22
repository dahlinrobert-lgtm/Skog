/*
 * Hosted-only synthetic Win32 read handle rehearsal; no owner entry point.
 * Only a CREATE_NEW file of fixed artificial bytes in a disposable CI cwd.
 * Parent owns directory cleanup. Never use as a reader of installed files.
 */
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0602
#endif
#include <windows.h>
#endif

#define FIXTURE_BYTES 4096u
#define BLOCKED_ATTRIBUTES UINT32_C(0x441410)

struct metadata {
    uint64_t size;
    uint32_t attributes;
    uint32_t links;
    uint64_t volume;
    unsigned char index[16];
    uint64_t write_time;
};

static bool eligible(const struct metadata *m)
{
    static const unsigned char zero[16] = {0};
    return m->size == FIXTURE_BYTES && m->links == 1u &&
           !(m->attributes & BLOCKED_ATTRIBUTES) && memcmp(m->index, zero, 16u) != 0;
}

static bool same_identity(const struct metadata *a, const struct metadata *b)
{
    return a->volume == b->volume && memcmp(a->index, b->index, 16u) == 0;
}

static bool stable(const struct metadata *a, const struct metadata *b)
{
    return eligible(a) && eligible(b) && same_identity(a, b) &&
           a->attributes == b->attributes && a->write_time == b->write_time;
}

static bool metadata_fixture(void)
{
    const struct metadata good = {FIXTURE_BYTES, 0x80u, 1u, 7u, {9u}, 11u};
    struct metadata bad = good;
    static const uint32_t attrs[] = {0x10u, 0x400u, 0x1000u, 0x40000u, 0x400000u};
    size_t i;
    if (!stable(&good, &good)) return false;
    for (i = 0u; i < sizeof attrs / sizeof attrs[0]; ++i) {
        bad = good; bad.attributes |= attrs[i];
        if (eligible(&bad) || stable(&good, &bad)) return false;
    }
    bad = good; bad.size--;
    if (eligible(&bad)) return false;
    bad = good; bad.size++;
    if (eligible(&bad)) return false;
    bad = good; bad.links++;
    if (eligible(&bad)) return false;
    bad = good; memset(bad.index, 0, sizeof bad.index);
    if (eligible(&bad)) return false;
    bad = good; bad.index[15]++;
    if (stable(&good, &bad)) return false;
    bad = good; bad.volume++;
    if (stable(&good, &bad)) return false;
    bad = good; bad.write_time++;
    if (stable(&good, &bad)) return false;
    bad = good; bad.attributes ^= 1u;
    if (stable(&good, &bad)) return false;
    return true;
}

#ifdef _WIN32
static const wchar_t fixture_name[] = L"native-reader-fixture.bin";

static uint64_t join_words(DWORD high, DWORD low)
{
    return ((uint64_t)high << 32) | (uint64_t)low;
}

static bool observe(HANDLE h, struct metadata *m)
{
    BY_HANDLE_FILE_INFORMATION info;
    FILE_ID_INFO id;
    FILE_ATTRIBUTE_TAG_INFO tag;
    if (GetFileType(h) != FILE_TYPE_DISK || !GetFileInformationByHandle(h, &info) ||
        !GetFileInformationByHandleEx(h, FileIdInfo, &id, (DWORD)sizeof id) ||
        !GetFileInformationByHandleEx(h, FileAttributeTagInfo, &tag, (DWORD)sizeof tag) ||
        tag.ReparseTag != 0u || tag.FileAttributes != info.dwFileAttributes) {
        return false;
    }
    m->size = join_words(info.nFileSizeHigh, info.nFileSizeLow);
    m->attributes = info.dwFileAttributes;
    m->links = info.nNumberOfLinks;
    m->volume = id.VolumeSerialNumber;
    memcpy(m->index, id.FileId.Identifier, sizeof m->index);
    m->write_time = join_words(info.ftLastWriteTime.dwHighDateTime,
                               info.ftLastWriteTime.dwLowDateTime);
    return true;
}

/* Cwd is a fresh disposable parent-owned fixture directory. This shallow
 * drive check is not ancestor/path provenance or physical residency proof. */
#ifndef SKOGSSIKT_PATH_READER_COMPOSITION
static bool fixed_drive_cwd(void)
{
    wchar_t cwd[261], root[4];
    DWORD count = GetCurrentDirectoryW((DWORD)(sizeof cwd / sizeof cwd[0]), cwd);
    if (count < 3u || count >= sizeof cwd / sizeof cwd[0] ||
        cwd[1] != L':' || cwd[2] != L'\\' ||
        !((cwd[0] >= L'A' && cwd[0] <= L'Z') ||
          (cwd[0] >= L'a' && cwd[0] <= L'z'))) return false;
    root[0] = cwd[0]; root[1] = L':'; root[2] = L'\\'; root[3] = L'\0';
    return GetDriveTypeW(root) == DRIVE_FIXED;
}
#endif

enum rejection { REJECT_NONE, REJECT_IDENTITY, REJECT_LINK, REJECT_SIZE };

/* No content-access request until attribute-only identity and size checks pass.
 * The name is selected internally from fixed owned fixture names. */
static bool read_fixture(const wchar_t *name, const struct metadata *created,
                         const unsigned char *expected, bool *content_opened,
                         bool *read_attempted, enum rejection *rejected)
{
    unsigned char received[FIXTURE_BYTES];
    struct metadata selected, before, after, final_meta;
    DWORD got = 0;
    bool ok = false;
    HANDLE h = INVALID_HANDLE_VALUE;
    HANDLE metadata = CreateFileW(name, FILE_READ_ATTRIBUTES, FILE_SHARE_READ, NULL,
                                 OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT |
                                 FILE_FLAG_OPEN_NO_RECALL, NULL);
    *content_opened = false;
    *read_attempted = false;
    *rejected = REJECT_NONE;
    if (metadata == INVALID_HANDLE_VALUE) return false;
    if (!observe(metadata, &selected)) goto cleanup;
    if (!same_identity(created, &selected)) {
        *rejected = REJECT_IDENTITY;
        goto cleanup;
    }
    if (selected.links != 1u) { *rejected = REJECT_LINK; goto cleanup; }
    if (selected.size != FIXTURE_BYTES) { *rejected = REJECT_SIZE; goto cleanup; }
    if (!stable(created, &selected)) goto cleanup;
    *content_opened = true;
    h = CreateFileW(name, GENERIC_READ, FILE_SHARE_READ, NULL,
                    OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT |
                    FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE || !observe(h, &before) || !stable(&selected, &before))
        goto cleanup;
    *read_attempted = true;
    if (ReadFile(h, received, FIXTURE_BYTES, &got, NULL) &&
        got == FIXTURE_BYTES && memcmp(received, expected, FIXTURE_BYTES) == 0 &&
        observe(h, &after) && stable(&before, &after) &&
        observe(metadata, &final_meta) && stable(&selected, &final_meta)) ok = true;
cleanup:
    if (h != INVALID_HANDLE_VALUE && !CloseHandle(h)) ok = false;
    if (!CloseHandle(metadata)) {
        *rejected = REJECT_NONE;
        ok = false;
    }
    return ok;
}

static bool reader_body(
#ifdef SKOGSSIKT_PATH_READER_COMPOSITION
    const struct path_scope *scope
#else
    void
#endif
)
{
    unsigned char expected[FIXTURE_BYTES];
    struct metadata created, wrong_identity;
    HANDLE h;
    DWORD written = 0;
    bool ok, content_opened, read_attempted;
    enum rejection rejected;
    size_t i;
    for (i = 0u; i < sizeof expected; ++i) expected[i] = (unsigned char)(i ^ 0x5au);
    h = CreateFileW(fixture_name, GENERIC_WRITE | FILE_READ_ATTRIBUTES, 0, NULL, CREATE_NEW,
                    FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT |
                    FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = WriteFile(h, expected, FIXTURE_BYTES, &written, NULL) &&
         written == FIXTURE_BYTES && FlushFileBuffers(h) &&
         observe(h, &created) && eligible(&created);
    if (!CloseHandle(h)) ok = false;
    if (!ok) return false;
    /* Windows last-write time can settle when the producer closes. Reopen
     * attributes only and bind the post-close baseline to the creation ID. */
    h = CreateFileW(fixture_name, FILE_READ_ATTRIBUTES, FILE_SHARE_READ, NULL,
                    OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT |
                    FILE_FLAG_OPEN_NO_RECALL, NULL);
    if (h == INVALID_HANDLE_VALUE) return false;
    ok = observe(h, &wrong_identity) && eligible(&wrong_identity) &&
         same_identity(&created, &wrong_identity);
    if (!CloseHandle(h) || !ok) return false;
    created = wrong_identity;
#ifdef SKOGSSIKT_PATH_READER_COMPOSITION
    if (created.volume != scope->ids[0].volume || !path_scope_recheck(scope)) return false;
#endif
    wrong_identity = created;
    wrong_identity.index[15] ^= 1u;
    if (read_fixture(fixture_name, &wrong_identity, expected, &content_opened,
                     &read_attempted, &rejected) ||
        content_opened || read_attempted || rejected != REJECT_IDENTITY) return false;
#ifdef SKOGSSIKT_PATH_READER_COMPOSITION
    {
        const wchar_t alias[] = L"native-reader-fixture-alias.bin";
        struct identity original_link, alias_link;
        bool linked_ok;
        if (!CreateHardLinkW(alias, fixture_name, NULL)) return false;
        /* Independent metadata confirmation that both names really are linked. */
        linked_ok = file_observation(fixture_name, OPEN_EXISTING, &original_link) &&
                    file_observation(alias, OPEN_EXISTING, &alias_link) &&
                    original_link.links == 2u && alias_link.links == 2u &&
                    same(&original_link, &alias_link) &&
                    original_link.volume == created.volume &&
                    memcmp(original_link.id, created.index, 16u) == 0;
        if (linked_ok)
            linked_ok = !read_fixture(fixture_name, &created, expected, &content_opened,
                                      &read_attempted, &rejected) &&
                        !content_opened && !read_attempted && rejected == REJECT_LINK &&
                        !read_fixture(alias, &created, expected, &content_opened,
                                      &read_attempted, &rejected) &&
                        !content_opened && !read_attempted && rejected == REJECT_LINK;
        if (!DeleteFileW(alias) || !linked_ok || !path_scope_recheck(scope)) return false;
        /* Link deletion can change metadata; independently re-observe the
         * exact initial identity and eligible size before the positive read. */
        h = CreateFileW(fixture_name, FILE_READ_ATTRIBUTES, FILE_SHARE_READ, NULL,
                        OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT |
                        FILE_FLAG_OPEN_NO_RECALL, NULL);
        if (h == INVALID_HANDLE_VALUE) return false;
        ok = observe(h, &wrong_identity) && eligible(&wrong_identity) &&
             same_identity(&created, &wrong_identity);
        if (!CloseHandle(h) || !ok) return false;
        created = wrong_identity;
    }
    {
        const wchar_t short_name[] = L"native-reader-fixture-short.bin";
        struct metadata short_meta;
        bool short_ok;
        h = CreateFileW(short_name, GENERIC_WRITE | FILE_READ_ATTRIBUTES, 0, NULL,
                        CREATE_NEW, FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OPEN_REPARSE_POINT |
                        FILE_FLAG_OPEN_NO_RECALL, NULL);
        if (h == INVALID_HANDLE_VALUE) return false;
        short_ok = WriteFile(h, expected, 1u, &written, NULL) && written == 1u &&
                   FlushFileBuffers(h) && observe(h, &short_meta) && short_meta.size == 1u &&
                   short_meta.volume == scope->ids[0].volume && short_meta.links == 1u;
        if (!CloseHandle(h)) short_ok = false;
        if (short_ok)
            short_ok = !read_fixture(short_name, &short_meta, expected, &content_opened,
                                     &read_attempted, &rejected) &&
                       !content_opened && !read_attempted && rejected == REJECT_SIZE;
        if (!DeleteFileW(short_name) || !short_ok || !path_scope_recheck(scope)) return false;
    }
#endif
    return read_fixture(fixture_name, &created, expected, &content_opened,
                        &read_attempted, &rejected) &&
           content_opened && read_attempted && rejected == REJECT_NONE;
}

static bool windows_fixture(void)
{
#ifdef SKOGSSIKT_PATH_READER_COMPOSITION
    struct path_scope scope = {0};
    bool ok = path_scope_open(&scope) && path_scope_recheck(&scope) &&
              reader_body(&scope) && path_scope_recheck(&scope);
    return path_scope_close(&scope) && ok;
#else
    return fixed_drive_cwd() && reader_body();
#endif
}
#endif

static int receipt(const char *reason, bool metadata_pass, bool handle_pass, int code)
{
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"metadata_fixture_passed\":%s,\"windows_handle_fixture_passed\":%s,"
           "\"owner_entrypoint\":false,\"private_files_read\":0,"
           "\"network_requests\":0,\"native_binding_authorized\":false,"
           "\"actual_runtime_provenance_verified\":false,"
           "\"actual_network_isolation_verified\":false,"
           "\"certificate_store_accessed\":false,\"census_authorized\":false,"
           "\"listing_authorized\":false,\"download_authorized\":false}\n",
           reason, metadata_pass ? "true" : "false", handle_pass ? "true" : "false");
    return code;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--plan") == 0)
        return receipt("reader_plan_only", false, false, 0);
    if (argc == 2 && strcmp(argv[1], "--fixture") == 0) {
        if (!metadata_fixture()) return receipt("reader_metadata_failed", false, false, 2);
#ifdef _WIN32
        if (!windows_fixture()) return receipt("reader_handle_failed", true, false, 2);
        return receipt("reader_windows_fixture_complete", true, true, 0);
#else
        return receipt("reader_metadata_fixture_complete", true, false, 0);
#endif
    }
    return receipt("reader_owner_held", false, false, 2);
}
