# Norrbotten mark candidate – bounded local CRC (2026-12-17)

Prerequisites: merged CRC implementation and green CI, previous owner-local inventory completed on original `mark_ln25.zip`, local fixed non-sync folder as in [inventory runbook](SATMOSAIK_NORRBOTTEN_LOCAL_RUN_20261217.md). Owner-reported exact 496,204,873 bytes, candidate SHA-256 `9d7a6000151b5e8b6455b43bd3f272a66d3b84b3a64cc68965db4aae14194b83`, one file/GPKG candidate, 1,105,272,832 declared expanded bytes. No independently verified supplier checksum or geographic content. The CRC tool refuses anything outside this pin. It verifies the complete readable member against the ZIP CRC in bounded 1 MiB reads, with no disk extraction, no SQLite access, no credentials or network calls during inventory. The initial fetch of four public code files requires GitHub access. Existing three code files use prior immutable commit; new CRC code is fetched from main after merge and pinned by exact SHA-256 to these staged bytes. If future main changes the file, the pin intentionally fails closed. Code hash pins are content integrity, not a signature. No new packages. Use trusted Windows and Python 3.12. Keep OneDrive copy private.

## Run only after green CI and merge

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Zip = Join-Path $env:LOCALAPPDATA 'Skogssikt\Topografi50-Norrbotten\mark_ln25.zip'
    $File = Get-Item -LiteralPath $Zip
    if ($File.PSIsContainer -or $File.Length -ne 496204873) {
        throw 'Candidate size mismatch'
    }
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Topografi50-crc-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/d336edb00c943dbdda28bfff1a3cd20e247004bf/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
    }
    foreach ($Name in $Pins.Keys) {
        $Uri = $Base + $Name
        if ($Name -eq 'topografi50_local_mark_crc.py') {
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/main/scripts/' + $Name
        }
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_crc --confirm-local-norrbotten-mark-crc $Zip
        if ($LASTEXITCODE -ne 0) { throw 'CRC review failed; do not bypass' }
    }
    finally { Pop-Location }
}
```

Return aggregate JSON only. Expected status `local_norrbotten_mark_candidate_crc_complete` with `zip_crc_verified=true`, `member_bytes_read=1105272832` and both pinned hashes equal. Original ZIP unchanged, temporary code directory retained. Do not send archives, paths, credentials or raw member content. No GeoPackage validity, schema, geography or rights claim. A failure is not permission to repair or extract the source. Next gate: separately approve bounded local temporary member copy and read-only GeoPackage schema/class census.
