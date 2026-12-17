# Norrbotten mark candidate – bounded geometry-prefix census

Run only after green CI and merge. Class inventory succeeded: exactly 418949 objects in 17 observed code/name pairs. Provider Mark documentation and prior synthetic mapping match; glacier and unknown remain distinct. Class counts are not area. New tool verifies exact observed counts and the candidate archive/member SHA and CRC, schema, then reads a bounded geometry prefix for each mark object (up to 49 bytes plus BLOB size/type; SQLite may internally read full BLOB, 64 MiB BLOB cap). Validates selected GPKG header/WKB root properties only. No full WKB decode, geometric validity, area, geographic boundary, pixel, coverage or customer release; no raw geometry exported. Zero anomalies means limited header checks passed, NOT that geometries are valid. Nonzero issue counts return a sanitized aggregate result with exit 2, never success. No implicit increases. Same private temporary copy and cleanup on normal completion, free space member + 1 GiB (recommend 3 GB), 240s scan deadline and 50M SQLite VM operations. Abnormal process termination can leave a unique private copy. No new geodata fetch, source writes or cloud; initial public code download needed. Existing five support scripts pinned to #1614 merge; new source fetched from main with exact SHA-256 pin. No pip packages needed.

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
        'Skogssikt\Topografi50-headers-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/e3ef247514173d793e06e16a7f5b2aa5dcc5a36a/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
        'topografi50_local_mark_schema.py' = '5e4269e0d0414cd8cd6eb9c28da948a8d3625e7f9f094ae8011ce9f79a239d74'
        'topografi50_local_mark_headers.py' = '50b1d9d5ab4012c809070e2305615ae3bdc386bfef9f42576807a6265614c486'
    }
    foreach ($Name in $Pins.Keys) {
        $Uri = $Base + $Name
        if ($Name -eq 'topografi50_local_mark_headers.py') {
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/main/scripts/' + $Name
        }
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_headers --confirm-local-norrbotten-mark-header-census $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Header census blocked; do not bypass' }
    }
    finally { Pop-Location }
}
```

Return only final aggregate JSON whether status local_norrbotten_mark_header_census_complete, local_norrbotten_mark_header_anomalies, or failed_closed. No raw geometry, path or credentials. Next stage full geometry validation and independent geographic reference after reviewing this evidence; no national expansion or customer publication.
