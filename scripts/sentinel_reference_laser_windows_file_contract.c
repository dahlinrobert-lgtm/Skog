/*
 * Portable native rehearsal, NOT an owner executable or a Windows reader.
 * Only fixed in-memory fixtures; no file, network, registry, trust-store,
 * process launch, dynamic library lookup, or environment access.
 * The CLI intentionally has no owner entry point.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define ROLE_COUNT 7u
#define MAX_FILE (UINT64_C(32) * 1024u * 1024u)
#define MAX_TOTAL (UINT64_C(96) * 1024u * 1024u)

struct observation {
    unsigned role;
    uint64_t size;
    bool pe_x64;
    bool dll;
};

static uint16_t le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t le32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

/* Conservative prefix parser, not a PE loader, authenticator or full parser. */
static bool prefix_ok(const unsigned char *p, size_t n, bool dll)
{
    uint32_t offset;
    uint16_t optional_size, flags;
    if (p == NULL || n < 256u || n > 4096u ||
        p[0] != 'M' || p[1] != 'Z') {
        return false;
    }
    offset = le32(p + 60u);
    if (offset < 64u || offset > n - 26u) {
        return false;
    }
    p += offset;
    optional_size = le16(p + 20u);
    flags = le16(p + 22u);
    return le32(p) == UINT32_C(0x4550) &&
           le16(p + 4u) == UINT16_C(0x8664) &&
           optional_size >= 112u && optional_size <= n - offset - 24u &&
           le16(p + 24u) == UINT16_C(0x20b) &&
           (flags & UINT16_C(0x0002)) != 0u &&
           ((flags & UINT16_C(0x2000)) != 0u) == dll;
}

/* Order and roles: python.exe, python312.dll, _ssl.pyd, _ctypes.pyd,
 * libcrypto-3.dll, libssl-3.dll, system Crypt32.dll. No path is accepted. */
static bool batch_ok(const struct observation *rows, size_t count)
{
    uint64_t total = 0u;
    size_t i;
    if (rows == NULL || count != ROLE_COUNT) {
        return false;
    }
    for (i = 0u; i < count; ++i) {
        const struct observation *row = &rows[i];
        if (row->role != i || row->size < 256u || row->size > MAX_FILE ||
            row->size > MAX_TOTAL - total || !row->pe_x64 ||
            row->dll != (i != 0u)) {
            return false;
        }
        total += row->size;
    }
    return true;
}

static void make_header(unsigned char *p, bool dll)
{
    memset(p, 0, 4096u);
    p[0] = 'M'; p[1] = 'Z'; p[60] = 64u;
    p[64] = 'P'; p[65] = 'E'; p[68] = 0x64u; p[69] = 0x86u;
    p[84] = 240u; p[86] = 2u; p[87] = dll ? 0x20u : 0u;
    p[88] = 0x0bu; p[89] = 2u;
}

static bool fixture(void)
{
    static const size_t offsets[] = {0u, 60u, 64u, 68u, 84u, 86u, 88u};
    unsigned char p[4096];
    struct observation rows[ROLE_COUNT];
    struct observation bad[ROLE_COUNT];
    size_t i;

    make_header(p, false);
    if (!prefix_ok(p, sizeof p, false) || prefix_ok(p, sizeof p, true)) {
        return false;
    }
    make_header(p, true);
    if (!prefix_ok(p, sizeof p, true)) {
        return false;
    }
    for (i = 0u; i < sizeof offsets / sizeof offsets[0]; ++i) {
        make_header(p, true);
        p[offsets[i]] = 0u;
        if (prefix_ok(p, sizeof p, true)) {
            return false;
        }
    }
    make_header(p, true);
    p[60] = 0xffu; p[61] = 0xffu; p[62] = 0xffu; p[63] = 0xffu;
    if (prefix_ok(p, sizeof p, true) || prefix_ok(p, 255u, true) ||
        prefix_ok(NULL, 4096u, true)) {
        return false;
    }
    for (i = 0u; i < ROLE_COUNT; ++i) {
        rows[i] = (struct observation){(unsigned)i, 256u, true, i != 0u};
    }
    if (!batch_ok(rows, ROLE_COUNT) || batch_ok(rows, ROLE_COUNT - 1u) ||
        batch_ok(NULL, ROLE_COUNT)) {
        return false;
    }
    memcpy(bad, rows, sizeof rows);
    bad[1].role = 0u;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    memcpy(bad, rows, sizeof rows);
    bad[1].size = MAX_FILE + 1u;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    memcpy(bad, rows, sizeof rows);
    bad[1].size = 255u;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    memcpy(bad, rows, sizeof rows);
    bad[1].pe_x64 = false;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    memcpy(bad, rows, sizeof rows);
    bad[1].dll = false;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    memcpy(bad, rows, sizeof rows);
    bad[0].size = MAX_FILE;
    bad[1].size = MAX_FILE;
    bad[2].size = MAX_FILE;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    /* Exactly 96 MiB of declared sizes, and one byte over. */
    bad[2].size -= 4u * 256u;
    if (!batch_ok(bad, ROLE_COUNT)) return false;
    ++bad[2].size;
    if (batch_ok(bad, ROLE_COUNT)) return false;
    return true;
}

static int receipt(const char *reason, bool tested, int code)
{
    /* Only constants: no argv, paths, observations or private data echoed. */
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"synthetic_fixture_passed\":%s,"
           "\"owner_entrypoint\":false,\"private_files_read\":0,"
           "\"network_requests\":0,\"certificate_store_accessed\":false,"
           "\"python_executed\":false,\"actual_runtime_provenance_verified\":false,"
           "\"actual_network_isolation_verified\":false,"
           "\"native_binding_authorized\":false,\"census_authorized\":false,"
           "\"listing_authorized\":false,\"download_authorized\":false}\n",
           reason, tested ? "true" : "false");
    return code;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--plan") == 0) {
        return receipt("native_file_contract_plan_only", false, 0);
    }
    if (argc == 2 && strcmp(argv[1], "--fixture") == 0) {
        if (fixture()) {
            return receipt("native_file_contract_fixture_complete", true, 0);
        }
        return receipt("native_file_contract_fixture_failed", false, 2);
    }
    return receipt("native_file_contract_owner_held", false, 2);
}
