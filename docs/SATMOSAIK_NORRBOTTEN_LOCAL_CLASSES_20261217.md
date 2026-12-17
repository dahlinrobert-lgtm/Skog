# Norrbotten mark candidate – bounded class-pair census

Run only after green CI and merge. Owner-reported schema census completed: mark MULTIPOLYGON, EPSG:3006 declared, class columns objekttypnr MEDIUMINT and objekttyp TEXT(255). This gate reads only these two values from mark, counting exact pairs and nulls, not selecting geometry, identifiers, dates or other feature tables. Max 5,000,000 rows, 256 pairs, 120s class deadline and 50M VM operations; refusal on limits, no partial success. Counts are not area totals or evidence of land/water semantics. Keep all data local. Recheck candidate exact archive SHA/CRC and member SHA-256; same temporary copy, free disk >= member plus 1 GiB (recommend 3 GB), read-only and cleanup boundaries as previous schema run. Abrupt termination may leave uniquely created private topo50-schema-* copy. No source modifications, cloud storage, new order, supplier credentials, pip packages, output of raw features or geography. Initial fetch of six public code files requires GitHub. Previous dependencies pinned to #1612 merge; new source from main verified against SHA-256 before execution; changes fail closed. No mapping inferred. Use trusted Windows and Python 3.12.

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
        'Skogssikt\Topografi50-classes-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/472e40138346e61ca8d2f71a040ac592e98a3735/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
        'topografi50_local_mark_crc.py' = 'c89d769ae143458456bcf7ce7029b4a8fbc84cf866e65985d71c7087bac4e379'
        'topografi50_local_mark_schema.py' = '5e4269e0d0414cd8cd6eb9c28da948a8d3625e7f9f094ae8011ce9f79a239d74'
        'topografi50_local_mark_classes.py' = '9a16da5e62ec56aa1b9c27eb39dc2f96aa21e365139c72a431c758f88095fb07'
    }
    foreach ($Name in $Pins.Keys) {
        $Uri = $Base + $Name
        if ($Name -eq 'topografi50_local_mark_classes.py') {
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/main/scripts/' + $Name
        }
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_classes --confirm-local-norrbotten-mark-class-census $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Class census failed; do not bypass' }
    }
    finally { Pop-Location }
}
```

Return aggregate JSON only (status local_norrbotten_mark_class_census_complete, class_pairs with counts, null counts, feature_rows_read, temporary_cleanup_complete). No raw features or paths. No supplier authentication, land/water mapping, geometry/coverage verification, customer release or national expansion. Failure is a blocker, not permission to increase limits automatically.
