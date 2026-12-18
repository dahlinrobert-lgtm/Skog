# F1R-A4 — R3 raw Git blob source restaging (2026-12-18)

## Evidence and correction

[#1763](https://github.com/dahlinrobert-lgtm/Skog/pull/1763) merged `5c2e4115d24a128e08d4977c846d80eb236b1281`. UI workflows [PR 50391509728](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50391509728) and [main 50391902194](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50391902194) both completed successfully at run level.

Owner R2 result: existing staging directory contained one expected-name entry, zero unexpected; fixture source size 7624 vs old pin 7625, three remaining files missing, 0 verified, identity incomplete; 0 network/external programs during R2, Python/native false, HOLD. No local hash for that file (R2 stopped at size guard). Preserve original directory, no alteration, deletion or reuse. This observation alone does not establish file authenticity.

Read exact base64 contents of four files from immutable commit `830557ecb0d29d115767f8b021d4cea7bbd65b5a` via GitHub integration; decoded without text conversion. Recomputed Git blob SHA-1 (`blob <length> NUL + bytes`) agrees with GitHub-returned blob SHA for each; computed SHA-256 and length locally. All four prior pins (size AND SHA-256) exactly match these raw bytes **plus one extra LF**. Thus previous pin generation was incorrect, not evidence that local bytes were truncated. Supersede old staging and R2 pins; do not add a newline or accept a modified file. Root cause of the extra LF in the older pin-generation workflow was not independently reconstructed. Correct pins:

| File | Bytes | SHA-256 | Git blob SHA |
|---|---:|---|---|
| authenticode_windows_fixture.py | 7624 | `0c620e9ac6dafcd4e0f112331df2d3edc6bd6ed8af2ee631b9444c4794064950` | `661f236a443b100eda73fb61286ce0677c59116a` |
| authenticode_file_evidence.py | 8736 | `0a8c23f81b695ee4186f81335e3daf37e05db94fd5b02deba1ed2e0269245976` | `f3c0f1e151ddc83b89b59030dd9a6e5be701c705` |
| authenticode_policy.py | 5412 | `316630ad46b33a2468da46078f1ab7ace80024e3433b181a423f8dc0f69424a6` | `12c4b2771be98d13c497353382d7ba03fad23edb` |
| test_authenticode_file_evidence.py | 6497 | `e05c609e5382beb5c162d84ea0ab8c1e30f00183cc65827eff5bdf22f1d72ece` | `32c578c11a7cb50b9c7403827c2e27e150e5070f` |

Total 28269 raw bytes. Local exact-byte portable `test_authenticode_file_evidence`: 23/23 tests passed, including fail-closed outside Windows. No actual Windows native fixture or vendor verification was performed.

## R3 — owner source retrieval only

Run only after review/merge of this correction and successful CI. This is a new bounded four-request staging operation, not a retry into the previous directory. Four exact HTTPS GETs to immutable GitHub source URLs, no redirects/retries, max 16 KiB and 30 s per transfer. No vendor artifacts, Python execution, signature calls or network isolation claim. New directory only; any failure stops and retains that directory and the earlier attempt. Do not retry or remove files. Same observed curl/Python pins as before. Path checks are not atomic race protection. Native Windows PowerShell unavailable for execution or syntax validation in authoring environment.

On the private Windows PC, ordinary PowerShell (not administrator), copy **only the contents of the single code block**:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-R3-20261218'
    $Curl = Join-Path $env:SystemRoot 'System32\curl.exe'
    $Python = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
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
    Assert-Pin $Curl 'c1d74ce1185a4466c7da3bc0727f29f103e8c27b99df219720f58599bad33376'
    Assert-Pin $Python '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
    $Cv = @(& $Curl --disable --version)
    if ($LASTEXITCODE -ne 0 -or $Cv.Count -lt 1 -or $Cv[0] -notmatch '^curl ([0-9]+\.[0-9]+\.[0-9]+) ') { throw 'Curl version unavailable; stop' }
    if ([version]$Matches[1] -lt [version]'8.4.0') { throw 'Curl below transfer-limit minimum; stop' }
    Assert-DirectoryChain (Split-Path -Parent $Root)
    if (Test-Path -LiteralPath $Root) { throw 'Directory already exists; stop, do not overwrite' }
    $Files = [ordered]@{
        'authenticode_windows_fixture.py' = @{ bytes = 7624; sha256 = '0c620e9ac6dafcd4e0f112331df2d3edc6bd6ed8af2ee631b9444c4794064950' }
        'authenticode_file_evidence.py' = @{ bytes = 8736; sha256 = '0a8c23f81b695ee4186f81335e3daf37e05db94fd5b02deba1ed2e0269245976' }
        'authenticode_policy.py' = @{ bytes = 5412; sha256 = '316630ad46b33a2468da46078f1ab7ace80024e3433b181a423f8dc0f69424a6' }
        'test_authenticode_file_evidence.py' = @{ bytes = 6497; sha256 = 'e05c609e5382beb5c162d84ea0ab8c1e30f00183cc65827eff5bdf22f1d72ece' }
    }
    New-Item -ItemType Directory -Path $Root | Out-Null
    Assert-DirectoryChain $Root
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/830557ecb0d29d115767f8b021d4cea7bbd65b5a/skogskoll/tests/browser/'
    $Rows = foreach ($Name in $Files.Keys) {
        Assert-DirectoryChain $Root
        $Dest = Join-Path $Root $Name
        if (Test-Path -LiteralPath $Dest) { throw 'Destination exists; stop' }
        $Status = & $Curl --disable --proto '=https' --max-redirs 0 --noproxy '*' --retry 0 --max-time 30 --max-filesize 16384 --fail --silent --show-error --output $Dest --write-out '%{http_code}' ($Base + $Name)
        if ($LASTEXITCODE -ne 0 -or $Status -ne '200') { throw 'GitHub script retrieval failed; stop' }
        Assert-DirectoryChain $Root
        $Item = Get-Item -LiteralPath $Dest -Force
        if ($Item -isnot [IO.FileInfo] -or $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or $Item.Length -ne $Files[$Name].bytes) { throw 'Unexpected file type or size; stop' }
        Assert-Pin $Dest ($Files[$Name].sha256)
        $After = Get-Item -LiteralPath $Dest -Force
        if ($After -isnot [IO.FileInfo] -or $After.PSIsContainer -or ($After.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or $After.Length -ne $Item.Length -or $After.LastWriteTimeUtc -ne $Item.LastWriteTimeUtc) { throw 'File changed during verification; stop' }
        [pscustomobject]@{ name = $Name; bytes = $Files[$Name].bytes; sha256 = $Files[$Name].sha256; state = 'verified' }
    }
    Assert-DirectoryChain $Root
    $Entries = @(Get-ChildItem -LiteralPath $Root -Force | Select-Object -First 5)
    if ($Entries.Count -ne 4 -or @($Entries | Where-Object { $Files.Keys -cnotcontains $_.Name }).Count -ne 0 -or @($Rows).Count -ne 4) { throw 'Unexpected directory contents; stop' }
    [pscustomobject]@{
        decision = 'HOLD'; scope = 'raw_source_restaging_R3'
        verified_files = 4; source_identity_complete = $true
        github_requests = 4; google_requests = 0; python_executed = $false
        native_fixture_executed = $false; files = @($Rows)
    } | ConvertTo-Json -Depth 4
}
```

Return only JSON or sanitized stop reason. Expect four exact byte identities, zero extra entries, decision HOLD. If complete, separately prepare the native synthetic fixture run with exact re-pins, isolated loader and finite deadline, subject to owner approval. No installation, elevation, trust alterations, WinVerifyTrust, Google (F2 0/3 GET), browser (0/8 actual cases), Azure or F03 access. Forest-first and separate NVR release unchanged.
