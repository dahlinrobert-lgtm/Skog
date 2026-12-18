## F1R-A4 source staging on the private Windows PC (2026-12-18)

**SUPERSEDED (R3): do not run the historical commands below.** The previous four size/SHA-256 pins were calculated on bytes with an extra LF, not the actual Git blobs. See [R3 raw source restaging](SKOGSSIKT_F1R_A4_OWNER_RAW_SOURCE_RESTAGING_20261218.md) for the corrected pins and a separate, new directory. Preserve the old directory unchanged. No fixture execution authorized.

**R2 update:** A later owner R1 report shows the staging directory now exists; its contents are unverified. Do not rerun this download while it exists. First use the [read-only staged file census](SKOGSSIKT_F1R_A4_OWNER_STAGED_FILE_CENSUS_20261218.md). The historical steps below are retained.

R1 correction: the source staging block below supersedes the original; use this corrected block only. Owner step only after merged #1753 and CI success. No vendor artifacts, code execution or local fixture invocation; four exact repository-source HTTPS GETs only, 16 KiB per response, no retries or redirects, 30 s maximum each; no network isolation claim. Run once in ordinary Windows PowerShell, not administrator, on the private PC. New directory only; any failure stops and retains evidence, do not overwrite or delete. Hash check on previously observed Python and curl; Python not run. Parent/reparse checks are not atomic race protection. Native Windows PowerShell unavailable in the authoring environment; reviewed command, not executed or syntax-tested on Windows. Official curl limit semantics: https://curl.se/docs/manpage.html (8.4.0+ required). Source content and exact sizes independently rehashed from immutable merge commit 830557ecb0d29d115767f8b021d4cea7bbd65b5a: 28,273 bytes total, all four prior pins match.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-20261218'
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
        if ($Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Unexpected file type; stop' }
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
        'authenticode_windows_fixture.py' = @{ bytes = 7625; sha256 = 'ae9f0de218442d1a3c52aa0d2ff00179d1f50bdf72a9e5c93b0d55ad22884377' }
        'authenticode_file_evidence.py' = @{ bytes = 8737; sha256 = '826659391356f37c6d35b9cd0bd1a98b5d7dca0f302f986789a272193240c432' }
        'authenticode_policy.py' = @{ bytes = 5413; sha256 = '509a14dd8c96f8e6004c84aa7e865a261f5d1bbe6befc04e6d48e9303743967d' }
        'test_authenticode_file_evidence.py' = @{ bytes = 6498; sha256 = 'eb6e48993b25d7b02fa0312f0c109702fd127af24f6b158699b9be5bb082efaf' }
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
        Assert-Pin $Dest ($Files[$Name].sha256)
        if ((Get-Item -LiteralPath $Dest).Length -ne $Files[$Name].bytes) { throw 'Script size mismatch; stop' }
        [pscustomobject]@{ name = $Name; bytes = $Files[$Name].bytes; sha256 = $Files[$Name].sha256; state = 'verified' }
    }
    [pscustomobject]@{
        decision = 'HOLD'; scope = 'source_staging_only'
        github_requests = 4; google_requests = 0; python_executed = $false
        native_fixture_executed = $false; files = @($Rows)
    } | ConvertTo-Json -Depth 4
}
```

Return only the final JSON (or sanitized stop reason). A successful source staging reports four verified files and HOLD, Python and native fixture false. Do not execute the files yet. A separately reviewed, explicitly authorized local execution with re-pinned Python/source, isolated loader and finite process deadline follows only after reviewing the staging result. No elevation, symlink privilege changes, installations, WinVerifyTrust or Google requests. F2 0/3 GET, 0/8 actual browser cases, HOLD.

## R1 — directory metadata diagnostic after source staging stopped

[#1755](https://github.com/dahlinrobert-lgtm/Skog/pull/1755) merged. Owner-reported first attempt stopped in Assert-DirectoryChain with "Unexpected directory type; stop", before source retrieval; no final JSON. Exact component unknown. A .NET DirectoryInfo.Parent object may not carry provider-added PSIsContainer; real reparse point, missing or non-directory also possible. Do not remove any guard, rerun staging, delete anything, elevate, or modify Windows. The later errors after copying Markdown fences/prose are unrelated to the staging gate. Copy only the contents of the PowerShell code block below, not the fences or explanatory text. R1 only reads metadata for three named chains; no absolute paths or usernames printed, no tool or file execution, no writes. Windows syntax/runtime not tested in authoring environment.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Targets = [ordered]@{
        curl_parent = Join-Path $env:SystemRoot 'System32'
        python_parent = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312'
        staging_parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
    }
    $Rows = foreach ($Label in $Targets.Keys) {
        $Path = $Targets[$Label]
        $Depth = 0
        while ($null -ne $Path -and $Depth -lt 24) {
            try {
                $Item = Get-Item -LiteralPath $Path -Force
                $Parent = $Item.Parent
                [pscustomobject]@{
                    chain = $Label
                    depth = $Depth
                    provider_container = ($Item.PSIsContainer -eq $true)
                    dotnet_directory = ($Item -is [System.IO.DirectoryInfo])
                    reparse = (($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0)
                    fixed_drive = ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot($Path)).DriveType -eq [System.IO.DriveType]::Fixed)
                    parent_exists = ($null -ne $Parent)
                    parent_provider_property = $(if ($null -ne $Parent) { $null -ne $Parent.PSObject.Properties['PSIsContainer'] } else { $null })
                }
                if ($null -eq $Parent) { break }
                $Path = $Parent.FullName
                $Depth++
            } catch {
                [pscustomobject]@{ chain = $Label; depth = $Depth; state = 'metadata_unavailable' }
                break
            }
        }
    }
    [pscustomobject]@{
        decision = 'HOLD'
        scope = 'directory_metadata_only'
        network_requests = 0; tools_executed = 0
        staging_directory_exists = (Test-Path -LiteralPath (Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-20261218'))
        rows = @($Rows)
    } | ConvertTo-Json -Depth 4
}
```

Return the JSON. If any real reparse point or non-fixed drive appears, HOLD; if the directory metadata is valid but .NET parent lacks provider property, prepare a narrow provider re-read fix, not a bypass. No downloads or local fixture run authorized by R1.

## R1 result and narrow correction

Owner reported 17 directory observations (curl 3, Python 8, staging parent 6): all provider_container and dotnet_directory true, reparse false, fixed_drive true; all 14 non-null raw parent objects lack PSIsContainer. No network or tool executions, staging directory absent. This directly supports the provider-property mismatch, not an actual observed reparse point. Correct the first staging block by fetching each ancestor through Get-Item anew using Parent.FullName, requiring both DirectoryInfo and provider container, fixed drive and no reparse on every level, with fail-closed 24-level cap. All source URLs, size/hash pins, no-overwrite and transfer limits unchanged. Native PowerShell not available for local execution or syntax validation; owner R1 evidence is positive for the revised traversal, not proof of the complete corrected download. Await corrected staging report; no native fixture or vendor acquisition authorized.
