# F1R-A4 — native evidence and separate directory-junction fixture (2026-12-18)

## Evidence

[#1778](https://github.com/dahlinrobert-lgtm/Skog/pull/1778) merged `99f8032f67f6bf069e71987321ef6b5d7c81f7f5`. PR [50400323160](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400323160) and main [50400686763](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50400686763) successful at run level. Owner-reported native run: exit 2, source_identity_complete=true, fixture_invoked=true, cleanup=completed, nine checks true (native_file_observation, write_denied, delete_denied, retained_identity, write_released, delete_released, unchanged_after_release, hardlink_rejected, post_links_observation). reparse_rejected=not_tested_privilege; fixture_complete=false, reason=fixture_incomplete, all seven authority flags false, HOLD. This is a partial positive native result; not full success or independently witnessed custody. No privilege/elevation/developer-mode change or retry of original fixture.

## Junction complement, separate from file symlink

A local directory junction is a reparse point, not a file symlink ([Microsoft Win32 hard links/junctions](https://learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions); [PowerShell 5.1 junction example](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/get-childitem?view=powershell-5.1#example-9-get-the-link-target-for-a-junction-point)). Existing native reader checks attributes of **each** path component before opening; test both intermediate junction and terminal directory junction reason reparse_or_missing, with direct positive synthetic PE and post-observation identity. This does not test the original final-file symbolic-link case; never relabel 9/10 as 10/10. A successful complement gives evidence for the directory-junction variant only. Owner may choose this separately after merge and CI, ordinary PowerShell, no admin; if local policy denies creating a junction, stop without changes. No requirement or guarantee that all Windows environments permit the operation.

Use new isolated directory, create only target/alias (junction to target), source pins unchanged, Python pin and exact in-memory module inputs verified before executing reviewed modules, explicit flag, same bounded process wrapper as #1778. The target starts empty; child creates a single synthetic 544-byte PE, not executed. Native junction tag and reported literal target checked before and after the probes. Directory, junction and synthetic file intentionally **retained**; no recursive removal, no automatic cleanup or retry; later cleanup requires separate scoped review. Existing R3 and previous native fixture paths unchanged. No OS-level isolation or atomic path custody claim; Python standard library and OS remain dependencies. No downloads, installs, trust calls, vendor/Google/browser/Azure/F03 or customer data. Portable loader rehearsals on Linux: 3/3 expected outcomes (correct source pins -> windows_required, wrong confirmation and size-preserving tamper stop before invocation). Neither PowerShell nor native junction branch has been run here.

Copy only this code block (not fences or prose), once, in normal PowerShell on private PC:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-R3-20261218'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $FixtureDir = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-JunctionFixture-20261218'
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
    Assert-DirectoryChain (Split-Path -Parent $FixtureDir)
    try {
        New-Item -ItemType Directory -Path $FixtureDir | Out-Null
        Assert-DirectoryChain $FixtureDir
        $Target = Join-Path $FixtureDir 'target'
        $Alias = Join-Path $FixtureDir 'alias'
        New-Item -ItemType Directory -Path $Target | Out-Null
        Assert-DirectoryChain $Target
        if (Test-Path -LiteralPath $Alias) { throw 'Alias exists' }
        New-Item -ItemType Junction -Path $Alias -Target $Target | Out-Null
        $Link = Get-Item -LiteralPath $Alias -Force
        if (($Link.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0 -or $Link.LinkType -ne 'Junction') { throw 'Unexpected link type' }
    } catch {
        [pscustomobject]@{ decision = 'HOLD'; scope = 'owner_junction_windows_fixture'; reason = 'junction_setup_stopped'; custody = 'retained' } | ConvertTo-Json
        return
    }
    $Code = @'
import hashlib, itertools, json, os, pathlib, stat, sys, types

PINS = (
    ("authenticode_policy.py", 5412, "316630ad46b33a2468da46078f1ab7ace80024e3433b181a423f8dc0f69424a6"),
    ("authenticode_file_evidence.py", 8736, "0a8c23f81b695ee4186f81335e3daf37e05db94fd5b02deba1ed2e0269245976"),
    ("test_authenticode_file_evidence.py", 6497, "e05c609e5382beb5c162d84ea0ab8c1e30f00183cc65827eff5bdf22f1d72ece"),
    ("authenticode_windows_fixture.py", 7624, "0c620e9ac6dafcd4e0f112331df2d3edc6bd6ed8af2ee631b9444c4794064950"),
)

def run_junction(report):
    if os.name != "nt":
        report["reason"] = "windows_required"
        return False
    m = sys.modules["authenticode_file_evidence"]
    fixture = sys.modules["test_authenticode_file_evidence"].fixture
    validate = sys.modules["authenticode_windows_fixture"].verify_observation
    case = pathlib.Path(os.environ["LOCALAPPDATA"]) / "Skogssikt" / "F1R-A4-JunctionFixture-20261218"
    target, alias = case / "target", case / "alias"
    for path in (target, *target.parents):
        st = path.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_file_attributes & 0x400:
            raise ValueError("directory_scope")
    if set(p.name for p in itertools.islice(case.iterdir(), 3)) != {"target", "alias"} or any(target.iterdir()):
        raise ValueError("fixture_scope")
    def junction_identity():
        st = alias.lstat()
        if not st.st_file_attributes & 0x400 or st.st_reparse_tag != 0xA0000003:
            raise ValueError("junction_tag")
        link = os.readlink(alias)
        if link.casefold() not in (str(target).casefold(), ("\\\\?\\" + str(target)).casefold()):
            raise ValueError("junction_target")
        return (st.st_dev, st.st_ino, st.st_reparse_tag, link)
    j = junction_identity()
    report["checks"]["junction_tag_and_target"] = True
    file = target / "fixture.bin"
    data = fixture()
    if len(data) != 544:
        raise ValueError("fixture_size")
    digest = hashlib.sha256(data).hexdigest()
    with file.open("xb") as stream:
        if stream.write(data) != len(data):
            raise ValueError("fixture_write")
    args = dict(expected_sha256=digest, expected_bytes=len(data))
    before = m.inspect(str(file), **args)
    validate(before, digest)
    report["checks"]["direct_positive"] = True
    flags = ("native_trust_called", "signature_verified", "provenance_verified",
             "acquisition_allowed", "installation_allowed", "google_requests_allowed",
             "browser_execution_allowed")
    for label, probe in (("ancestor_junction_rejected", alias / file.name),
                         ("final_directory_junction_rejected", alias)):
        result = m.inspect(str(probe), **args)
        if not (result["decision"] == "HOLD" and result["file_observed"] is False
                and result["reason"] == "reparse_or_missing"
                and all(result[k] is False for k in flags)):
            raise ValueError("reparse_not_rejected")
        report["checks"][label] = True
    after = m.inspect(str(file), **args)
    validate(after, digest)
    if before["identity_sha256"] != after["identity_sha256"] or junction_identity() != j:
        raise ValueError("identity_changed")
    report["checks"]["post_observation_unchanged"] = True
    report["junction_complete"] = True
    return True

def main():
    report = dict(decision="HOLD", scope="pinned_junction_fixture_loader",
                  source_identity_complete=False, fixture_invoked=False,
                  junction_complete=False, checks={}, custody='retained',
                  final_file_symlink_tested=False)
    try:
        if len(sys.argv) != 3 or sys.argv[2] != "--confirm-local-junction-fixture":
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
        complete = run_junction(report)
        print(json.dumps(report, ensure_ascii=True))
        return 0 if complete else 2
    except Exception:
        report["reason"] = "loader_stopped"
        print(json.dumps(report, ensure_ascii=True))
        return 2

raise SystemExit(main())
'@
    $Info = New-Object System.Diagnostics.ProcessStartInfo
    $Info.FileName = $Python
    $Info.Arguments = '-I -S -B - "' + $Root + '" --confirm-local-junction-fixture'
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
        if ($Result.decision -cne 'HOLD' -or $Result.scope -cne 'pinned_junction_fixture_loader') { throw 'Unexpected report' }
        [pscustomobject]@{
            decision = 'HOLD'; scope = 'owner_junction_windows_fixture'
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
        [pscustomobject]@{ decision = 'HOLD'; scope = 'owner_junction_windows_fixture'; stopped_at = $Stage; reason = $StopReason; process_started = $Started; process_exit_confirmed = $Stopped } | ConvertTo-Json
    } finally { $Proc.Dispose() }
}
```

Return JSON or sanitized stop reason. Expect decision HOLD, process_exit=0, source_identity_complete=true, fixture_invoked=true, junction_complete=true; five checks true (junction_tag_and_target, direct_positive, ancestor_junction_rejected, final_directory_junction_rejected, post_observation_unchanged), custody retained, final_file_symlink_tested=false. Any failure remains HOLD; preserve directory. Original file-symlink coverage and real Authenticode not completed. F2 Google 0/3 and browser 0/8, HOLD. Forest-first release, separate NVR release unchanged.
