# F1R-A4 — Existing staged source file census (R2, 2026-12-18)

**SUPERSEDED (R3): do not run the historical commands below.** The previous four size/SHA-256 pins were calculated on bytes with an extra LF, not the actual Git blobs. See [R3 raw source restaging](SKOGSSIKT_F1R_A4_OWNER_RAW_SOURCE_RESTAGING_20261218.md) for the corrected pins and a separate, new directory. Preserve the old directory unchanged. No fixture execution authorized.

Follow-up to [#1758](https://github.com/dahlinrobert-lgtm/Skog/pull/1758), merged `67ebbff0bf071e3e8632fc1849da364840163f09`. Customer UI workflow PR [50389686935](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50389686935) and main [50390112129](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50390112129) both completed successfully at run level.

The new owner-provided terminal log is a repeat of R1, **not** a source-staging report. Parsed JSON: 17/17 observed chain directories valid/fixed/non-reparse; all 14 non-null raw parent objects omit PSIsContainer. This time `staging_directory_exists=true` (earlier false); zero network requests and external tools executed within the reported census. No staged file names, hashes, sizes or retrieval results were included. The subsequent pasted Markdown/prose produced shell errors; one Invoke-WebRequest binding error does not establish a successful download. The origin and completeness of the existing directory are unknown. Do not retry the download or remove the directory.

R2 is read-only: check the complete existing directory chain and at most five immediate entries (no recursion, unexpected names not printed); hash only the four exact expected ordinary, non-reparse files at expected size; recheck type, size and timestamp after hashing. No writing, network, Python, native fixture or vendor binary execution. The four expected identities are unchanged from immutable #1753 merge `830557ecb0d29d115767f8b021d4cea7bbd65b5a`. No atomic custody or complete provenance claim: observations may race; any later execution must re-pin and use separately reviewed isolation and deadline controls. PowerShell reviewed, not run or syntax-tested on Windows here.

On the private Windows PC, copy **only the contents of the single code block**, not Markdown fences or instructions. Run in ordinary PowerShell, not administrator. Return just the JSON.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Root = Join-Path $env:LOCALAPPDATA 'Skogssikt\F1R-A4-Sources-20261218'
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
    $Files = [ordered]@{
        'authenticode_windows_fixture.py' = @{ bytes = 7625; sha256 = 'ae9f0de218442d1a3c52aa0d2ff00179d1f50bdf72a9e5c93b0d55ad22884377' }
        'authenticode_file_evidence.py' = @{ bytes = 8737; sha256 = '826659391356f37c6d35b9cd0bd1a98b5d7dca0f302f986789a272193240c432' }
        'authenticode_policy.py' = @{ bytes = 5413; sha256 = '509a14dd8c96f8e6004c84aa7e865a261f5d1bbe6befc04e6d48e9303743967d' }
        'test_authenticode_file_evidence.py' = @{ bytes = 6498; sha256 = 'eb6e48993b25d7b02fa0312f0c109702fd127af24f6b158699b9be5bb082efaf' }
    }
    $Stage = 'directory_chain'
    try {
        Assert-DirectoryChain $Root
        $Stage = 'entry_census'
        $Entries = @(Get-ChildItem -LiteralPath $Root -Force | Select-Object -First 5)
        $Unexpected = @($Entries | Where-Object { $Files.Keys -cnotcontains $_.Name }).Count
        $Rows = @()
        if ($Entries.Count -le 4 -and $Unexpected -eq 0) {
            $Stage = 'file_identity'
            $Rows = @(foreach ($Name in $Files.Keys) {
                Assert-DirectoryChain $Root
                if (@($Entries | Where-Object { $_.Name -ceq $Name }).Count -ne 1) {
                    [pscustomobject]@{ name = $Name; state = 'missing_or_ambiguous' }
                    continue
                }
                $Path = Join-Path $Root $Name
                $Item = Get-Item -LiteralPath $Path -Force
                if ($Item -isnot [IO.FileInfo] -or $Item.PSIsContainer -or ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
                    [pscustomobject]@{ name = $Name; state = 'unexpected_type' }
                    continue
                }
                if ($Item.Length -ne $Files[$Name].bytes) {
                    [pscustomobject]@{ name = $Name; state = 'size_mismatch'; bytes = $Item.Length }
                    continue
                }
                $Hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
                Assert-DirectoryChain $Root
                $After = Get-Item -LiteralPath $Path -Force
                if ($After -isnot [IO.FileInfo] -or $After.PSIsContainer -or ($After.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or $After.Length -ne $Item.Length -or $After.LastWriteTimeUtc -ne $Item.LastWriteTimeUtc) {
                    [pscustomobject]@{ name = $Name; state = 'changed_during_check' }
                    continue
                }
                [pscustomobject]@{ name = $Name; bytes = $Item.Length; sha256 = $Hash; state = $(if ($Hash -ceq $Files[$Name].sha256) { 'verified' } else { 'hash_mismatch' }) }
            })
        }
        $Verified = @($Rows | Where-Object { $_.state -ceq 'verified' }).Count
        [pscustomobject]@{
            decision = 'HOLD'; scope = 'existing_staged_file_census'
            network_requests = 0; external_programs_executed = 0
            python_executed = $false; native_fixture_executed = $false
            directory_entries_observed_max5 = $Entries.Count
            unexpected_entries_observed_max5 = $Unexpected
            verified_files = $Verified
            source_identity_complete = ($Entries.Count -eq 4 -and $Unexpected -eq 0 -and $Verified -eq 4)
            files = @($Rows)
        } | ConvertTo-Json -Depth 4
    } catch {
        [pscustomobject]@{ decision = 'HOLD'; scope = 'existing_staged_file_census'; stopped_at = $Stage; network_requests = 0; external_programs_executed = 0; python_executed = $false; native_fixture_executed = $false } | ConvertTo-Json
    }
}
```

Acceptance for advancing to preparation of the separately authorized synthetic native fixture: `source_identity_complete=true`, `verified_files=4`, exactly four immediate entries and zero unexpected; all four file rows match exact size/hash. This demonstrates current observed contents, not historical transfer provenance. If missing, unknown, mismatched, extra, or stop: preserve directory, no overwrite/delete, report and review; no automatic retries. Even on R2 success decision remains HOLD, no vendor acquisition, WinVerifyTrust, installation, elevation, trust changes, Azure/F03, Google (F2 0/3 GET), actual browser (0/8) or customer data. Synthetic fixture run remains separate. Forest-first release sequencing and separate NVR release unchanged.
