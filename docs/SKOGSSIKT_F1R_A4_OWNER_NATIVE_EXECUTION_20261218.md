# F1R-A4 — owner-native synthetic fixture execution (2026-12-18)

## Evidence

[#1766](https://github.com/dahlinrobert-lgtm/Skog/pull/1766) merged `094d1d916b4546d4ac373be56cb708124afc5fad`; [PR CI 50395449506](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50395449506) and [main CI 50395597258](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50395597258) successful at run level. Owner reported R3: four exact source identities, 28,269 bytes, four GitHub requests, zero Google requests, no Python/native execution, HOLD. Independent exact base64 retrieval from immutable #1753 merge `830557ecb0d29d115767f8b021d4cea7bbd65b5a` confirmed all four owner-reported sizes/SHA-256 and Git blob identities. This is owner-reported local evidence, not independently witnessed custody.

## Owner execution gate

Only after this PR is merged and CI successful, the owner may explicitly elect to run the single block below once, in ordinary PowerShell on the private Windows PC, no admin. The command's explicit confirmation argument authorizes only this synthetic file fixture. No new retrievals or installs, no elevation, no developer-mode/privilege changes, no vendor artifact, WinVerifyTrust or trust-store action, F03/Azure/customer data/Google/browser. No OS-level network isolation asserted. Earlier staging directory is left untouched. Recheck source root/ancestors and earlier Python exe SHA-256; child Python isolated mode `-I -S -B` using stdin (not native -c quoting), exact four files and bounded byte reads; independently rehash every source before any of the four modules are executed. Load only these exact in-memory byte strings in known dependency order, not via a source-folder sys.path entry. Python standard library, DLLs and local OS remain dependencies; exe pin is not a full runtime provenance proof. Path checks are not atomic anti-race custody. Known reviewed fixture touches only a new local synthetic directory with a 544-byte test PE; never execute that PE. New fixture directory only, no overwrite; scoped cleanup from the fixture, no recursive cleanup. One process, 60s wait budget measured from launch attempt plus bounded stdin/output and failure termination waits; no subprocesses in reviewed fixture. Stop on failure; no retry or ad hoc cleanup. Output/stderr collection is from the reviewed local code, not a general untrusted-output limiter.

Portable exact loader smoke tests (Python 3.12.16 on Linux): correct pins reached native fixture, which returned `windows_required` and HOLD; wrong confirmation, same-size byte tamper, extra entry, missing entry, and symlink file each stopped before fixture invocation. No native Windows test or PowerShell syntax/runtime test here. Windows symlink creation may be denied with 1314; the fixture reports `not_tested_privilege`, incomplete/HOLD; do not enable developer mode or elevate.

Copy **only** the contents of this single code block, not the Markdown fences or prose:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-R3-20261218'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $FixtureDir = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-NativeFixture-20261218'
    function Assert-DirectoryChain([string]$Path) {
        for ($Depth = 0; $Depth -lt 24; $Depth++) {
            $Dir = Get-Item -LiteralPath $Path -Force
            if ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -ne [System.IO.DriveType]::Fixed) { throw 'Non-fixed drive; stop' }
            if ($Dir -isnot [System.IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or ($Dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected directory type; stop' }
            $Parent = $Dir.Parent
            if ($null -eq $Parent) { return }
            $Path = $Parent.FullName
        }
        throw 'Directory depth limit; stop'
    }
    function Assert-Pin([string]$Path, [string]$Pin) {
        Assert-DirectoryChain (Split-Path -Parent $Path)
        $Item = Get-Item -LiteralPath $Path -Force
        if ($Item -isnot [IO.FileInfo] -or $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
        if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pin) { throw 'Identity changed; stop' }
    }
    Assert-DirectoryChain $Root
    Assert-Pin $Python '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    if (Test-Path -LiteralPath $FixtureDir) { throw 'Fixture directory exists; stop, no overwrite' }
    if ($Root -notmatch '^[A-Za-z]:\\' -or $Root -match '["\r\n]' -or $Root.EndsWith('\')) { throw 'Unexpected source argument; stop' }
    $Code = @'
import hashlib, itertools, json, os, pathlib, stat, sys, types

PINS = (
    ("authenticode_policy.py", 5412, "316630ad46b33a2468da46078f1ab7ace80024e3433b181a423f8dc0f69424a6"),
    ("authenticode_file_evidence.py", 8736, "0a8c23f81b695ee4186f81335e3daf37e05db94fd5b02deba1ed2e0269245976"),
    ("test_authenticode_file_evidence.py", 6497, "e05c609e5382beb5c162d84ea0ab8c1e30f00183cc65827eff5bdf22f1d72ece"),
    ("authenticode_windows_fixture.py", 7624, "0c620e9ac6dafcd4e0f112331df2d3edc6bd6ed8af2ee631b9444c4794064950"),
)
def main():
    report = dict(decision="HOLD", scope="pinned_synthetic_fixture_loader",
                  source_identity_complete=False, fixture_invoked=False)
    try:
        if len(sys.argv) != 3 or sys.argv[2] != "--confirm-local-synthetic-fixture":
            raise ValueError("confirmation_required")
        root = pathlib.Path(sys.argv[1])
        if not root.is_absolute():
            raise ValueError("path_required")
        for path in (root, *root.parents):
            st = path.lstat()
            if not stat.S_ISDIR(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                raise ValueError("directory_scope")
        if set(p.name for p in itertools.islice(root.iterdir(), 5)) != {n for n, _, _ in PINS}:
            raise ValueError("entry_scope")
        payloads = []
        for name, size, digest in PINS:
            path = root / name
            before = path.lstat()
            if not stat.S_ISREG(before.st_mode) or getattr(before, "st_file_attributes", 0) & 0x400 or before.st_size != size:
                raise ValueError("file_scope")
            with path.open("rb") as f:
                data = f.read(size + 1)
            if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("source_pin")
            payloads.append((name, data))
        report["source_identity_complete"] = True
        for name, data in payloads:
            module_name = name[:-3]
            if module_name in sys.modules:
                raise ValueError("module_collision")
            mod = types.ModuleType(module_name)
            sys.modules[module_name] = mod
            exec(compile(data, name, "exec", dont_inherit=True), mod.__dict__)
        report["fixture_invoked"] = True
        result = sys.modules["authenticode_windows_fixture"].run([sys.argv[2]])
        report["fixture"] = result
        print(json.dumps(report, ensure_ascii=True))
        return 0 if result["fixture_complete"] is True else 2
    except Exception:
        report["reason"] = "loader_stopped"
        print(json.dumps(report, ensure_ascii=True))
        return 2

raise SystemExit(main())
'@
    $Info = New-Object System.Diagnostics.ProcessStartInfo
    $Info.FileName = $Python
    $Info.Arguments = '-I -S -B - "' + $Root + '" --confirm-local-synthetic-fixture'
    $Info.WorkingDirectory = Split-Path -Parent $Python
    $Info.UseShellExecute = $false
    $Info.CreateNoWindow = $true
    $Info.RedirectStandardInput = $true
    $Info.RedirectStandardOutput = $true
    $Info.RedirectStandardError = $true
    $Proc = New-Object System.Diagnostics.Process
    $Proc.StartInfo = $Info
    $Started = $false
    $Stage = 'start'
    $StopReason = 'process_failure'
    try {
        $Timer = [Diagnostics.Stopwatch]::StartNew()
        if (-not $Proc.Start()) { throw 'Process start failed' }
        $Started = $true
        $Output = $Proc.StandardOutput.ReadToEndAsync()
        $ErrorOutput = $Proc.StandardError.ReadToEndAsync()
        $Stage = 'stdin'
        $Write = $Proc.StandardInput.WriteAsync($Code)
        if (-not $Write.Wait(5000)) { $StopReason = 'stdin_timeout'; throw 'Stop' }
        $Proc.StandardInput.Close()
        $Stage = 'wait'
        $Remaining = [int][Math]::Max(0, 60000 - $Timer.ElapsedMilliseconds)
        if (-not $Proc.WaitForExit($Remaining)) { $StopReason = 'process_timeout'; throw 'Stop' }
        $Stage = 'output'
        if (-not $Output.Wait(5000) -or -not $ErrorOutput.Wait(5000)) { $StopReason = 'output_timeout'; throw 'Stop' }
        if ($ErrorOutput.Result.Length -ne 0 -or $Output.Result.Length -gt 8192 -or $Proc.ExitCode -notin @(0,2)) { throw 'Unexpected child output' }
        $Result = $Output.Result | ConvertFrom-Json
        if ($Result.decision -cne 'HOLD' -or $Result.scope -cne 'pinned_synthetic_fixture_loader') { throw 'Unexpected report' }
        [pscustomobject]@{
            decision = 'HOLD'; scope = 'owner_synthetic_windows_fixture'
            process_exit = $Proc.ExitCode; report = $Result
        } | ConvertTo-Json -Depth 8
    } catch {
        $Stopped = $false
        if ($Started) {
            try {
                if (-not $Proc.HasExited) { $Proc.Kill() }
                $Stopped = $Proc.WaitForExit(5000)
            } catch { $Stopped = $false }
        }
        [pscustomobject]@{ decision = 'HOLD'; scope = 'owner_synthetic_windows_fixture'; stopped_at = $Stage; reason = $StopReason; process_started = $Started; process_exit_confirmed = $Stopped } | ConvertTo-Json
    } finally { $Proc.Dispose() }
}
```

Return the JSON only, or the sanitized preflight stop reason. Acceptance requires process_exit=0, loader source_identity_complete=true and fixture_invoked=true; nested fixture scope synthetic_windows_file_fixture_only, decision HOLD, fixture_complete=true, cleanup completed, all ten exact required checks true (native_file_observation, write_denied, delete_denied, retained_identity, write_released, delete_released, unchanged_after_release, hardlink_rejected, reparse_rejected, post_links_observation). All seven authority flags remain false. Any incomplete or timeout is HOLD; do not alter or delete the retained directory. No real signature or provenance verification authorized by a successful fixture. Later native WinVerifyTrust design/verification remains separate. F2 0/3 Google GET and 0/8 actual browser cases, HOLD. Forest-first release, separate NVR release unchanged.
