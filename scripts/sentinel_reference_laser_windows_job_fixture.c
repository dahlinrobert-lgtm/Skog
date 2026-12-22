/*
 * Synthetic native supervision only. No owner paths, files, provider calls,
 * credential access or arbitrary executable/command input. Parent launches
 * its own fixed child modes with one inherited readiness event.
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
#include <wchar.h>
#endif

enum mode { SUCCESS, FAILURE, STALL
#ifdef SKOGSSIKT_READER_COMPOSITION
    , READER, READER_REFUSAL
#endif
};
#define FIXTURE_KILL_CODE 73u

struct observation {
    bool created, assigned, resumed, ready, timed, terminated, exited;
    bool empty, closed;
    unsigned long exit_code;
};

static bool accepted(const struct observation *o, enum mode mode)
{
    if (!o->created || !o->assigned || !o->resumed || !o->ready ||
        !o->exited || !o->empty || !o->closed) return false;
    if (mode == STALL)
        return o->timed && o->terminated && o->exit_code == FIXTURE_KILL_CODE;
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (mode == READER || mode == READER_REFUSAL)
        return !o->timed && !o->terminated && o->exit_code == (mode == READER ? 0u : 7u);
#endif
    return !o->timed && !o->terminated && o->exit_code == (mode == SUCCESS ? 0u : 7u);
}

static bool metadata_fixture(void)
{
    const struct observation normal = {true,true,true,true,false,false,true,true,true,0u};
    const struct observation fail = {true,true,true,true,false,false,true,true,true,7u};
    const struct observation stall = {true,true,true,true,true,true,true,true,true,FIXTURE_KILL_CODE};
    struct observation bad;
    if (!accepted(&normal, SUCCESS) || !accepted(&fail, FAILURE) ||
        !accepted(&stall, STALL) || accepted(&normal, STALL) ||
        accepted(&fail, SUCCESS) || accepted(&stall, FAILURE)) return false;
    bad = normal; bad.created = false;
    if (accepted(&bad, SUCCESS)) return false;
    bad = normal; bad.assigned = false;
    if (accepted(&bad, SUCCESS)) return false;
    bad = normal; bad.resumed = false;
    if (accepted(&bad, SUCCESS)) return false;
    bad = stall; bad.ready = false;
    if (accepted(&bad, STALL)) return false;
    bad = stall; bad.timed = false;
    if (accepted(&bad, STALL)) return false;
    bad = stall; bad.terminated = false;
    if (accepted(&bad, STALL)) return false;
    bad = normal; bad.exited = false;
    if (accepted(&bad, SUCCESS)) return false;
    bad = stall; bad.empty = false;
    if (accepted(&bad, STALL)) return false;
    bad = normal; bad.closed = false;
    if (accepted(&bad, SUCCESS)) return false;
    bad = stall; bad.exit_code = 0u;
    if (accepted(&bad, STALL)) return false;
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (!accepted(&normal, READER) || !accepted(&fail, READER_REFUSAL) ||
        accepted(&fail, READER) || accepted(&normal, READER_REFUSAL) ||
        accepted(&stall, READER) || accepted(&stall, READER_REFUSAL)) return false;
    bad = normal; bad.ready = false;
    if (accepted(&bad, READER)) return false;
    bad = fail; bad.empty = false;
    if (accepted(&bad, READER_REFUSAL)) return false;
#endif
    return true;
}

#ifdef _WIN32
static bool close_checked(HANDLE h)
{
    return h == NULL || CloseHandle(h) != 0;
}

/* Child accepts only the parent's explicitly inherited numeric event value.
 * It has no path/command argument, no external process or network operation. */
static bool event_value(const char *text, HANDLE *event)
{
    uintptr_t value = 0u;
    size_t i, n = strlen(text);
    if (n == 0u || n > 20u || text[0] == '0') return false;
    for (i = 0u; i < n; ++i) {
        unsigned digit;
        if (text[i] < '0' || text[i] > '9') return false;
        digit = (unsigned)(text[i] - '0');
        if (value > (UINTPTR_MAX - digit) / 10u) return false;
        value = value * 10u + digit;
    }
    if (value == 0u || value == UINTPTR_MAX) return false;
    *event = (HANDLE)value;
    return true;
}

static int fixed_child(enum mode mode, const char *event_text)
{
    HANDLE event;
    if (!event_value(event_text, &event) || !SetEvent(event) || !CloseHandle(event))
        return 2;
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (mode == READER) return reader_windows_fixture() ? 0 : 7;
#endif
    if (mode == STALL) {
        Sleep(30000u);
        return 8;
    }
    return mode == SUCCESS ? 0 : 7;
}

static struct observation run_child(enum mode mode)
{
    struct observation o = {0};
    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, TRUE};
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limit;
    JOBOBJECT_BASIC_ACCOUNTING_INFORMATION accounting;
    STARTUPINFOEXW si;
    PROCESS_INFORMATION pi;
    HANDLE job = NULL, ready = NULL;
    LPPROC_THREAD_ATTRIBUTE_LIST attrs = NULL;
    SIZE_T size = 0u;
    bool initialized = false, clean = true;
    wchar_t exe[1024], command[1200];
    const wchar_t *child_mode = mode == SUCCESS ? L"--child-success" :
                                mode == FAILURE ? L"--child-failure" : L"--child-stall";
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (mode == READER || mode == READER_REFUSAL) child_mode = L"--child-reader";
#endif
    DWORD count, result, code;
    HANDLE waits[2];
    int written;

    memset(&limit, 0, sizeof limit);
    memset(&si, 0, sizeof si);
    memset(&pi, 0, sizeof pi);
    count = GetModuleFileNameW(NULL, exe, (DWORD)(sizeof exe / sizeof exe[0]));
    if (count == 0u || count >= sizeof exe / sizeof exe[0]) goto cleanup;
    job = CreateJobObjectW(NULL, NULL);
    if (job == NULL) goto cleanup;
    limit.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE |
                                             JOB_OBJECT_LIMIT_ACTIVE_PROCESS;
    limit.BasicLimitInformation.ActiveProcessLimit = 1u;
    if (!SetInformationJobObject(job, JobObjectExtendedLimitInformation, &limit,
                                 (DWORD)sizeof limit)) goto cleanup;
    ready = CreateEventW(&sa, TRUE, FALSE, NULL);
    if (ready == NULL) goto cleanup;
    if (InitializeProcThreadAttributeList(NULL, 1, 0, &size) ||
        GetLastError() != ERROR_INSUFFICIENT_BUFFER || size == 0u || size > 65536u)
        goto cleanup;
    attrs = HeapAlloc(GetProcessHeap(), 0, size);
    if (attrs == NULL) goto cleanup;
    if (!InitializeProcThreadAttributeList(attrs, 1, 0, &size)) goto cleanup;
    initialized = true;
    if (!UpdateProcThreadAttribute(attrs, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                                   &ready, sizeof ready, NULL, NULL)) goto cleanup;
    si.StartupInfo.cb = sizeof si;
    si.lpAttributeList = attrs;
    written = swprintf(command, sizeof command / sizeof command[0], L"\"%ls\" %ls %llu",
                       exe, child_mode, (unsigned long long)(uintptr_t)ready);
    if (written < 0 || (size_t)written >= sizeof command / sizeof command[0]) goto cleanup;
    if (!CreateProcessW(exe, command, NULL, NULL, TRUE,
                        CREATE_SUSPENDED | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT,
                        NULL, NULL, &si.StartupInfo, &pi)) goto cleanup;
    o.created = true;
    if (!AssignProcessToJobObject(job, pi.hProcess)) goto cleanup;
    o.assigned = true;
    if (ResumeThread(pi.hThread) != 1u) goto cleanup;
    o.resumed = true;
    waits[0] = ready; waits[1] = pi.hProcess;
    result = WaitForMultipleObjects(2, waits, FALSE, 5000u);
    if (result != WAIT_OBJECT_0) goto cleanup;
    o.ready = true;
    result = WaitForSingleObject(pi.hProcess, mode == STALL ? 250u : 2000u);
    if (result == WAIT_TIMEOUT && mode == STALL) {
        o.timed = true;
        if (!TerminateJobObject(job, FIXTURE_KILL_CODE)) goto cleanup;
        o.terminated = true;
        result = WaitForSingleObject(pi.hProcess, 2000u);
    }
    if (result != WAIT_OBJECT_0) goto cleanup;
    o.exited = true;
    if (!GetExitCodeProcess(pi.hProcess, &code)) goto cleanup;
    o.exit_code = code;
    /* Accounting may lag process signaling briefly. Bounded polling. */
    {
        unsigned i;
        for (i = 0u; i < 40u; ++i) {
            if (!QueryInformationJobObject(job, JobObjectBasicAccountingInformation,
                                            &accounting, (DWORD)sizeof accounting, NULL)) break;
            if (accounting.ActiveProcesses == 0u) {
                o.empty = true;
                break;
            }
            Sleep(25u);
        }
    }

cleanup:
    /* Error path: no retry or promotion. Reap direct child or leave failure.
     * Successful assigned fixture must have proved empty job before closing. */
    if (o.created && !o.exited) {
        if (o.assigned) {
            if (!TerminateJobObject(job, FIXTURE_KILL_CODE)) clean = false;
        } else {
            if (!TerminateProcess(pi.hProcess, FIXTURE_KILL_CODE)) clean = false;
        }
        if (WaitForSingleObject(pi.hProcess, 2000u) != WAIT_OBJECT_0) clean = false;
        /* Never turn an error-path termination into a successful receipt. */
    }
    if (initialized) DeleteProcThreadAttributeList(attrs);
    if (attrs != NULL && !HeapFree(GetProcessHeap(), 0, attrs)) clean = false;
    if (!close_checked(pi.hThread)) clean = false;
    if (!close_checked(pi.hProcess)) clean = false;
    if (!close_checked(ready)) clean = false;
    if (!close_checked(job)) clean = false;
    o.closed = clean;
    return o;
}

static bool windows_fixture(void)
{
    struct observation success = run_child(SUCCESS);
    struct observation failure, stall;
    if (!accepted(&success, SUCCESS)) return false;
    failure = run_child(FAILURE);
    if (!accepted(&failure, FAILURE)) return false;
    stall = run_child(STALL);
    return accepted(&stall, STALL);
}
#ifdef SKOGSSIKT_READER_COMPOSITION
static bool windows_composition(void)
{
    struct observation read = run_child(READER);
    struct observation refusal;
    if (!accepted(&read, READER)) return false;
    /* Same fixed CREATE_NEW fixture in the same disposable cwd.
     * Second invocation must refuse; the external parent checks bytes.
     * Receipt does not claim independent diagnosis of refusal cause. */
    refusal = run_child(READER_REFUSAL);
    return accepted(&refusal, READER_REFUSAL);
}
#endif
#endif

static int receipt(const char *reason, bool metadata, bool job, int code)
{
    printf("{\"decision\":\"HOLD\",\"reason\":\"%s\","
           "\"metadata_fixture_passed\":%s,\"windows_job_fixture_passed\":%s,"
           "\"owner_entrypoint\":false,\"private_files_read\":0,\"network_requests\":0,"
           "\"actual_runtime_provenance_verified\":false,"
           "\"actual_network_isolation_verified\":false,\"hard_os_deadline_verified\":false,"
           "\"certificate_store_accessed\":false,\"native_binding_authorized\":false,"
           "\"census_authorized\":false,\"listing_authorized\":false,\"download_authorized\":false}\n",
           reason, metadata ? "true" : "false", job ? "true" : "false");
    return code;
}

int main(int argc, char **argv)
{
#ifdef _WIN32
    if (argc == 3 && strcmp(argv[1], "--child-success") == 0)
        return fixed_child(SUCCESS, argv[2]);
    if (argc == 3 && strcmp(argv[1], "--child-failure") == 0)
        return fixed_child(FAILURE, argv[2]);
    if (argc == 3 && strcmp(argv[1], "--child-stall") == 0)
        return fixed_child(STALL, argv[2]);
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (argc == 3 && strcmp(argv[1], "--child-reader") == 0)
        return fixed_child(READER, argv[2]);
#endif
#endif
#ifdef SKOGSSIKT_READER_COMPOSITION
    if (argc == 2 && strcmp(argv[1], "--composition-fixture") == 0) {
        if (!metadata_fixture() || !reader_metadata_fixture() || !path_metadata_fixture())
            return receipt("composition_metadata_failed", false, false, 2);
#ifdef _WIN32
        if (!windows_composition())
            return receipt("composition_windows_failed", true, false, 2);
        return receipt("composition_windows_complete", true, true, 0);
#else
        return receipt("composition_metadata_complete", true, false, 0);
#endif
    }
#endif
    if (argc == 2 && strcmp(argv[1], "--plan") == 0)
        return receipt("job_plan_only", false, false, 0);
    if (argc == 2 && strcmp(argv[1], "--fixture") == 0) {
        if (!metadata_fixture()) return receipt("job_metadata_failed", false, false, 2);
#ifdef _WIN32
        if (!windows_fixture()) return receipt("job_windows_fixture_failed", true, false, 2);
        return receipt("job_windows_fixture_complete", true, true, 0);
#else
        return receipt("job_metadata_fixture_complete", true, false, 0);
#endif
    }
    return receipt("job_owner_held", false, false, 2);
}
