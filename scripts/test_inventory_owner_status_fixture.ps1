# Only owned disposable CI files; never accepts an external report or path.
param([switch]$EmitReceipt, [switch]$EmitParityMatrix, [switch]$EmitReadParityMatrix, [switch]$EmitNativeSyntheticReceipt,
      [ValidateSet('uncovered','mixed','observed','hardlink')][string]$EmitSupervisedReadCase)
$singleCase=$PSBoundParameters.ContainsKey('EmitSupervisedReadCase')
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'inventory-local-storage-residency-candidate.ps1')
. (Join-Path $PSScriptRoot 'inventory-local-storage-status-candidate.ps1')
. (Join-Path $PSScriptRoot 'inventory-local-storage-adapter-candidate.ps1')
. (Join-Path $PSScriptRoot 'inventory-owner-status-receipt-candidate.ps1')
Add-Type -Path (Join-Path $PSScriptRoot 'inventory-owner-report-reader-candidate.cs')
# Fixed public synthetic data only. No path, external report, raw payload
# output or owner entrypoint; bounded ASCII stdin from existing hosted test.
if ($EmitNativeSyntheticReceipt) {
    if ($EmitReceipt -or $EmitParityMatrix -or $EmitReadParityMatrix -or $singleCase -or
        $env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_OS -cne 'Windows' -or -not $env:RUNNER_TEMP) {
        throw 'Native synthetic receipt requires disposable hosted Windows CI and exclusive mode.'
    }
    $chars=New-Object 'char[]' 5465
    $count=[Console]::In.ReadBlock($chars,0,$chars.Length)
    if ($count -ne 5464) { throw 'Native synthetic frame length mismatch.' }
    $text=[string]::new($chars,0,$count)
    [byte[]]$raw=[Convert]::FromBase64String($text)
    if ($raw.Length -ne 4096 -or [Convert]::ToBase64String($raw) -cne $text) {
        throw 'Native synthetic frame mismatch.'
    }
    $sha=[Security.Cryptography.SHA256]::Create()
    try { $digest=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($digest -cnotin @('e02a8396e4053adfc8e8b7651f673f411696e65113f808bb24cce07a66d85fdc','1f417cea554762ecda4917c1381fb6dc94bc853b87e64f3f6e8ee34fb4c085c6')) {
        throw 'Native synthetic digest mismatch.'
    }
    $bindings=@(for ($i=0; $i -lt 3; $i++) {
        [pscustomobject]@{
            dataset_alias=@('boden_property','planned_harvest','completed_harvest')[$i]
            root_id=@(('a'*64),('b'*64),('c'*64))[$i]
            relative_path='synthetic-fixture\item-'+$i+'.zip'
        }
    })
    $now='2026-12-21T08:00:00Z'
    $receipt=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $raw -Bindings $bindings -NowUtc $now
    if ($receipt.decision -cne 'candidate') { throw 'Native synthetic projection denied.' }
    # The existing strict scanner must still refuse ambiguity at this seam.
    $encoding=[System.Text.UTF8Encoding]::new($false,$true)
    $offset=0
    if ($raw[0] -eq 239) { $offset=3 }
    $json=$encoding.GetString($raw,$offset,$raw.Length-$offset)
    foreach ($mutation in @(('{"schema_version":"2.1",'+$json.Substring(1)),
                           ('{"SCHEMA_VERSION":"2.1",'+$json.Substring(1)),
                           ($json+'{}'))) {
        $denied=New-InventoryOwnerStatusReceiptCandidate -ReportBytes ($encoding.GetBytes($mutation)) -Bindings $bindings -NowUtc $now
        if ($denied.decision -cne 'HOLD' -or $denied.byte_count -ne 0 -or
            $null -ne $denied.sha256 -or $null -ne $denied.base64) { throw 'Native synthetic ambiguity accepted.' }
    }
    ConvertTo-Json -InputObject $receipt -Depth 3 -Compress
    return
}

# Fixed synthetic matrix at the byte-to-receipt seam. The separate read
# mode additionally exercises the EXISTING exact-reader on owned CI files;
# neither mode claims the shared FTPS-native reader or Job is qualified.
if ($EmitParityMatrix -or $EmitReadParityMatrix -or $singleCase) {
    if ($EmitReceipt -or ($EmitParityMatrix -and $EmitReadParityMatrix) -or
        ($singleCase -and ($EmitParityMatrix -or $EmitReadParityMatrix)) -or
        $env:GITHUB_ACTIONS -cne 'true' -or -not $env:RUNNER_TEMP) {
        throw 'Parity matrix requires disposable hosted CI and exclusive mode.'
    }
    function Test-OwnedReadParity([byte[]]$Raw, $Bindings, $ReferenceReceipt, [bool]$TestHardlink) {
        # Create a unique owned fixture directory; never overwrite existing
        # files. Two fixed synthetic .json files and, in hardlink
        # mode only, one temporary alias per encoding.
        $dir=Join-Path ([System.IO.Path]::GetTempPath()) ('inventory-read-matrix-'+[guid]::NewGuid().ToString('N'))
        $dir=$dir.Substring(0,1).ToUpperInvariant()+$dir.Substring(1)
        if (Test-Path -LiteralPath $dir) { throw 'Read parity directory exists.' }
        $null=New-Item -ItemType Directory -Path $dir -ErrorAction Stop
        $owned=@()
        try {
            foreach ($variant in @('plain','bom')) {
                [byte[]]$expected=$Raw
                if ($variant -ceq 'bom') { $expected=[byte[]](@(239,187,191)+$Raw) }
                $path=Join-Path $dir ('report-'+$variant+'.json')
                $stream=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                $owned+=@($path)
                try { $stream.Write($expected,0,$expected.Length) } finally { $stream.Dispose() }
                if ($TestHardlink) {
                    # Positive control before linking the exact same valid report.
                    [byte[]]$beforeLink=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate($path)
                    if ([Convert]::ToBase64String($beforeLink) -cne [Convert]::ToBase64String($expected)) {
                        throw 'Identity fixture positive control mismatch.'
                    }
                    $aliasPath=Join-Path $dir ('alias-'+$variant+'.json')
                    if (Test-Path -LiteralPath $aliasPath) { throw 'Identity fixture alias exists.' }
                    # Both names are created in the fresh owned CI directory.
                    # Never use Force or accept a caller-provided path.
                    $null=New-Item -ItemType HardLink -Path $aliasPath -Target $path -ErrorAction Stop
                    $owned+=@($aliasPath)
                    if ((Get-Item -LiteralPath $aliasPath -ErrorAction Stop).Length -ne $expected.Length) {
                        throw 'Identity fixture alias size mismatch.'
                    }
                    foreach ($linkedPath in @($path,$aliasPath)) {
                        $denied=$false
                        try { $null=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate($linkedPath) }
                        catch {
                            if ($_.Exception.GetBaseException().Message -cne 'report_reader_hold') { throw }
                            $denied=$true
                        }
                        if (-not $denied) { throw 'Identity fixture accepted a linked report.' }
                    }
                    Remove-Item -LiteralPath $aliasPath -ErrorAction Stop
                    $owned=@($owned | Where-Object { $_ -cne $aliasPath })
                    if (Test-Path -LiteralPath $aliasPath) { throw 'Identity fixture alias cleanup failed.' }
                    # Same report must be accepted after the second name is gone.
                }
                [byte[]]$observed=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate($path)
                if ($observed.Length -ne $expected.Length -or
                    [Convert]::ToBase64String($observed) -cne [Convert]::ToBase64String($expected)) {
                    throw 'Owned read parity byte mismatch.'
                }
                $fromRead=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $observed -Bindings $Bindings -NowUtc '2026-12-21T08:00:00Z'
                if ($fromRead.decision -cne 'candidate' -or
                    $fromRead.byte_count -ne $ReferenceReceipt.byte_count -or
                    $fromRead.sha256 -cne $ReferenceReceipt.sha256 -or
                    $fromRead.base64 -cne $ReferenceReceipt.base64) {
                    throw 'Owned read parity receipt mismatch.'
                }
            }
        } finally {
            # No recursive deletion and no deletion of a pre-existing file.
            foreach ($path in $owned) { Remove-Item -LiteralPath $path -ErrorAction Stop }
            Remove-Item -LiteralPath $dir -ErrorAction Stop
        }
        # Return only the receipt actually projected from the last exact read,
        # after both encodings matched the reference and cleanup succeeded.
        return $fromRead
    }
    $matrixAliases=@('boden_property','planned_harvest','completed_harvest')
    $rootIds=@(('a'*64),('b'*64),('c'*64))
    $matrixEncoding=[System.Text.UTF8Encoding]::new($false,$true)
    $cases=@(foreach ($a in 0..2) {
        foreach ($b in 0..2) {
            foreach ($c in 0..2) {
                $states=@($a,$b,$c)
                if ($singleCase) {
                    $key=$states -join ','
                    $selected=@{uncovered='0,0,0';mixed='0,1,2';observed='2,2,2';hardlink='0,1,2'}
                    if ($key -cne $selected[$EmitSupervisedReadCase]) { continue }
                }
                # Retain an unrelated complete empty root even when none of
                # the three target scopes is covered.
                $matrixRoots=@([pscustomobject]@{root_id=('d'*64);status='complete';error_count=0;file_count=0})
                $matrixRows=@()
                $matrixBindings=@()
                for ($i=0; $i -lt 3; $i++) {
                    $name='synthetic-fixture\item-'+$i+'.zip'
                    $id=$rootIds[$i]
                    $matrixBindings += [pscustomobject]@{dataset_alias=$matrixAliases[$i];root_id=$id;relative_path=$name}
                    if ($states[$i] -gt 0) {
                        $count=0
                        if ($states[$i] -eq 2) { $count=1 }
                        $matrixRoots += [pscustomobject]@{root_id=$id;status='complete';error_count=0;file_count=$count}
                        if ($count -eq 1) {
                            $matrixRows += [pscustomobject]@{root_id=$id;relative_path=$name;size_bytes=10}
                        }
                    }
                }
                $matrixReport=[pscustomobject]@{
                    schema_version='2.1';scan_mode='read-only';generated_at_utc='2026-12-21T07:00:00.1234567Z'
                    inventory_status='complete';discovery_complete=$true;hash_enabled=$false;error_count=0
                    root_count=$matrixRoots.Count;file_count=$matrixRows.Count;roots=$matrixRoots;files=$matrixRows
                }
                $raw=$matrixEncoding.GetBytes(($matrixReport | ConvertTo-Json -Depth 8 -Compress))
                $candidate=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $raw -Bindings $matrixBindings -NowUtc '2026-12-21T08:00:00Z'
                if ($candidate.decision -cne 'candidate') { throw 'Synthetic matrix receipt denied.' }
                if ($EmitReadParityMatrix -or $singleCase) {
                    $fromRead=Test-OwnedReadParity $raw $matrixBindings $candidate ($singleCase -and $EmitSupervisedReadCase -ceq "hardlink")
                    [pscustomobject]@{states=$states;receipt=$fromRead;file_parity=$true}
                } else {
                    [pscustomobject]@{states=$states;receipt=$candidate}
                }
            }
        }
    })
    if ($singleCase) {
        if ($cases.Count -ne 1 -or $cases[0].file_parity -ne $true) {
            throw 'Single owned read case mismatch.'
        }
        ConvertTo-Json -InputObject $cases[0].receipt -Depth 3 -Compress
        return
    }
    if ($cases.Count -ne 27) { throw 'Synthetic matrix case count mismatch.' }
    ConvertTo-Json -InputObject $cases -Depth 6 -Compress
    return
}
function Assert-Hold($result) {
    if ($result.decision -cne 'HOLD' -or $result.byte_count -ne 0 -or
        $null -ne $result.sha256 -or $null -ne $result.base64) { throw 'Fixture did not fail closed.' }
}
function Assert-ReadDenied([string]$path) {
    $denied=$false
    try { $null=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate($path) } catch { $denied=$true }
    if (-not $denied) { throw 'Fixture reader accepted denied path.' }
}
foreach ($attrs in @(0x400,0x1000,0x400000,0x40000,0x800,0x200,0x4000,0x80000,0x100000,0x10000000,0xA0)) {
    if ([InventoryOwnerReportReaderCandidate]::IsOrdinary([uint32]$attrs,$false) -or
        [InventoryOwnerReportReaderCandidate]::IsOrdinary([uint32]($attrs -bor 0x10),$true)) {
        throw 'Fixture accepted unsafe attribute.'
    }
}
foreach ($attrs in @(0x20,0x80,0x2020,0x21)) {
    if (-not [InventoryOwnerReportReaderCandidate]::IsOrdinary([uint32]$attrs,$false)) { throw 'Fixture rejected ordinary attribute.' }
}
foreach ($path in @('relative.json','C:relative.json','\\server\share\a.json','\\?\C:\a.json','C:\dir\..\a.json','C:\a.json:stream','C:\AUX.json','C:\x.\a.json','C:\x \a.json','C:/a.json','C:\SHORT~1\a.json','C:\a.zip')) {
    if ([InventoryOwnerReportReaderCandidate]::IsExactReportPath($path)) { throw 'Fixture accepted ambiguous path.' }
}

# Strict JSON scanner-subset tests: parser only, no report paths or I/O.
$validJson=@(
    '{}',
    '{"a":1,"b":-9223372036854775808,"c":9223372036854775807}',
    '{"a":[true,false,null,{},[]],"b":"escaped \\ \" \/ \b \f \n \r \t","c":"\uD83D\uDE00"}',
    '{"a":{"same":1},"b":{"same":2}}',
    '{"\u0061":1,"b":"\u00e5"}'
)
foreach ($jsonCase in $validJson) {
    if (-not [InventoryStrictReportJsonCandidate]::IsValid($jsonCase)) { throw 'Strict JSON rejected valid fixture.' }
}
$invalidJson=@(
    '', 'null', '[]', '{}{}', '{"a":1,}', '{"a":[1,]}',
    '{"a":1,"a":2}', '{"a":1,"A":2}', '{"a":1,"\u0061":2}',
    '{"a":{"x":1,"X":2}}', '{"a":[{"x":1,"x":2}]}',
    '{"":1}', '{"a-b":1}', '{"a":01}', '{"a":+1}', '{"a":1.0}', '{"a":1e2}',
    '{"a":9223372036854775808}', '{"a":-9223372036854775809}', '{"a":NaN}',
    '{"a":"\uD800"}', '{"a":"\uDC00"}', '{"a":"\uD800\u0041"}',
    '{"a":"\x00"}', '{"a":"\u00XZ"}', '{"a":"unterminated}', '{"a":/*x*/1}',
    ('{"a":"'+[char]10+'"}'), ('{"a":'+('['*17)+'0'+(']'*17)+'}'),
    ('{"a":"'+('x'*32769)+'"}'), ('{"a":['+('0,'*100000)+'0]}')
)
foreach ($jsonCase in $invalidJson) {
    if ([InventoryStrictReportJsonCandidate]::IsValid($jsonCase)) { throw 'Strict JSON accepted denied fixture.' }
}
$maxArray='{"a":['+('0,'*99999)+'0]}'
if (-not [InventoryStrictReportJsonCandidate]::IsValid($maxArray)) { throw 'Strict JSON array boundary rejected.' }
$maxObject='{'+((0..127 | ForEach-Object { '"k'+$_+'":0' }) -join ',')+'}'
if (-not [InventoryStrictReportJsonCandidate]::IsValid($maxObject)) { throw 'Strict JSON object boundary rejected.' }
$oversizeObject='{'+((0..128 | ForEach-Object { '"k'+$_+'":0' }) -join ',')+'}'
if ([InventoryStrictReportJsonCandidate]::IsValid($oversizeObject)) { throw 'Strict JSON object overflow accepted.' }
if (-not $EmitReceipt) { Write-Host ('PASS: strict JSON guard '+($validJson.Count+$invalidJson.Count+3)+' synthetic parser cases.') }

$rootId='a'*64
$now='2026-12-21T08:00:00Z'
$aliases=@('boden_property','planned_harvest','completed_harvest')
$rows=@([pscustomobject]@{ root_id=$rootId; relative_path='private-fixture\one.zip'; size_bytes=10 })
$bindings=@(
    [pscustomobject]@{ dataset_alias=$aliases[0]; root_id=$rootId; relative_path='private-fixture\one.zip' },
    [pscustomobject]@{ dataset_alias=$aliases[1]; root_id=$rootId; relative_path='private-fixture\missing.zip' },
    [pscustomobject]@{ dataset_alias=$aliases[2]; root_id=('b'*64); relative_path='private-fixture\other.zip' }
)
$report=[pscustomobject]@{
    schema_version='2.1'; scan_mode='read-only'; generated_at_utc='2026-12-21T07:00:00.1234567Z'
    inventory_status='complete'; discovery_complete=$true; hash_enabled=$false; error_count=0
    root_count=1; file_count=1; roots=@([pscustomobject]@{root_id=$rootId;status='complete';error_count=0;file_count=1})
    files=$rows
}
$utf8=[System.Text.UTF8Encoding]::new($false,$true)
$encoded=$utf8.GetBytes(($report | ConvertTo-Json -Depth 8 -Compress))
$bom=[byte[]](@(239,187,191)+$encoded)
# Explicit owned directory; never reuse an existing name.
$dir=Join-Path ([System.IO.Path]::GetTempPath()) ('inventory-owner-fixture-'+[guid]::NewGuid().ToString('N'))
$dir=$dir.Substring(0,1).ToUpperInvariant()+$dir.Substring(1)
if (Test-Path -LiteralPath $dir) { throw 'Fixture directory exists.' }
$null=New-Item -ItemType Directory -Path $dir
try {
    $path=Join-Path $dir 'report.json'
    [System.IO.File]::WriteAllBytes($path,$bom)
    $read=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate($path)
    if ([Convert]::ToBase64String($read) -cne [Convert]::ToBase64String($bom)) { throw 'Fixture read mismatch.' }
    $receipt=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $read -Bindings $bindings -NowUtc $now
    if ($receipt.decision -cne 'candidate' -or $receipt.byte_count -gt 8192 -or $receipt.byte_count -lt 1) { throw 'Fixture receipt denied.' }
    $wireBytes=[Convert]::FromBase64String($receipt.base64)
    $sha=[System.Security.Cryptography.SHA256]::Create()
    try { $digest=[BitConverter]::ToString($sha.ComputeHash($wireBytes)).Replace('-','').ToLowerInvariant() } finally { $sha.Dispose() }
    if ($digest -cne $receipt.sha256 -or $wireBytes.Length -ne $receipt.byte_count) { throw 'Fixture byte identity mismatch.' }
    $wire=$utf8.GetString($wireBytes)
    if ($wire -match 'private-fixture|\.zip|root_id|relative_path|[ab]{64}') { throw 'Fixture leaked private identity.' }
    $view=ConvertFrom-Json -InputObject $wire
    if ($view.datasets.Count -ne 3 -or ($view.datasets.reason -join ',') -cne 'residency_evidence_missing,candidate_not_observed,scope_not_covered' -or
        ($view.datasets.status -join ',') -cne 'unknown,unknown,unknown') { throw 'Fixture metadata mismatch.' }
    foreach ($entry in @($view)+@($view.datasets)) {
        if ($entry.file_read_authorized -isnot [bool] -or $entry.file_read_authorized -or
            $entry.physical_residency_verified -isnot [bool] -or $entry.physical_residency_verified) { throw 'Fixture promoted authority.' }
    }
    if (-not $EmitReceipt) {
        # The same bytes must survive the existing strict Python consumer.
        $consumer=Join-Path $PSScriptRoot 'inventory_status_handoff.py'
        $code='import sys,base64,importlib.util; s=importlib.util.spec_from_file_location("handoff",sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); r=m.consume_status(base64.b64decode(sys.argv[2],validate=True),sys.argv[3]); assert r["report_state"]=="metadata_ready" and not r["pilot_authorized"] and [d["candidate_count"] for d in r["datasets"]]==[1,0,None] and all(d["status"]=="unknown" for d in r["datasets"])'
        # Python -c quoting on Windows PowerShell 5.1 is fragile. Pipe this public
        # fixture-only Python program via stdin; arguments are synthetic only.
        $code | python - $consumer $receipt.base64 $now
        if ($LASTEXITCODE -ne 0) { throw 'Fixture consumer rejected receipt.' }
    }
    # Same complete report as the positive test, but with ambiguous keys;
    # neither exact duplicate nor case collision may reach legacy projection.
    $reportJson=$utf8.GetString($encoded)
    foreach ($mutation in @(
        ('{"schema_version":"2.1",'+$reportJson.Substring(1)),
        ('{"SCHEMA_VERSION":"2.1",'+$reportJson.Substring(1)),
        $reportJson.Replace('"size_bytes":10','"size_bytes":10,"\u0073ize_bytes":10'),
        ($reportJson+'{}')
    )) {
        Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes ($utf8.GetBytes($mutation)) -Bindings $bindings -NowUtc $now)
    }
    $plain=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $encoded -Bindings $bindings -NowUtc $now
    if ($plain.base64 -cne $receipt.base64) { throw 'Fixture BOM parity mismatch.' }
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes $read -Bindings $bindings -NowUtc '2026-12-23T08:00:00Z')
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes ([byte[]]@(255,254,1)) -Bindings $bindings -NowUtc $now)
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes ([byte[]]@()) -Bindings $bindings -NowUtc $now)
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes $read -Bindings @($bindings[0],$bindings[0],$bindings[2]) -NowUtc $now)
    $bindings[0].relative_path='PRIVATE-FIXTURE\ONE.ZIP'
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes $read -Bindings $bindings -NowUtc $now)
    $bindings[0].relative_path='private-fixture\one.zip'
    Assert-ReadDenied (Join-Path $dir 'absent.json')
    $locked=[System.IO.File]::Open($path,[System.IO.FileMode]::Open,[System.IO.FileAccess]::Write,[System.IO.FileShare]::None)
    try { Assert-ReadDenied $path } finally { $locked.Dispose() }
    $large=Join-Path $dir 'large.json'
    $stream=[System.IO.File]::Create($large)
    try { $stream.SetLength(16777217) } finally { $stream.Dispose() }
    Assert-ReadDenied $large
    Assert-Hold (New-InventoryOwnerStatusReceiptCandidate -ReportBytes ([byte[]]::new(16777217)) -Bindings $bindings -NowUtc $now)
    if (-not $EmitReceipt) { Write-Host 'PASS: owner report path/attribute denials, exact read, byte seal, Python replay, BOM parity, stale/invalid/binding/size/lock denials.' }
}
finally {
    # Only exact files in the newly owned folder; no recursive delete.
    foreach ($name in @('report.json','large.json')) {
        $p=Join-Path $dir $name
        if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p -Force }
    }
    Remove-Item -LiteralPath $dir
}

# Export only after the owned fixture cleanup succeeded. In this mode the parent
# performs Python consumer replay; no nested Python process is launched.
if ($EmitReceipt) { $receipt | ConvertTo-Json -Depth 3 -Compress }
