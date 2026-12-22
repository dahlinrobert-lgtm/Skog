/*
 * Hosted synthetic AppContainer capability rehearsal. The only possible child
 * is the fixed system whoami.exe, created suspended and NEVER resumed.
 * No ACL/firewall/loopback changes, socket, owner paths, or provider operations.
 * A uniquely named disposable profile is deleted only if this invocation
 * created it. This is not a network-isolation or production authorization.
 */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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

#ifdef _WIN32
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0602
#endif
#include <windows.h>
#include <userenv.h>
#include <objbase.h>
#include <wchar.h>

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
    if (!EqualSid(identity->TokenAppContainer, expected)) {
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

static struct details run(void)
{
    GUID guid;
    wchar_t name[64], exe[1024], command[1100];
    PSID sid = NULL;
    bool owned = false, initialized = false, clean = true, assigned = false;
    bool observed = false;
    struct details result = detail("fixture_error", "guid", 0);
    HRESULT hr;
    DWORD count, code = 0;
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
    wchar_t empty_env[2] = {L'\0', L'\0'};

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
    result.stage = "system_path";
    count = GetSystemDirectoryW(exe, (UINT)(sizeof exe / sizeof exe[0]));
    if (!count || count >= sizeof exe / sizeof exe[0] - 16u) goto done;
    if (wcscat(exe, L"\\whoami.exe") == NULL) goto done;
    n = swprintf(command, sizeof command / sizeof command[0], L"\"%ls\"", exe);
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
                        CREATE_UNICODE_ENVIRONMENT, empty_env, NULL, &si.StartupInfo, &pi)) {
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
done:
    /* The main thread is never resumed, including on all refusal paths. */
    if (pi.hProcess) {
        if (assigned) {
            if (!TerminateJobObject(job, 73u)) clean = false;
        } else if (!TerminateProcess(pi.hProcess, 73u)) clean = false;
        if (WaitForSingleObject(pi.hProcess, 3000u) != WAIT_OBJECT_0 ||
            !GetExitCodeProcess(pi.hProcess, &code) || code != 73u)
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
    if (sid && FreeSid(sid) != NULL) clean = false;
    if (owned && DeleteAppContainerProfile(name) != S_OK) clean = false;
    if (!clean) return detail("cleanup_error", "cleanup", 0);
    if (observed) return detail("suspended_zero_capability_token_observed", "observed", 0);
    return result;
}
#endif

int main(int argc, char **argv)
{
    struct details result = detail("owner_held", "none", 0);
    if (argc == 2 && !strcmp(argv[1], "--plan")) result = detail("plan_only", "none", 0);
#ifdef _WIN32
    else if (argc == 2 && !strcmp(argv[1], "--fixture") && hosted()) result = run();
#endif
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"stage\":\"%s\",\"status\":%lu,"
           "\"synthetic_suspended_zero_capability_token_observed\":%s,"
           "\"child_resumed\":false,\"actual_network_isolation_verified\":false,"
           "\"hard_os_deadline_verified\":false,\"native_binding_authorized\":false,"
           "\"census_authorized\":false,\"listing_authorized\":false,"
           "\"download_authorized\":false}\n", result.reason, result.stage, result.status,
           !strcmp(result.reason, "suspended_zero_capability_token_observed") ? "true" : "false");
#ifdef _WIN32
    if (!strcmp(result.reason, "fixture_error") || !strcmp(result.reason, "cleanup_error")) return 1;
#endif
    return !strcmp(result.reason, "owner_held") ? 2 : 0;
}
