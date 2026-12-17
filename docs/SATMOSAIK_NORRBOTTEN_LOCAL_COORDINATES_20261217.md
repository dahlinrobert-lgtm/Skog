# Norrbotten mark candidate – bounded full WKB structure census

After green CI and merge only. Owner-reported #1616 header census: all 418,949 mark rows had XY envelope headers, zero header issues, maximum BLOB 354,370 bytes. This next standard-library-only scan reads each complete geometry, checks nested polygon/ring counts, byte order, finite XY, closed rings, exact envelope-coordinate equality and complete consumption; exact observed class counts, archive/member SHA and CRC remain pinned. No GEOS, nonzero-area validity, self-intersection, coverage, coordinate reference authority, SQLite integrity check, area or supplier authentication. A closed degenerate ring may pass; this is structural only. No raw coordinates/IDs exported. Eight-row reads, exact observed maximum geometry BLOB plus SQLite length cap, scan deadline 1200 seconds and 50M SQLite VM operations; progress every 25,000 rows. Deadline applies to scan, not extraction/hash or an OS-level process timeout. Same temporary private copy and member+1 GiB free-space requirement (recommend at least 3 GB), no raw source writes and no new provider fetch. Normal cleanup, abrupt termination can leave private scratch. No package installation. Initial pinned public script downloads only.

## Run after green CI and merge

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Zip = Join-Path $env:LOCALAPPDATA 'Skogssikt\Topografi50-Norrbotten\mark_ln25.zip'
    $File = Get-Item -LiteralPath $Zip
    if ($File.PSIsContainer -or $File.Length -ne 496204873) {
        throw 'Candidate size mismatch'
    }
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Topografi50-coordinates-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/dd18c617a72e47224c4e7edb5be064a3de8a090a/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
        'topografi50_local_mark_schema.py' = '5e4269e0d0414cd8cd6eb9c28da948a8d3625e7f9f094ae8011ce9f79a239d74'
        'topografi50_local_mark_headers.py' = '50b1d9d5ab4012c809070e2305615ae3bdc386bfef9f42576807a6265614c486'
        'topografi50_local_mark_coordinates.py' = '072abcd49c02acef0fe2e20e3dbe0abb614efe6d3410fe3038f8ca799b531f7a'
    }
    foreach ($Name in $Pins.Keys) {
        $Uri = $Base + $Name
        if ($Name -eq 'topografi50_local_mark_coordinates.py') {
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/main/scripts/' + $Name
        }
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_coordinates --confirm-local-norrbotten-mark-coordinate-census $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Coordinate census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Return the final JSON (including anomaly or failed_closed status), no coordinates, credentials or paths. No topology or area/reference acceptance from this test. Next: review aggregate, then separately prepare verified GEOS runtime and per-feature topology/area QA; later independent administrative scope and partition coverage.
