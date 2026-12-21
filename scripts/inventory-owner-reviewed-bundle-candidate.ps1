# Inert owner acquisition/preflight candidate. Import defines functions only.
# No report input, no automatic acquisition, no execution of acquired code.
function Get-InventoryOwnerBundleManifestCandidate {
    $json=@'
[
  {
    "name": "inventory-local-storage-adapter-candidate.ps1",
    "bytes": 3344,
    "sha256": "44f0e1f7b24a34218801703fb6503b1d8a02dc766ab165f1e573eb3c165d9828"
  },
  {
    "name": "inventory-local-storage-residency-candidate.ps1",
    "bytes": 3418,
    "sha256": "aa4ad76a23b41c405f1086e80f8345876f07b5613ff6fa7d578671d5bc6d12f7"
  },
  {
    "name": "inventory-local-storage-status-candidate.ps1",
    "bytes": 10334,
    "sha256": "729b5c0c187e995821e898aa60a1894346b9344d75ff4450a8e470ae853ee185"
  },
  {
    "name": "inventory-owner-report-reader-candidate.cs",
    "bytes": 14053,
    "sha256": "fdf2cf7583dc09a4aa094593e7b4ef058c92b7fd719f85fff5c746a0436e253d"
  },
  {
    "name": "inventory-owner-status-receipt-candidate.ps1",
    "bytes": 5434,
    "sha256": "1351b89faa5d84b6b9bca713349b3f407c7e0790b5332349b1d169476a4132b0"
  },
  {
    "name": "inventory_owner_pinned_worker_candidate.py",
    "bytes": 7805,
    "sha256": "f17596fcffa7f27e9cf349dbb318d6c421b82f29320fc6fd31c1babff4c77cb6"
  },
  {
    "name": "inventory_owner_watchdog_candidate.py",
    "bytes": 8617,
    "sha256": "a5c2682b5a9a14944888f1b46f203172d16e70556e73be830de3871e8540366e"
  },
  {
    "name": "inventory_status_handoff.py",
    "bytes": 6692,
    "sha256": "5d01cc6cb93aa076c9e7d30b515af1973c015481407787f2661a5e3255450248"
  }
]
'@
    [pscustomobject]@{ revision='261e857ab3c24148fe165f427b0abe18a360f750'; files=(ConvertFrom-Json -InputObject $json) }
}
function Test-InventoryOwnerBundleBytesCandidate {
    param([AllowNull()][object]$Files)
    try {
        $manifest=Get-InventoryOwnerBundleManifestCandidate
        if ($Files -isnot [System.Collections.IDictionary] -or $Files.Count -ne $manifest.files.Count) { return $false }
        $sha=[System.Security.Cryptography.SHA256]::Create()
        try {
            foreach ($entry in $manifest.files) {
                if (@($Files.Keys) -cnotcontains $entry.name) { return $false }
                $raw=$Files[$entry.name]
                if ($raw -isnot [byte[]] -or $raw.Length -ne $entry.bytes) { return $false }
                $digest=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()
                if ($digest -cne $entry.sha256) { return $false }
            }
        } finally { $sha.Dispose() }
        return $true
    } catch { return $false }
}

# Conservative ordinary fixed-local path guard for public code/runtime only.
# Metadata observations are not a race-proof no-hydration guarantee.
function Test-InventoryOwnerOrdinaryDirectoryCandidate {
    param([string]$Path)
    try {
        if ($Path -cnotmatch '\A[A-Z]:\\(?:[^\\]+(?:\\[^\\]+)*)?\z' -or
            $Path.Length -gt 220 -or [IO.Path]::GetFullPath($Path) -cne $Path) { return $false }
        if ([IO.DriveInfo]::new($Path.Substring(0,3)).DriveType -ne [IO.DriveType]::Fixed) { return $false }
        $current=$Path.Substring(0,3)
        $parts=@()
        if ($Path.Length -gt 3) { $parts=$Path.Substring(3).Split([char]92) }
        foreach ($part in @('')+@($parts)) {
            if ($part -ne '') {
                if ($part -match '[/:*?"<>|~\x00-\x1f]' -or $part.EndsWith('.') -or
                    $part.EndsWith(' ') -or $part -match '(?i)^OneDrive(?:\b|$)' -or
                    $part -match '(?i)^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') { return $false }
                $current=Join-Path $current $part
            }
            $item=Get-Item -LiteralPath $current -Force -ErrorAction Stop
            $attrs=[long]$item.Attributes
            if ($item -isnot [IO.DirectoryInfo] -or
                ($attrs -band 0x10) -eq 0 -or ($attrs -band (-bnot 0x20b7)) -ne 0) { return $false }
        }
        return $true
    } catch { return $false }
}
function Read-InventoryOwnerCodeBytesCandidate {
    param([string]$Path,[int]$MaxBytes)
    # This is public code or executable observation, never a report reader.
    if ($MaxBytes -lt 1 -or $MaxBytes -gt 67108864) { throw 'code_preflight_hold' }
    $parent=[IO.Path]::GetDirectoryName($Path)
    if (-not (Test-InventoryOwnerOrdinaryDirectoryCandidate $parent)) { throw 'code_preflight_hold' }
    $item=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    $attr=[long]$item.Attributes
    if ($item -isnot [IO.FileInfo] -or $attr -eq 0 -or ($attr -band (-bnot 0x20a7)) -ne 0 -or
        $item.Length -lt 1 -or $item.Length -gt $MaxBytes) { throw 'code_preflight_hold' }
    $size=$item.Length
    $stamp=$item.LastWriteTimeUtc
    $stream=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    try {
        if ($stream.Length -ne $size) { throw 'code_preflight_hold' }
        $raw=[byte[]]::new([int]$size)
        $offset=0
        while ($offset -lt $raw.Length) {
            $count=$stream.Read($raw,$offset,$raw.Length-$offset)
            if ($count -le 0) { throw 'code_preflight_hold' }
            $offset+=$count
        }
        if ($stream.ReadByte() -ne -1) { throw 'code_preflight_hold' }
        $after=Get-Item -LiteralPath $Path -Force -ErrorAction Stop
        if ($after.Length -ne $size -or $after.LastWriteTimeUtc -ne $stamp -or
            [long]$after.Attributes -ne $attr) { throw 'code_preflight_hold' }
        return ,$raw
    } finally { $stream.Dispose() }
}

# No execution of the selected runtime binaries. Their hashes are observations,
# not independent trust pins or a runtime identity attestation.
function Invoke-InventoryOwnerBundlePreflightCandidate {
    [CmdletBinding()]
    param([switch]$ApprovedCodeOnly,[string]$BundleDirectory,[string]$PythonExe,[string]$PowerShellExe)
    $result=[ordered]@{ decision='HOLD'; reason='code_preflight_hold'; verified_code_files=0
        python_sha256=$null; powershell_sha256=$null; report_reads=0; launches=0; pilot_authorized=$false }
    try {
        if (-not $ApprovedCodeOnly -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
            -not (Test-InventoryOwnerOrdinaryDirectoryCandidate $BundleDirectory) -or
            [IO.Path]::GetFileName($PythonExe) -cne 'python.exe' -or
            [IO.Path]::GetFileName($PowerShellExe) -cne 'powershell.exe') { return [pscustomobject]$result }
        $manifest=Get-InventoryOwnerBundleManifestCandidate
        $files=@{}
        foreach ($entry in $manifest.files) {
            $files[$entry.name]=Read-InventoryOwnerCodeBytesCandidate (Join-Path $BundleDirectory $entry.name) $entry.bytes
        }
        if (-not (Test-InventoryOwnerBundleBytesCandidate $files)) { return [pscustomobject]$result }
        $result.verified_code_files=$manifest.files.Count
        $sha=[Security.Cryptography.SHA256]::Create()
        try {
            $python=Read-InventoryOwnerCodeBytesCandidate $PythonExe 67108864
            $ps=Read-InventoryOwnerCodeBytesCandidate $PowerShellExe 67108864
            $result.python_sha256=[BitConverter]::ToString($sha.ComputeHash($python)).Replace('-','').ToLowerInvariant()
            $result.powershell_sha256=[BitConverter]::ToString($sha.ComputeHash($ps)).Replace('-','').ToLowerInvariant()
        } finally { $sha.Dispose() }
        $result.decision='candidate'; $result.reason='code_bytes_and_runtime_hashes_observed'
    } catch { $result.decision='HOLD'; $result.reason='code_preflight_hold'; $result.python_sha256=$null; $result.powershell_sha256=$null }
    return [pscustomobject]$result
}

# Separately approved one-shot public-code acquisition. No automatic retries,
# redirects, credentials, proxy, cookies, data files, execution or overwrite.
function New-InventoryOwnerReviewedBundleCandidate {
    [CmdletBinding()]
    param([switch]$ApprovedPublicCodeAcquisition)
    $result=[ordered]@{ decision='HOLD'; reason='acquisition_not_approved'; requests=0
        verified_code_files=0; written_code_files=0; report_reads=0; launches=0; pilot_authorized=$false }
    if (-not $ApprovedPublicCodeAcquisition) { return [pscustomobject]$result }
    $client=$null; $cancel=$null
    try {
        if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) { throw 'acquisition_hold' }
        $manifest=Get-InventoryOwnerBundleManifestCandidate
        $root=$env:LOCALAPPDATA
        if (-not (Test-InventoryOwnerOrdinaryDirectoryCandidate $root)) { throw 'acquisition_hold' }
        $dest=Join-Path $root ('Skogssikt-InventoryOwner-'+$manifest.revision.Substring(0,12))
        if (Test-Path -LiteralPath $dest) { throw 'acquisition_hold' }
        Add-Type -AssemblyName System.Net.Http -ErrorAction Stop
        $handler=[Net.Http.HttpClientHandler]::new()
        $handler.AllowAutoRedirect=$false; $handler.UseCookies=$false; $handler.UseProxy=$false
        $handler.UseDefaultCredentials=$false
        $client=[Net.Http.HttpClient]::new($handler)
        $cancel=[Threading.CancellationTokenSource]::new(120000)
        $files=@{}
        foreach ($entry in $manifest.files) {
            $cancel.Token.ThrowIfCancellationRequested()
            $uri='https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/'+$manifest.revision+'/scripts/'+$entry.name
            $result.requests++
            $response=$client.GetAsync($uri,[Net.Http.HttpCompletionOption]::ResponseHeadersRead,$cancel.Token).GetAwaiter().GetResult()
            try {
                if ([int]$response.StatusCode -ne 200 -or
                    ($null -ne $response.Content.Headers.ContentLength -and $response.Content.Headers.ContentLength -ne $entry.bytes)) { throw 'acquisition_hold' }
                $stream=$response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
                try {
                    $raw=[byte[]]::new($entry.bytes); $offset=0
                    while ($offset -lt $raw.Length) {
                        $n=$stream.ReadAsync($raw,$offset,$raw.Length-$offset,$cancel.Token).GetAwaiter().GetResult()
                        if ($n -le 0) { throw 'acquisition_hold' }
                        $offset+=$n
                    }
                    $extra=[byte[]]::new(1)
                    if ($stream.ReadAsync($extra,0,1,$cancel.Token).GetAwaiter().GetResult() -ne 0) { throw 'acquisition_hold' }
                    $files[$entry.name]=$raw
                } finally { $stream.Dispose() }
            } finally { $response.Dispose() }
        }
        if (-not (Test-InventoryOwnerBundleBytesCandidate $files)) { throw 'acquisition_hold' }
        $result.verified_code_files=$manifest.files.Count
        $cancel.Token.ThrowIfCancellationRequested()
        if (-not (Test-InventoryOwnerOrdinaryDirectoryCandidate $root) -or (Test-Path -LiteralPath $dest)) { throw 'acquisition_hold' }
        $null=New-Item -ItemType Directory -Path $dest -ErrorAction Stop
        if (-not (Test-InventoryOwnerOrdinaryDirectoryCandidate $dest)) { throw 'acquisition_hold' }
        foreach ($entry in $manifest.files) {
            $cancel.Token.ThrowIfCancellationRequested()
            $out=[IO.File]::Open((Join-Path $dest $entry.name),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
            try { $out.Write($files[$entry.name],0,$entry.bytes) } finally { $out.Dispose() }
            $result.written_code_files++
        }
        $cancel.Token.ThrowIfCancellationRequested()
        $result.decision='candidate'; $result.reason='verified_public_code_written'
    } catch { $result.decision='HOLD'; $result.reason='acquisition_failed_or_partial_no_retry' }
    finally { if ($null -ne $client) { $client.Dispose() }; if ($null -ne $cancel) { $cancel.Dispose() } }
    return [pscustomobject]$result
}
