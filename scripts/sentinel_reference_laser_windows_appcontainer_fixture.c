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

static bool capability_refusal(DWORD code)
{
    return code == ERROR_ACCESS_DENIED || code == ERROR_NOT_SUPPORTED ||
           code == ERROR_INVALID_PARAMETER || code == ERROR_PRIVILEGE_NOT_HELD;
}

static void *token_buffer(HANDLE token, TOKEN_INFORMATION_CLASS cls)
{
    DWORD size = 0, actual = 0;
    void *buffer;
    if (GetTokenInformation(token, cls, NULL, 0, &size) ||
        GetLastError() != ERROR_INSUFFICIENT_BUFFER || !size || size > 65536u)
        return NULL;
    buffer = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (!buffer) return NULL;
    if (!GetTokenInformation(token, cls, buffer, size, &actual) ||
        !actual || actual > size) {
        HeapFree(GetProcessHeap(), 0, buffer);
        return NULL;
    }
    return buffer;
}

static bool verify_token(HANDLE process, PSID expected)
{
    HANDLE token = NULL;
    DWORD is_container = 0, actual = 0;
    TOKEN_APPCONTAINER_INFORMATION *identity = NULL;
    TOKEN_GROUPS *caps = NULL;
    bool ok = false;
    if (!OpenProcessToken(process, TOKEN_QUERY, &token)) goto done;
    if (!GetTokenInformation(token, TokenIsAppContainer, &is_container,
                             sizeof is_container, &actual) ||
        actual != sizeof is_container || is_container != 1u) goto done;
    identity = token_buffer(token, TokenAppContainerSid);
    caps = token_buffer(token, TokenCapabilities);
    if (!identity || !caps || !identity->TokenAppContainer ||
        !IsValidSid(identity->TokenAppContainer) ||
        !EqualSid(identity->TokenAppContainer, expected) || caps->GroupCount != 0u)
        goto done;
    ok = true;
done:
    if (caps && !HeapFree(GetProcessHeap(), 0, caps)) ok = false;
    if (identity && !HeapFree(GetProcessHeap(), 0, identity)) ok = false;
    if (token && !CloseHandle(token)) ok = false;
    return ok;
}

static const char *run(void)
{
    GUID guid;
    wchar_t name[64], exe[1024], command[1100];
    PSID sid = NULL;
    bool owned = false, initialized = false, clean = true, assigned = false;
    bool observed = false;
    const char *reason = "fixture_error";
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
    if (CoCreateGuid(&guid) != S_OK) goto done;
    n = swprintf(name, sizeof name / sizeof name[0],
                 L"Skogssikt.Fixture.%08lx%04x%04x%02x%02x%02x%02x%02x%02x%02x%02x",
                 (unsigned long)guid.Data1, (unsigned)guid.Data2, (unsigned)guid.Data3,
                 (unsigned)guid.Data4[0], (unsigned)guid.Data4[1],
                 (unsigned)guid.Data4[2], (unsigned)guid.Data4[3],
                 (unsigned)guid.Data4[4], (unsigned)guid.Data4[5],
                 (unsigned)guid.Data4[6], (unsigned)guid.Data4[7]);
    if (n <= 0 || (size_t)n >= sizeof name / sizeof name[0]) goto done;
    count = GetSystemDirectoryW(exe, (UINT)(sizeof exe / sizeof exe[0]));
    if (!count || count >= sizeof exe / sizeof exe[0] - 16u) goto done;
    if (wcscat(exe, L"\\whoami.exe") == NULL) goto done;
    n = swprintf(command, sizeof command / sizeof command[0], L"\"%ls\"", exe);
    if (n <= 0 || (size_t)n >= sizeof command / sizeof command[0]) goto done;

    hr = CreateAppContainerProfile(name, name, L"Disposable Skogssikt test", NULL, 0, &sid);
    if (hr != S_OK) {
        /* No deletion of a pre-existing, inaccessible or unconfirmed profile. */
        if (hr == HRESULT_FROM_WIN32(ERROR_ALREADY_EXISTS) ||
            hr == HRESULT_FROM_WIN32(ERROR_ACCESS_DENIED) ||
            hr == HRESULT_FROM_WIN32(ERROR_NOT_SUPPORTED))
            reason = "profile_unconfirmed";
        goto done;
    }
    owned = true;
    if (!sid || !IsValidSid(sid)) goto done;
    capabilities.AppContainerSid = sid;
    if (InitializeProcThreadAttributeList(NULL, 1, 0, &size) ||
        GetLastError() != ERROR_INSUFFICIENT_BUFFER || !size || size > 65536u) goto done;
    attrs = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (!attrs || !InitializeProcThreadAttributeList(attrs, 1, 0, &size)) goto done;
    initialized = true;
    if (!UpdateProcThreadAttribute(attrs, 0, PROC_THREAD_ATTRIBUTE_SECURITY_CAPABILITIES,
                                   &capabilities, sizeof capabilities, NULL, NULL)) {
        if (capability_refusal(GetLastError())) reason = "attribute_unconfirmed";
        goto done;
    }
    job = CreateJobObjectW(NULL, NULL);
    if (!job) goto done;
    limit.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
                                             JOB_OBJECT_LIMIT_ACTIVE_PROCESS;
    limit.BasicLimitInformation.ActiveProcessLimit = 1u;
    if (!SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limit, sizeof limit))
        goto done;
    si.StartupInfo.cb = sizeof si;
    si.lpAttributeList = attrs;
    if (!CreateProcessW(exe, command, NULL, NULL, FALSE,
                        CREATE_SUSPENDED | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT |
                        CREATE_UNICODE_ENVIRONMENT, empty_env, NULL, &si.StartupInfo, &pi)) {
        if (capability_refusal(GetLastError())) reason = "launch_unconfirmed";
        goto done;
    }
    if (!AssignProcessToJobObject(job, pi.hProcess)) {
        if (capability_refusal(GetLastError())) reason = "job_unconfirmed";
        goto done;
    }
    assigned = true;
    if (!IsProcessInJob(pi.hProcess, job, &member) || !member ||
        WaitForSingleObject(pi.hProcess, 0) != WAIT_TIMEOUT || !verify_token(pi.hProcess, sid))
        goto done;
    observed = true;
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
    if (!clean) return "cleanup_error";
    if (observed) return "suspended_zero_capability_token_observed";
    return reason;
}
#endif

int main(int argc, char **argv)
{
    const char *reason = "owner_held";
    if (argc == 2 && !strcmp(argv[1], "--plan")) reason = "plan_only";
#ifdef _WIN32
    else if (argc == 2 && !strcmp(argv[1], "--fixture") && hosted()) reason = run();
#endif
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"synthetic_suspended_zero_capability_token_observed\":%s,"
           "\"child_resumed\":false,\"actual_network_isolation_verified\":false,"
           "\"hard_os_deadline_verified\":false,\"native_binding_authorized\":false,"
           "\"census_authorized\":false,\"listing_authorized\":false,"
           "\"download_authorized\":false}\n", reason,
           !strcmp(reason, "suspended_zero_capability_token_observed") ? "true" : "false");
#ifdef _WIN32
    if (!strcmp(reason, "fixture_error") || !strcmp(reason, "cleanup_error")) return 1;
#endif
    return !strcmp(reason, "owner_held") ? 2 : 0;
}
