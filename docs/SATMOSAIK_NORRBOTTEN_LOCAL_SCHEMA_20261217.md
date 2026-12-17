# Norrbotten mark candidate – bounded temporary GeoPackage metadata census

Only after green CI and merge of this implementation. Owner-local CRC run succeeded (CRC32 310b3284, pinned archive SHA-256 and length 496204873, expanded member 1105272832 bytes). This is not supplier identity or geographic validation. Use the same private original, outside OneDrive sync on fixed local disk. Explicit confirmation permits a temporary copy of the sole GPKG member only, not a persistent extracted data store. Free disk must be at least 2,179,014,656 bytes (member plus 1 GiB reserve). Prefer at least 3 GB free. No new geodata download, no upload, no credentials. The read-only SQLite inspection reports metadata and field definitions, never feature rows, class values, raw geometry, or an integrity check. Normal cleanup removes the uniquely created temp directory, not the original. Abrupt termination or cleanup failure could leave a private temp copy (prefix topo50-schema-); do not automatically delete unrelated files. Local trusted workstation only, not a sandbox against hostile binaries. Initial fetch of public source files requires GitHub access. Previously merged supporting files are pinned to #1610 merge; new source from main verified against exact SHA-256, changes fail closed. No pip packages needed.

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
        'Skogssikt\Topografi50-schema-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/1a080cdc212328a04767f1e7223f8ff35e2ae181/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
        'topografi50_local_mark_schema.py' = '5e4269e0d0414cd8cd6eb9c28da948a8d3625e7f9f094ae8011ce9f79a239d74'
    }
    foreach ($Name in $Pins.Keys) {
        $Uri = $Base + $Name
        if ($Name -eq 'topografi50_local_mark_schema.py') {
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/main/scripts/' + $Name
        }
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_schema --confirm-local-norrbotten-mark-schema $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Schema review failed; do not bypass' }
    }
    finally { Pop-Location }
}
```

Return metadata JSON only. Expected status local_norrbotten_mark_schema_census_complete, schema_census_verified true, temporary_cleanup_complete true, feature_rows_read 0; feature table list and declared CRS/column details. No absolute path, raw geodata or account identifiers. The first 100 bytes must indicate modern GPKG and rollback mode; a refusal is not proof of corruption, and must not be bypassed. Data classification, SQLite full integrity, actual geographic coverage and customer release remain blocked. 
