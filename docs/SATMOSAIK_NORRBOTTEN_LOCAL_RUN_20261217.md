# Norrbotten Topografi 50: owner-local original mark ZIP inventory (2026-12-17)

This runbook uses the three already-merged Python files from `d336edb00c943dbdda28bfff1a3cd20e247004bf` only. Corrected PR #1604 CI is green: Linux 109/110 (Windows-only skip), Windows 13/14 (POSIX-only skip), Snapshot and customer UI successful. Owner attests original Geotorget file `mark_ln25.zip`, county 25, shown as 473.2 MB and updated 2026-10-17. This is not independently verified supplier bytes/checksum or geographic content. The existing private OneDrive copy is not accessible to the connector. Do not make a public share or upload the ZIP to GitHub. No new Geotorget order or transfer is needed for this step.

## 1. Prepare private local data copy

On the owner's trusted, quiescent Windows machine, in PowerShell:

```powershell
$Data = Join-Path $env:LOCALAPPDATA 'Skogssikt\Topografi50-Norrbotten'
New-Item -ItemType Directory -Path $Data -Force | Out-Null
explorer.exe $Data
```

Copy the existing original file from a local Downloads folder or save the existing private OneDrive copy into the opened folder with the exact name `mark_ln25.zip`. Preserve the original and do not extract. Do not run against OneDrive placeholders/sync location, external/network drives or reparse points. Confirm folder is on a fixed local drive and not synced. If supplier exact byte count is available separately, compare it to the local length before proceeding; the rounded UI figure must not be used as an exact length. A separate copy of the small delivery metadata `uttag_ln25.json` can be retained privately by owner if desired for later review, but is not required or accessed by this run.

## 2. Fetch only pinned source and run read-only inventory

No repository clone or extra Python packages required. Python 3.12 must already be installed (`py -3.12`). The commands create a unique local code directory separate from the archive, retrieve only the three named source files, compare exact SHA-256 prior to executing, and use the exact observed local length explicitly. No Lantmäteriet credentials, no network requests from the inventory implementation, no automatic archive downloads, no ZIP member data reads/CRC, no extraction or source writes. The initial code fetch needs network to public GitHub; if desired disconnect network after the three hashes match, before starting Python. Stop if a hash or inventory check fails; do not bypass it. A SHA match against these published pins is a code-byte integrity check rather than a signature or proof of a trusted host.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $Data = Join-Path $env:LOCALAPPDATA 'Skogssikt\Topografi50-Norrbotten'
    $Zip = Join-Path $Data 'mark_ln25.zip'
    $File = Get-Item -LiteralPath $Zip
    if ($File.PSIsContainer -or $File.Length -le 0 -or $File.Length -gt 1GB) {
        throw 'Invalid local candidate file size or type'
    }
    $Bytes = $File.Length.ToString([Globalization.CultureInfo]::InvariantCulture)
    $Code = Join-Path $env:LOCALAPPDATA (
        'Skogssikt\Topografi50-code-' + [guid]::NewGuid().ToString('N')
    )
    $Scripts = Join-Path $Code 'scripts'
    New-Item -ItemType Directory -Path $Code | Out-Null
    New-Item -ItemType Directory -Path $Scripts | Out-Null
    $Base = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/d336edb00c943dbdda28bfff1a3cd20e247004bf/scripts/'
    $Pins = [ordered]@{
        'topografi50_local_mark_inventory.py' = '3f39319fa9b7c2aa535138b0d7fb3a1d577728df1f403e53e58eb0c96072ad4a'
        'topografi50_national_mark_acquisition.py' = '0de1b1a51e9222d804feaf16c6812f6192ce2b8880b048afc75e212b707eccef'
        'topografi50_geotorget_metadata_probe.py' = '3e776f161c0b81e6cf526461d92646a1f3fd97bac03359b31f1aed6b99b3c2bf'
    }
    foreach ($Name in $Pins.Keys) {
        $Dest = Join-Path $Scripts $Name
        Invoke-WebRequest -UseBasicParsing -Uri ($Base + $Name) -OutFile $Dest
        $Actual = (Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash
        if ($Actual -ne $Pins[$Name]) { throw "Code SHA-256 mismatch: $Name" }
    }
    Push-Location -LiteralPath $Code
    try {
        & py -3.12 -E -S -B -m scripts.topografi50_local_mark_inventory `
            --confirm-local-norrbotten-mark-inventory --expected-bytes $Bytes $Zip
        if ($LASTEXITCODE -ne 0) { throw 'Inventory failed; do not bypass' }
    }
    finally { Pop-Location }
}
```

The unique script directory is left intact for audit; no deletion. If exact supplier bytes are independently known, compare them before execution. The `--expected-bytes` above is the observed local file length, not an independent supplier size.

## 3. Return only aggregate JSON

The expected final status is `local_norrbotten_mark_candidate_inventory_complete` (or `failed_closed` on refusal). Paste only the final JSON result or failure reason, not the path, original archive, account details, download links or credentials. Record the observed exact size, two matching SHA reads, ZIP central-directory member count, GPKG filename-candidate count and declared expanded bytes. `zip_crc_verified`, `geopackage_contents_verified`, `county_scope_verified`, `supplier_delivery_identity_verified`, `supplier_checksum_verified` and `accepted_reference` remain false. A successful result permits reviewing the next gate, not claiming land/water quality or starting an extraction. No geodata/customer publication, national expansion or new order.

## Validation

Source pins recomputed from GitHub byte content, with corresponding Git blob hashes matching the merged commit. Three-file isolated invocation with `-E -S -B` tested on Linux using a synthetic 132-byte ZIP: success with one GPKG filename candidate; wrong-size invocation denied with `local_size_mismatch`. The PowerShell wrapper itself has not been executed on the owner's Windows machine; only the underlying Windows implementation was tested via GitHub CI. Actual data requires owner-local run.
