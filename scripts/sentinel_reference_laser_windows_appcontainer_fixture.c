/*
 * Hosted synthetic AppContainer capability rehearsal. The system whoami.exe
 * witness stays suspended; a separate opt-in fixture may resume only this
 * executable's fixed exit or IPv4-loopback child after full token/job checks.
 * No ACL/firewall/loopback policy changes, external addresses, DNS, payload,
 * owner paths, or provider operations.
 * A uniquely named disposable profile is deleted only if this invocation
 * created it. This is not a network-isolation or production authorization.
 */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

struct details {
    const char *reason;
    const char *stage;
    unsigned long status;
};

static struct details detail(const char *reason, const char *stage, unsigned long status)
{
    struct details d = {reason, stage, status};
    return d;
}


#define PROFILE_PATH_MAX 512u
#define CHILD_ENV_CAP 528u

/* A single explicit LOCALAPPDATA entry for the owned profile only.
 * Syntax is checked before use; this is not physical-path provenance. */
static bool build_child_environment(const wchar_t *path, wchar_t env[CHILD_ENV_CAP])
{
    static const wchar_t key[] = L"LOCALAPPDATA=";
    size_t i, n = 0, start = 3u, key_len = sizeof key / sizeof key[0] - 1u;
    memset(env, 0, CHILD_ENV_CAP * sizeof *env);
    if (!path) return false;
    while (n <= PROFILE_PATH_MAX && path[n]) ++n;
    if (n < 4u || n > PROFILE_PATH_MAX ||
        !((path[0] >= L'A' && path[0] <= L'Z') || (path[0] >= L'a' && path[0] <= L'z')) ||
        path[1] != L':' || path[2] != L'\\') return false;
    for (i = 3u; i <= n; ++i) {
        const wchar_t ch = path[i];
        if (!ch || ch == L'\\') {
            if (i == start || path[i - 1u] == L'.' || path[i - 1u] == L' ') return false;
            start = i + 1u;
        } else if (ch < 32 || ch == 127 || wcschr(L"/<>:\"|?*%=", ch)) {
            return false;
        }
    }
    if (key_len + n + 2u > CHILD_ENV_CAP) return false;
    wmemcpy(env, key, key_len);
    wmemcpy(env + key_len, path, n);
    return true;
}

static bool environment_fixture(void)
{
    static const wchar_t expected[] = L"LOCALAPPDATA=C:\\Fixture\\Packages\\Test\\AC\0";
    static const wchar_t *const bad[] = {
        NULL, L"", L"C:relative", L"\\\\host\\share", L"\\\\?\\C:\\Fixture",
        L"C:\\Fixture\\..\\AC", L"C:/Fixture", L"C:\\Fixture\\",
        L"C:\\Fixture\\%VAR%", L"C:\\Fixture\\bad\nname", L"C:\\Fixture.\\AC",
        L"C:\\Fixture\\\\AC", L"C:\\Fixture=extra"
    };
    wchar_t env[CHILD_ENV_CAP], large[PROFILE_PATH_MAX + 2u];
    size_t i;
    if (!build_child_environment(L"C:\\Fixture\\Packages\\Test\\AC", env) ||
        wmemcmp(env, expected, sizeof expected / sizeof expected[0])) return false;
    for (i = sizeof expected / sizeof expected[0]; i < CHILD_ENV_CAP; ++i)
        if (env[i]) return false;
    for (i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        if (build_child_environment(bad[i], env) || env[0] != L'\0') return false;
    }
    wmemset(large, L'x', PROFILE_PATH_MAX + 1u);
    large[0] = L'C'; large[1] = L':'; large[2] = L'\\';
    large[PROFILE_PATH_MAX + 1u] = L'\0';
    if (build_child_environment(large, env) || env[0] != L'\0') return false;
    large[PROFILE_PATH_MAX] = L'\0';
    if (!build_child_environment(large, env) || env[CHILD_ENV_CAP - 1u] != L'\0') return false;
    return true;
}

/* Only a decimal TCP port; no address or host input is accepted. */
static unsigned parse_port(const char *text)
{
    size_t i;
    unsigned value = 0u;
    if (!text || text[0] < '1' || text[0] > '9') return 0u;
    for (i = 0; text[i]; ++i) {
        if (i == 5u || text[i] < '0' || text[i] > '9') return 0u;
        value = value * 10u + (unsigned)(text[i] - '0');
    }
    return value <= 65535u ? value : 0u;
}

static bool port_fixture(void)
{
    return parse_port("1") == 1u && parse_port("65535") == 65535u &&
           parse_port(NULL) == 0u && parse_port("") == 0u &&
           parse_port("0") == 0u && parse_port("01") == 0u &&
           parse_port("65536") == 0u && parse_port("123456") == 0u &&
           parse_port("-1") == 0u && parse_port("1 ") == 0u &&
           parse_port("127.0.0.1") == 0u;
}

/* Classify only the immediate socket() error. Numeric values are public
 * Winsock constants checked against Windows headers below. Never expose the
 * raw error, infer a policy source, or treat socket denial as connect denial. */
static unsigned socket_failure_exit(int error)
{
    switch (error) {
    case 10013: return 79; /* WSAEACCES */
    case 10050: return 80; /* WSAENETDOWN */
    case 10047: case 10043: case 10044: case 10041: return 81;
    case 10024: case 10055: return 82;
    case 10093: return 83; /* WSANOTINITIALISED */
    case 10036: return 84; /* WSAEINPROGRESS */
    case 10022: return 85; /* WSAEINVAL */
    case 10104: case 10105: case 10106: return 86;
    default: return 70; /* unknown remains unconfirmed */
    }
}

/* Fixed child exit vocabulary; no raw Winsock error or endpoint is retained.
 * Only explicit connect permission denial is a positive denial witness. */
static struct details loopback_exit_details(unsigned long code)
{
    switch (code) {
    case 64: return detail("loopback_permission_denied_observed", "loopback_result", 0);
    case 65: return detail("loopback_connection_observed", "loopback_result", 0);
    case 66: return detail("loopback_probe_unconfirmed", "connect_immediate", code);
    case 68: return detail("loopback_probe_unconfirmed", "winsock_startup", code);
    case 69: return detail("loopback_probe_unconfirmed", "winsock_version", code);
    case 70: return detail("loopback_probe_unconfirmed", "socket_create", code);
    case 71: return detail("loopback_probe_unconfirmed", "socket_nonblocking", code);
    case 72: return detail("loopback_probe_unconfirmed", "connect_wait_timeout", code);
    case 73: return detail("loopback_probe_unconfirmed", "connect_wait_error", code);
    case 74: return detail("loopback_probe_unconfirmed", "connect_error_query", code);
    case 75: return detail("loopback_probe_unconfirmed", "connect_readiness", code);
    case 76: return detail("loopback_probe_unconfirmed", "connect_refused", code);
    case 77: return detail("loopback_probe_unconfirmed", "connect_timed_out", code);
    case 78: return detail("loopback_probe_unconfirmed", "connect_deferred", code);
    case 79: return detail("loopback_probe_unconfirmed", "socket_access_denied", code);
    case 80: return detail("loopback_probe_unconfirmed", "socket_network_down", code);
    case 81: return detail("loopback_probe_unconfirmed", "socket_protocol_unsupported", code);
    case 82: return detail("loopback_probe_unconfirmed", "socket_resource_unavailable", code);
    case 83: return detail("loopback_probe_unconfirmed", "socket_not_initialized", code);
    case 84: return detail("loopback_probe_unconfirmed", "socket_operation_in_progress", code);
    case 85: return detail("loopback_probe_unconfirmed", "socket_invalid_argument", code);
    case 86: return detail("loopback_probe_unconfirmed", "socket_provider_unavailable", code);
    default: return detail("fixture_error", "loopback_child_exit", code);
    }
}

static bool loopback_result_fixture(void)
{
    static const char *const stages[] = {
        "connect_immediate", NULL, "winsock_startup", "winsock_version", "socket_create",
        "socket_nonblocking", "connect_wait_timeout", "connect_wait_error", "connect_error_query",
        "connect_readiness", "connect_refused", "connect_timed_out", "connect_deferred",
        "socket_access_denied", "socket_network_down", "socket_protocol_unsupported",
        "socket_resource_unavailable", "socket_not_initialized", "socket_operation_in_progress",
        "socket_invalid_argument", "socket_provider_unavailable"
    };
    static const struct { int error; unsigned code; } cases[] = {
        {10013,79},{10050,80},{10047,81},{10043,81},{10044,81},{10041,81},
        {10024,82},{10055,82},{10093,83},{10036,84},{10022,85},
        {10104,86},{10105,86},{10106,86},{0,70},{-1,70},{10061,70},{10060,70},{10107,70}
    };
    size_t i;
    for (i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        if (socket_failure_exit(cases[i].error) != cases[i].code) return false;
    }
    unsigned long code;
    for (code = 0; code <= 88; ++code) {
        struct details d = loopback_exit_details(code);
        if (code == 64 || code == 65) {
            if (d.status || strcmp(d.stage, "loopback_result") ||
                strcmp(d.reason, code == 64 ? "loopback_permission_denied_observed" :
                                              "loopback_connection_observed")) return false;
        } else if (code >= 66 && code <= 86 && stages[code - 66]) {
            if (d.status != code || strcmp(d.reason, "loopback_probe_unconfirmed") ||
                strcmp(d.stage, stages[code - 66])) return false;
        } else if (d.status != code || strcmp(d.reason, "fixture_error") ||
                   strcmp(d.stage, "loopback_child_exit")) return false;
    }
    return !strcmp(loopback_exit_details(0xFFFFFFFFul).reason, "fixture_error");
}

#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0602
#endif
#include <winsock2.h>
#include <windows.h>
#include <userenv.h>
#include <objbase.h>
#include <sddl.h>

_Static_assert(WSAEACCES == 10013 && WSAENETDOWN == 10050 &&
    WSAEAFNOSUPPORT == 10047 && WSAEPROTONOSUPPORT == 10043 &&
    WSAESOCKTNOSUPPORT == 10044 && WSAEPROTOTYPE == 10041 &&
    WSAEMFILE == 10024 && WSAENOBUFS == 10055 && WSANOTINITIALISED == 10093 &&
    WSAEINPROGRESS == 10036 && WSAEINVAL == 10022 && WSAEINVALIDPROCTABLE == 10104 &&
    WSAEINVALIDPROVIDER == 10105 && WSAEPROVIDERFAILEDINIT == 10106,
    "Winsock error vocabulary mismatch");

static bool hosted(void)
{
    const char *actions = getenv("GITHUB_ACTIONS");
    const char *os = getenv("RUNNER_OS");
    const char *environment = getenv("RUNNER_ENVIRONMENT");
    return actions && os && environment && !strcmp(actions, "true") &&
           !strcmp(os, "Windows") && !strcmp(environment, "github-hosted");
}

/* A refusal is an observed inability to continue, not a passed witness.
 * No raw messages or identifying token contents are retained. */
static struct details unavailable(const char *reason, const char *stage, DWORD code)
{
    return detail(code ? reason : "fixture_error", stage, code);
}

static void *token_buffer(HANDLE token, TOKEN_INFORMATION_CLASS cls, DWORD minimum,
                          struct details *result, const char *stage)
{
    DWORD size = 0, actual = 0, code;
    void *buffer;
    *result = detail("fixture_error", stage, 0);
    if (GetTokenInformation(token, cls, NULL, 0, &size)) return NULL;
    code = GetLastError();
    if (code != ERROR_INSUFFICIENT_BUFFER) {
        *result = unavailable("token_query_unconfirmed", stage, code);
        return NULL;
    }
    if (size < minimum || size > 65536u) return NULL;
    buffer = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (!buffer) return NULL;
    if (!GetTokenInformation(token, cls, buffer, size, &actual)) {
        code = GetLastError();
        *result = unavailable("token_query_unconfirmed", stage, code);
        if (!HeapFree(GetProcessHeap(), 0, buffer))
            *result = detail("cleanup_error", stage, 0);
        return NULL;
    }
    if (actual < minimum || actual > size) {
        if (!HeapFree(GetProcessHeap(), 0, buffer))
            *result = detail("cleanup_error", stage, 0);
        return NULL;
    }
    return buffer;
}

static struct details verify_token(HANDLE process, PSID expected)
{
    HANDLE token = NULL;
    DWORD is_container = 0, actual = 0;
    TOKEN_APPCONTAINER_INFORMATION *identity = NULL;
    TOKEN_GROUPS *caps = NULL;
    struct details result = detail("fixture_error", "token_open", 0);
    if (!OpenProcessToken(process, TOKEN_QUERY, &token)) {
        result = unavailable("token_query_unconfirmed", "token_open", GetLastError());
        goto done;
    }
    result = detail("fixture_error", "token_container", 0);
    if (!GetTokenInformation(token, TokenIsAppContainer, &is_container,
                             sizeof is_container, &actual)) {
        result = unavailable("token_query_unconfirmed", "token_container", GetLastError());
        goto done;
    }
    if (actual != sizeof is_container || is_container > 1u) goto done;
    if (!is_container) {
        result = detail("token_contract_rejected", "token_container", 0);
        goto done;
    }
    identity = token_buffer(token, TokenAppContainerSid, sizeof *identity,
                            &result, "token_identity");
    if (!identity) goto done;
    if (!identity->TokenAppContainer || !IsValidSid(identity->TokenAppContainer)) goto done;
    /* NULL is used only for the already-contained child's self-check;
     * the parent always supplies the owned profile SID. */
    if (expected && !EqualSid(identity->TokenAppContainer, expected)) {
        result = detail("token_contract_rejected", "token_identity", 0);
        goto done;
    }
    caps = token_buffer(token, TokenCapabilities, sizeof caps->GroupCount,
                        &result, "token_capabilities");
    if (!caps) goto done;
    if (caps->GroupCount != 0u) {
        result = detail("token_contract_rejected", "token_capabilities", 0);
        goto done;
    }
    result = detail("token_verified", "token_capabilities", 0);
done:
    if (caps && !HeapFree(GetProcessHeap(), 0, caps))
        result = detail("cleanup_error", "token_capabilities", 0);
    if (identity && !HeapFree(GetProcessHeap(), 0, identity))
        result = detail("cleanup_error", "token_identity", 0);
    if (token && !CloseHandle(token))
        result = detail("cleanup_error", "token_close", 0);
    return result;
}

/* Only literal 127.0.0.1, one attempt, no DNS or application data.
 * Independent parent-side listener observation is required outside this receipt. */
static int loopback_child(unsigned port)
{
    WSADATA data;
    SOCKET sock = INVALID_SOCKET;
    struct sockaddr_in endpoint;
    u_long nonblocking = 1u;
    int result = 66, error = 0, len = sizeof error, selected;
    fd_set writable, exceptional;
    struct timeval interval = {0, 500000};
    struct details token = verify_token(GetCurrentProcess(), NULL);
    if (!port || strcmp(token.reason, "token_verified")) return 67;
    if (WSAStartup(MAKEWORD(2, 2), &data) != 0) return 68;
    if (data.wVersion != MAKEWORD(2, 2)) { result = 69; goto done; }
    sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (sock == INVALID_SOCKET) { result = (int)socket_failure_exit(WSAGetLastError()); goto done; }
    if (ioctlsocket(sock, FIONBIO, &nonblocking) != 0) { result = 71; goto done; }
    memset(&endpoint, 0, sizeof endpoint);
    endpoint.sin_family = AF_INET;
    endpoint.sin_port = htons((u_short)port);
    endpoint.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (connect(sock, (const struct sockaddr *)&endpoint, sizeof endpoint) == 0) {
        result = 65;
        goto done;
    }
    error = WSAGetLastError();
    if (error == WSAEWOULDBLOCK) {
        FD_ZERO(&writable); FD_ZERO(&exceptional);
        FD_SET(sock, &writable); FD_SET(sock, &exceptional);
        selected = select(0, NULL, &writable, &exceptional, &interval);
        if (selected == 0) { result = 72; goto done; }
        if (selected < 0) { result = 73; goto done; }
        if (getsockopt(sock, SOL_SOCKET, SO_ERROR, (char *)&error, &len) != 0 ||
            len != (int)sizeof error) { result = 74; goto done; }
        if (!error) {
            result = FD_ISSET(sock, &writable) && !FD_ISSET(sock, &exceptional) ? 65 : 75;
            goto done;
        }
        result = 78;
    }
    if (error == WSAEACCES) result = 64;
    else if (error == WSAECONNREFUSED) result = 76;
    else if (error == WSAETIMEDOUT) result = 77;
done:
    if (sock != INVALID_SOCKET && closesocket(sock) != 0) result = 67;
    if (WSACleanup() != 0) result = 67;
    return result;
}

static struct details run(bool execute, unsigned loopback_port, bool *resumed)
{
    GUID guid;
    wchar_t name[64], exe[1024], command[1100];
    PSID sid = NULL;
    LPWSTR sid_text = NULL, profile_path = NULL;
    bool owned = false, initialized = false, clean = true, assigned = false;
    bool observed = false, natural_exit = false;
    struct details result = detail("fixture_error", "guid", 0);
    HRESULT hr;
    DWORD count, code = 0, natural_code = 0, wait_result, previous_suspend;
    int n;
    SIZE_T size = 0;
    LPPROC_THREAD_ATTRIBUTE_LIST attrs = NULL;
    SECURITY_CAPABILITIES capabilities;
    STARTUPINFOEXW si;
    PROCESS_INFORMATION pi;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limit;
    JOBOBJECT_BASIC_ACCOUNTING_INFORMATION accounting;
    HANDLE job = NULL;
    BOOL member = FALSE;
    wchar_t child_env[CHILD_ENV_CAP];

    memset(&capabilities, 0, sizeof capabilities);
    memset(&si, 0, sizeof si);
    memset(&pi, 0, sizeof pi);
    memset(&limit, 0, sizeof limit);
    memset(&accounting, 0, sizeof accounting);
    hr = CoCreateGuid(&guid);
    if (hr != S_OK) {
        result.status = (unsigned long)(DWORD)hr;
        goto done;
    }
    result.stage = "profile_name";
    n = swprintf(name, sizeof name / sizeof name[0],
                 L"Skogssikt.Fixture.%08lx%04x%04x%02x%02x%02x%02x%02x%02x%02x%02x",
                 (unsigned long)guid.Data1, (unsigned)guid.Data2, (unsigned)guid.Data3,
                 (unsigned)guid.Data4[0], (unsigned)guid.Data4[1],
                 (unsigned)guid.Data4[2], (unsigned)guid.Data4[3],
                 (unsigned)guid.Data4[4], (unsigned)guid.Data4[5],
                 (unsigned)guid.Data4[6], (unsigned)guid.Data4[7]);
    if (n <= 0 || (size_t)n >= sizeof name / sizeof name[0]) goto done;
    if (execute) {
        result.stage = "fixture_path";
        count = GetModuleFileNameW(NULL, exe, (DWORD)(sizeof exe / sizeof exe[0]));
        if (!count || count >= sizeof exe / sizeof exe[0]) goto done;
        /* No supplied path or arguments: launch only the current fixture. */
        if (loopback_port)
            n = swprintf(command, sizeof command / sizeof command[0],
                         L"\"%ls\" --loopback-child %u", exe, loopback_port);
        else
            n = swprintf(command, sizeof command / sizeof command[0],
                         L"\"%ls\" --contained-child", exe);
    } else {
        result.stage = "system_path";
        count = GetSystemDirectoryW(exe, (UINT)(sizeof exe / sizeof exe[0]));
        if (!count || count >= sizeof exe / sizeof exe[0] - 16u) goto done;
        if (wcscat(exe, L"\\whoami.exe") == NULL) goto done;
        n = swprintf(command, sizeof command / sizeof command[0], L"\"%ls\"", exe);
    }
    if (n <= 0 || (size_t)n >= sizeof command / sizeof command[0]) goto done;

    result.stage = "profile_create";
    hr = CreateAppContainerProfile(name, name, L"Disposable Skogssikt test", NULL, 0, &sid);
    if (hr != S_OK) {
        /* No deletion of a pre-existing, inaccessible or unconfirmed profile. */
        result.status = (unsigned long)(DWORD)hr;
        if (FAILED(hr) && !sid)
            result.reason = "profile_unconfirmed";
        goto done;
    }
    owned = true;
    result.stage = "profile_sid";
    if (!sid || !IsValidSid(sid)) goto done;
    /* Resolve only the SID of the profile just created by this invocation. */
    result.stage = "profile_sid_text";
    if (!ConvertSidToStringSidW(sid, &sid_text)) {
        result = unavailable("profile_environment_unconfirmed", "profile_sid_text", GetLastError());
        goto done;
    }
    if (!sid_text) goto done;
    result.stage = "profile_folder";
    hr = GetAppContainerFolderPath(sid_text, &profile_path);
    if (hr != S_OK) {
        result.status = (unsigned long)(DWORD)hr;
        if (FAILED(hr) && !profile_path) result.reason = "profile_environment_unconfirmed";
        goto done;
    }
    result.stage = "profile_environment_layout";
    if (!build_child_environment(profile_path, child_env)) {
        result.reason = "profile_environment_rejected";
        goto done;
    }
    capabilities.AppContainerSid = sid;
    result.stage = "attribute_size";
    if (InitializeProcThreadAttributeList(NULL, 1, 0, &size) ||
        GetLastError() != ERROR_INSUFFICIENT_BUFFER || !size || size > 65536u) goto done;
    result.stage = "attribute_allocate";
    attrs = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (!attrs || !InitializeProcThreadAttributeList(attrs, 1, 0, &size)) goto done;
    initialized = true;
    result.stage = "attribute_update";
    if (!UpdateProcThreadAttribute(attrs, 0, PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
                                   &capabilities, sizeof capabilities, NULL, NULL)) {
        result = unavailable("attribute_unconfirmed", "attribute_update", GetLastError());
        goto done;
    }
    result.stage = "job_create";
    job = CreateJobObjectW(NULL, NULL);
    if (!job) goto done;
    limit.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
                                             JOB_OBJECT_LIMIT_ACTIVE_PROCESS;
    limit.BasicLimitInformation.ActiveProcessLimit = 1u;
    result.stage = "job_limit";
    if (!SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limit, sizeof limit))
        goto done;
    si.StartupInfo.cb = sizeof si;
    si.lpAttributeList = attrs;
    result.stage = "process_create";
    if (!CreateProcessW(exe, command, NULL, NULL, FALSE,
                        CREATE_SUSPENDED | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT |
                        CREATE_UNICODE_ENVIRONMENT, child_env, NULL, &si.StartupInfo, &pi)) {
        result = unavailable("launch_unconfirmed", "process_create", GetLastError());
        if (pi.hProcess || pi.hThread) result.reason = "fixture_error";
        goto done;
    }
    if (!AssignProcessToJobObject(job, pi.hProcess)) {
        result = unavailable("job_unconfirmed", "job_assign", GetLastError());
        goto done;
    }
    assigned = true;
    result.stage = "job_membership";
    if (!IsProcessInJob(pi.hProcess, job, &member)) {
        result = unavailable("job_unconfirmed", "job_membership", GetLastError());
        goto done;
    }
    if (!member || WaitForSingleObject(pi.hProcess, 0) != WAIT_TIMEOUT) goto done;
    result = verify_token(pi.hProcess, sid);
    observed = !strcmp(result.reason, "token_verified");
    if (execute && observed) {
        /* Only the fixed self-child, only after the actual token and job
         * witness. Never resume the system suspended witness or a rejected
         * token. The bounded wait is not a kernel-guaranteed deadline. */
        result = detail("fixture_error", "execution_resume", 0);
        previous_suspend = ResumeThread(pi.hThread);
        if (previous_suspend == (DWORD)-1) {
            result = unavailable("execution_resume_unconfirmed", "execution_resume", GetLastError());
            goto done;
        }
        *resumed = true;
        if (previous_suspend != 1u) goto done;
        result.stage = "execution_wait";
        wait_result = WaitForSingleObject(pi.hProcess, 2000u);
        if (wait_result == WAIT_TIMEOUT) {
            result = detail("execution_deadline_unconfirmed", "execution_wait", WAIT_TIMEOUT);
            goto done;
        }
        if (wait_result != WAIT_OBJECT_0) {
            if (wait_result == WAIT_FAILED) result.status = GetLastError();
            goto done;
        }
        result.stage = "execution_exit_code";
        if (!GetExitCodeProcess(pi.hProcess, &natural_code) || natural_code == STILL_ACTIVE)
            goto done;
        natural_exit = true;
        if (loopback_port) {
            result = loopback_exit_details(natural_code);
        } else {
            result = natural_code == 61u ?
                detail("bounded_zero_capability_child_exit_observed", "execution_observed", 0) :
                detail("execution_contract_rejected", "execution_exit_code", 0);
        }
    }
done:
    /* No pre-resume refusal path resumes a child. A timed-out owned child is terminated. */
    if (pi.hProcess) {
        if (!natural_exit) {
            if (assigned) {
                if (!TerminateJobObject(job, 73u)) clean = false;
            } else if (!TerminateProcess(pi.hProcess, 73u)) clean = false;
        }
        if (WaitForSingleObject(pi.hProcess, 3000u) != WAIT_OBJECT_0 ||
            !GetExitCodeProcess(pi.hProcess, &code) || code != (natural_exit ? natural_code : 73u))
            clean = false;
        if (assigned) {
            ULONGLONG deadline = GetTickCount64() + 2000u;
            do {
                if (!QueryInformationJobObject(job, JobObjectBasicAccountingInformation,
                                               &accounting, sizeof accounting, NULL)) {
                    clean = false;
                    break;
                }
                if (!accounting.ActiveProcesses) break;
                Sleep(10u);
            } while (GetTickCount64() < deadline);
            if (accounting.ActiveProcesses) clean = false;
        }
    }
    if (pi.hThread && !CloseHandle(pi.hThread)) clean = false;
    if (pi.hProcess && !CloseHandle(pi.hProcess)) clean = false;
    if (job && !CloseHandle(job)) clean = false;
    if (initialized) DeleteProcThreadAttributeList(attrs);
    if (attrs && !HeapFree(GetProcessHeap(), 0, attrs)) clean = false;
    if (profile_path) CoTaskMemFree(profile_path);
    if (sid_text && LocalFree(sid_text) != NULL) clean = false;
    if (sid && FreeSid(sid) != NULL) clean = false;
    if (owned && DeleteAppContainerProfile(name) != S_OK) clean = false;
    if (!clean) return detail("cleanup_error", "cleanup", 0);
    if (observed && !execute) return detail("suspended_zero_capability_token_observed", "observed", 0);
    return result;
}
#endif

int main(int argc, char **argv)
{
    struct details result = detail("owner_held", "none", 0);
    bool resumed = false;
#ifdef _WIN32
    unsigned port = argc == 3 ? parse_port(argv[2]) : 0u;
    if (argc == 3 && !strcmp(argv[1], "--loopback-child") && port)
        return loopback_child(port);
#endif
    /* Inert fixed target, no reads, writes, probes, handles or output. */
    if (argc == 2 && !strcmp(argv[1], "--contained-child")) return 61;
    if (argc == 2 && !strcmp(argv[1], "--plan")) result = detail("plan_only", "none", 0);
    else if (argc == 2 && !strcmp(argv[1], "--environment-fixture"))
        result = detail(environment_fixture() ? "environment_fixture_verified" : "fixture_error",
                        "environment_layout", 0);
    else if (argc == 2 && !strcmp(argv[1], "--port-fixture"))
        result = detail(port_fixture() ? "port_fixture_verified" : "fixture_error", "port_layout", 0);
    else if (argc == 2 && !strcmp(argv[1], "--loopback-result-fixture"))
        result = detail(loopback_result_fixture() ? "loopback_result_fixture_verified" : "fixture_error",
                        "loopback_result_layout", 0);
#ifdef _WIN32
    else if (argc == 2 && !strcmp(argv[1], "--fixture") && hosted()) result = run(false, 0u, &resumed);
    else if (argc == 2 && !strcmp(argv[1], "--execute-fixture") && hosted()) result = run(true, 0u, &resumed);
    else if (argc == 3 && !strcmp(argv[1], "--loopback-fixture") && hosted() && port)
        result = run(true, port, &resumed);
#endif
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"stage\":\"%s\",\"status\":%lu,"
           "\"synthetic_suspended_zero_capability_token_observed\":%s,"
           "\"synthetic_bounded_child_exit_observed\":%s,"
           "\"synthetic_loopback_permission_denied_observed\":%s,\"child_resumed\":%s,"
           "\"actual_network_isolation_verified\":false,"
           "\"hard_os_deadline_verified\":false,\"native_binding_authorized\":false,"
           "\"census_authorized\":false,\"listing_authorized\":false,"
           "\"download_authorized\":false}\n", result.reason, result.stage, result.status,
           (!strcmp(result.reason, "suspended_zero_capability_token_observed") ||
            !strcmp(result.reason, "bounded_zero_capability_child_exit_observed")) ? "true" : "false",
           !strcmp(result.reason, "bounded_zero_capability_child_exit_observed") ? "true" : "false",
           !strcmp(result.reason, "loopback_permission_denied_observed") ? "true" : "false",
           resumed ? "true" : "false");
    if (!strcmp(result.reason, "fixture_error")) return 1;
#ifdef _WIN32
    if (!strcmp(result.reason, "cleanup_error")) return 1;
#endif
    return !strcmp(result.reason, "owner_held") ? 2 : 0;
}
