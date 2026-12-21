# Windows-hosted CI only. No path parameter and no actual inventory read.
$ErrorActionPreference = "Stop"
if ($env:GITHUB_ACTIONS -cne "true" -or -not $env:RUNNER_TEMP) {
    throw "Native directory fixture requires the disposable Windows CI runner."
}
. (Join-Path $PSScriptRoot "inventory-local-storage-residency-candidate.ps1")
. (Join-Path $PSScriptRoot "inventory-local-storage-status-candidate.ps1")
. (Join-Path $PSScriptRoot "inventory-local-storage-adapter-candidate.ps1")
Add-Type -Path (Join-Path $PSScriptRoot "inventory-native-directory-fixture.cs")
$count = [InventoryNativeDirectoryFixture]::RunParserTests()
if ($count -ne 11) { throw "Native parser fixture count mismatch." }
$observations = @([InventoryNativeDirectoryFixture]::RunOwnedFixture())
if ($observations.Count -ne 3) { throw "Native observation count mismatch." }
$names = @("fixture-a.bin", "fixture-b.bin", "fixture-c.bin")
$aliases = @("boden_property", "planned_harvest", "completed_harvest")
$lengths = @(0,3,7)
$root = "a" * 64
$at = "2026-12-20T20:00:00Z"
$rows = @()
$bindings = @()
$evidence = @()
for ($i = 0; $i -lt 3; $i++) {
    $item = $observations[$i]
    if ($item.Ordinal -ne $i -or $item.Length -ne $lengths[$i] -or
        $item.LastWriteUtc -cne "2025-01-02T03:04:05.0000000Z") {
        throw "Native synthetic metadata mismatch."
    }
    $rows += [pscustomobject]@{
        root_id=$root; relative_path=$names[$i]; size_bytes=$item.Length
        last_write_time_utc=$item.LastWriteUtc
    }
    $bindings += [pscustomobject]@{
        dataset_alias=$aliases[$i]; root_id=$root; relative_path=$names[$i]
    }
    $evidence += [pscustomobject]@{
        root_id=$root; relative_path=$names[$i]; size_bytes=$item.Length
        last_write_time_utc=$item.LastWriteUtc; report_generated_at_utc=$at
        attributes=$item.Attributes; attribute_source="directory_enumeration"; fixed_local_volume=$true
    }
}
$report = [pscustomobject]@{
    schema_version="2.1"; scan_mode="read-only"; generated_at_utc=$at
    inventory_status="complete"; discovery_complete=$true; hash_enabled=$false
    error_count=0; root_count=1; file_count=3
    roots=@([pscustomobject]@{ root_id=$root; status="complete"; file_count=3; error_count=0 })
    files=$rows
}
function Assert-NoAuthority($result) {
    if ($result.report_state -cne "metadata_ready" -or @($result.datasets).Count -ne 3) {
        throw "Native projection structure mismatch."
    }
    foreach ($entry in @($result) + @($result.datasets)) {
        if ($entry.file_read_authorized -isnot [bool] -or $entry.file_read_authorized -or
            $entry.physical_residency_verified -isnot [bool] -or $entry.physical_residency_verified) {
            throw "Unexpected authority or proof."
        }
    }
    $json = $result | ConvertTo-Json -Depth 6 -Compress
    if ($json -match 'fixture-[abc]|\.bin|relative_path|root_id|[a]{64}|RUNNER_TEMP') {
        throw "Synthetic path metadata leaked."
    }
}
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $evidence -NowUtc $at
Assert-NoAuthority $r
if (@($r.datasets | Where-Object { $_.status -cne "local_candidate_hint" -or $_.candidate_count -ne 1 -or -not $_.scope_covered }).Count -ne 0) {
    throw "Native ordinary-attribute projection mismatch."
}
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $null -NowUtc $at
Assert-NoAuthority $r
if (@($r.datasets | Where-Object { $_.status -cne "unknown" -or $_.reason -cne "residency_evidence_missing" }).Count -ne 0) {
    throw "Missing native observations promoted."
}
$evidence[0].attribute_source = "fileinfo_attributes"
$r = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $evidence -NowUtc $at
Assert-NoAuthority $r
if ($r.datasets[0].status -cne "unknown" -or $r.datasets[0].reason -cne "attribute_source_unverified" -or
    $r.datasets[1].status -cne "local_candidate_hint") {
    throw "Unverified observation source was accepted."
}
Write-Host "PASS: 11 bounded native-buffer parser cases; 3 synthetic directory observations, 3 projection cases; no child-file query or read authorization."

# Reuse actual owned native observations; only their test clock/report is synthetic.
$evidence[0].attribute_source = "directory_enumeration"
$batch = [pscustomobject]@{
    schema_version="inventory-observation-candidate-1"
    report_generated_at_utc=$at
    observed_at_utc="2026-12-20T19:55:00Z"
    rows=$evidence
}
$before = $report | ConvertTo-Json -Depth 10 -Compress
$expected = New-InventoryStatusProjectionCandidate -Report $report -Bindings $bindings -EvidenceRows $evidence -NowUtc $at
$result = Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $bindings -ObservationBatch $batch -NowUtc $at
Assert-NoAuthority $result
if (($result | ConvertTo-Json -Depth 10 -Compress) -cne ($expected | ConvertTo-Json -Depth 10 -Compress)) {
    throw "Adapter changed native projection."
}
function Assert-AdapterHeld($result, [string]$reason) {
    if ($result.report_state -cne "unknown" -or $result.reason -cne $reason -or
        @($result.datasets).Count -ne 3 -or $result.file_read_authorized -or $result.physical_residency_verified) {
        throw "Adapter expected HOLD."
    }
    foreach ($entry in $result.datasets) {
        if ($entry.status -cne "unknown" -or $entry.reason -cne $reason -or
            $entry.file_read_authorized -or $entry.physical_residency_verified -or $entry.scope_covered -or
            $null -ne $entry.candidate_count) { throw "Adapter promoted a denied batch." }
    }
    if (($result | ConvertTo-Json -Depth 6 -Compress) -match 'fixture-[abc]|\.bin|relative_path|root_id|[a]{64}|private-canary') {
        throw "Adapter leaked bytes or identifiers."
    }
}
Assert-AdapterHeld (Invoke-InventoryStatusAdapterCandidate -Report $report -Bindings $bindings -ObservationBatch $batch -NowUtc $at) "adapter_disabled"
Assert-AdapterHeld (Invoke-InventoryStatusAdapterCandidate -Enabled "true" -Report $report -Bindings $bindings -ObservationBatch $batch -NowUtc $at) "adapter_disabled"
$cases = @(
    @{ reason="invalid_observation_batch"; mutate={ param($b) $b.schema_version="private-canary" } },
    @{ reason="invalid_observation_batch"; mutate={ param($b) $b.rows=@($b.rows)+@($b.rows[0]) } },
    @{ reason="observation_batch_time_mismatch"; mutate={ param($b) $b.report_generated_at_utc="2026-12-19T20:00:00Z" } },
    @{ reason="observation_batch_time_mismatch"; mutate={ param($b) $b.observed_at_utc="2026-12-20T19:54:59.9999999Z" } },
    @{ reason="observation_batch_time_mismatch"; mutate={ param($b) $b.observed_at_utc="2026-12-20T20:00:01Z" } },
    @{ reason="observation_batch_time_mismatch"; mutate={ param($b) $b.observed_at_utc=$null } },
    @{ reason="invalid_evidence_set"; mutate={ param($b) $b.rows[1]=$b.rows[0] } }
)
foreach ($case in $cases) {
    $copy = $batch | ConvertTo-Json -Depth 10 | ConvertFrom-Json
    & $case.mutate $copy
    Assert-AdapterHeld (Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $bindings -ObservationBatch $copy -NowUtc $at) $case.reason
}
$copy = $batch | ConvertTo-Json -Depth 10 | ConvertFrom-Json
$copy.rows[0].size_bytes = 999
$result = Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $bindings -ObservationBatch $copy -NowUtc $at
Assert-NoAuthority $result
if ($result.datasets[0].reason -cne "residency_evidence_mismatch" -or $result.datasets[0].status -cne "unknown" -or
    $result.datasets[1].status -cne "local_candidate_hint") { throw "Row mismatch not suppressed." }
$result = Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $bindings -NowUtc $at
Assert-NoAuthority $result
if (@($result.datasets | Where-Object { $_.reason -cne "residency_evidence_missing" -or $_.status -cne "unknown" }).Count -ne 0) {
    throw "Legacy report was promoted."
}
Assert-AdapterHeld (Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $bindings -ObservationBatch $batch -NowUtc "2026-12-22T08:00:01Z") "stale_report"
if (($report | ConvertTo-Json -Depth 10 -Compress) -cne $before) { throw "Adapter altered original report." }
Write-Host "PASS: 13 synthetic opt-in adapter cases, native observation parity, legacy schema and no authority."

# Cross-runtime replay of the actual synthetic adapter outputs only.
function Read-SyntheticHandoff($projection, [string]$referenceUtc) {
    $payload = $projection | ConvertTo-Json -Depth 10 -Compress
    # Verify the serialized fixture has the intended exact top-level shape.
    $decoded = $payload | ConvertFrom-Json
    $keys = @($decoded.PSObject.Properties.Name | Sort-Object) -join ","
    if ($keys -cne "datasets,file_read_authorized,max_age_hours,observed_at_utc,physical_residency_verified,reason,report_state,schema_version") {
        throw "Synthetic producer JSON top-level fields mismatch."
    }
    if ($decoded.schema_version -cne "status-candidate-1" -or $decoded.report_state -cne "metadata_ready" -or
        $decoded.reason -cne "fresh_complete_declared_scope" -or $decoded.max_age_hours -ne 36 -or @($decoded.datasets).Count -ne 3) {
        throw "Synthetic producer JSON ready structure mismatch."
    }
    if ($projection.observed_at_utc -cne "2026-12-20T20:00:00.0000000Z" -or
        -not $payload.Contains('"observed_at_utc":"2026-12-20T20:00:00.0000000Z"') -or
        $decoded.file_read_authorized -isnot [bool] -or $decoded.file_read_authorized -or
        $decoded.physical_residency_verified -isnot [bool] -or $decoded.physical_residency_verified) {
        throw "Synthetic producer JSON timestamp or authority mismatch."
    }
    $i = 0
    foreach ($row in $decoded.datasets) {
        $rowKeys = @($row.PSObject.Properties.Name | Sort-Object) -join ","
        if ($rowKeys -cne "candidate_count,dataset_alias,file_read_authorized,physical_residency_verified,reason,scope_covered,status") {
            throw "Synthetic producer JSON row fields mismatch."
        }
        if ($row.candidate_count -ne 1 -or $row.scope_covered -isnot [bool] -or -not $row.scope_covered -or
            $row.file_read_authorized -isnot [bool] -or $row.file_read_authorized -or
            $row.physical_residency_verified -isnot [bool] -or $row.physical_residency_verified) {
            throw "Synthetic producer JSON row semantics mismatch."
        }
        if ($row.dataset_alias -cne $aliases[$i] -or -not (
            ($row.status -ceq "local_candidate_hint" -and $row.reason -ceq "ordinary_fixed_volume_metadata") -or
            ($row.status -ceq "unknown" -and $row.reason -ceq "residency_evidence_missing"))) {
            throw "Synthetic producer JSON native status or reason mismatch."
        }
        $i++
    }
    if ($payload -match 'fixture-[abc]|\.bin|relative_path|root_id|[a]{64}|private-canary') {
        throw "Synthetic producer disclosed fixture identity."
    }
    # Avoid Windows PowerShell's native text pipeline completely. Feed the
    # actual serialized projection as exact UTF-8 bytes over the child pipe.
    # This is CI fixture transport only, not a production runner.
    if ($referenceUtc -cnotmatch '\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?Z\z') {
        throw "Synthetic reference time format mismatch."
    }
    $encoding = [System.Text.UTF8Encoding]::new($false, $true)
    $bytes = $encoding.GetBytes($payload)
    if ($bytes.Length -lt 1 -or $bytes.Length -gt 8192) { throw "Synthetic producer byte budget mismatch." }
    $script = Join-Path $PSScriptRoot "inventory_status_handoff.py"
    if ($script.Contains('"')) { throw "Unexpected fixture script path." }
    $start = [System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $start.Arguments = '"' + $script + '" ' + $referenceUtc
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $start.StandardOutputEncoding = $encoding
    $start.StandardErrorEncoding = $encoding
    $process = [System.Diagnostics.Process]::new()
    $process.StartInfo = $start
    $started = $false
    try {
        # On .NET Framework the process stdin writer can use Console.InputEncoding
        # at construction. Prevent a preamble before writing the raw bytes.
        $previousEncoding = [Console]::InputEncoding
        try {
            [Console]::InputEncoding = $encoding
            $started = $process.Start()
        } finally {
            [Console]::InputEncoding = $previousEncoding
        }
        if (-not $started) { throw "Synthetic consumer failed to start." }
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $pipe = $process.StandardInput.BaseStream
        try {
            $pipe.Write($bytes, 0, $bytes.Length)
            $pipe.Flush()
        } finally {
            # Close the raw stream, not the text writer (no encoding/preamble).
            $pipe.Close()
        }
        if (-not $process.WaitForExit(10000)) {
            $process.Kill()
            throw "Synthetic consumer exceeded fixture wait budget."
        }
        if ($process.ExitCode -ne 0 -or -not $stdout.Wait(1000) -or -not $stderr.Wait(1000) -or
            $stderr.Result.Length -ne 0) { throw "Synthetic consumer failed." }
        $received = $stdout.Result.TrimEnd([char[]]@([char]13,[char]10))
        if ($received.Length -lt 1 -or $received.Length -gt 8192 -or $received -match '[\r\n]') {
            throw "Synthetic consumer expected one bounded JSON line."
        }
    } finally {
        if ($started -and -not $process.HasExited) { $process.Kill() }
        $process.Dispose()
    }
    $view = $received | ConvertFrom-Json
    if ($view.schema_version -cne "inventory-handoff-candidate-1" -or $view.pilot_authorized -isnot [bool] -or $view.pilot_authorized) {
        throw "Unexpected consumer schema or authorization."
    }
    foreach ($entry in @($view) + @($view.datasets)) {
        if ($entry.file_read_authorized -isnot [bool] -or $entry.file_read_authorized -or
            $entry.physical_residency_verified -isnot [bool] -or $entry.physical_residency_verified) {
            throw "Consumer promoted metadata."
        }
    }
    if ($received -match 'fixture-[abc]|\.bin|relative_path|root_id|[a]{64}|private-canary') {
        throw "Consumer disclosed fixture identity."
    }
    # Keep wire bytes (ASCII JSON emitted by Python) separately from the decoded
    # object: PowerShell JSON date decoding can change the timestamp type/format.
    if ($view.reason -ceq "handoff_invalid_payload") {
        # All input fields above are validated against the fixed, public CI
        # fixture schema/value allowlist. No real report or identity is here.
        Write-Host ("Synthetic producer JSON only: " + $payload)
    }
    return [pscustomobject]@{ view=$view; wire=$received }
}
function Assert-ReadyHandoff($replay, $projection) {
    $view = $replay.view
    if ($view.report_state -cne "metadata_ready") {
        # Only known constant consumer denial reasons may appear in CI logs.
        $reason = $view.reason
        if ($reason -is [string] -and @("handoff_invalid_payload","handoff_invalid_reference_time","handoff_stale_report","handoff_future_report","handoff_unavailable") -ccontains $reason) {
            throw ("Synthetic consumer denied expected ready state: " + $reason)
        }
        throw "Synthetic consumer denied expected ready state."
    }
    if ($view.reason -cne "fresh_complete_declared_scope" -or @($view.datasets).Count -ne 3 -or $view.max_age_hours -ne 36) {
        throw "Synthetic consumer ready schema mismatch."
    }
    # Python emits compact JSON. Check the original timestamp token exactly,
    # without coercion/truncation of the seventh fractional digit or timezone.
    if ($projection.observed_at_utc -isnot [string] -or $projection.observed_at_utc -cnotmatch '\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{7}Z\z') {
        throw "Synthetic producer timestamp format mismatch."
    }
    $token = '"observed_at_utc":"' + $projection.observed_at_utc + '"'
    if (-not $replay.wire.Contains($token)) { throw "Synthetic consumer wire timestamp mismatch." }
}
$replay = Read-SyntheticHandoff $expected $at
Assert-ReadyHandoff $replay $expected
$view = $replay.view
for ($i=0; $i -lt 3; $i++) {
    if ($view.datasets[$i].dataset_alias -cne $expected.datasets[$i].dataset_alias -or
        $view.datasets[$i].status -cne $expected.datasets[$i].status -or
        $view.datasets[$i].reason -cne $expected.datasets[$i].reason -or
        $view.datasets[$i].candidate_count -ne $expected.datasets[$i].candidate_count -or
        $view.datasets[$i].scope_covered -ne $expected.datasets[$i].scope_covered) {
        throw "Native consumer parity mismatch."
    }
}
$replay = Read-SyntheticHandoff $expected "2026-12-22T08:00:00.0000001Z"
$view = $replay.view
if ($view.report_state -cne "unknown" -or $view.reason -cne "handoff_stale_report" -or
    @($view.datasets | Where-Object { $_.status -cne "unknown" }).Count -ne 0) {
    throw "Consumer accepted stale handoff."
}
$replay = Read-SyntheticHandoff $result $at
Assert-ReadyHandoff $replay $result
$view = $replay.view
if (@($view.datasets | Where-Object { $_.reason -cne "residency_evidence_missing" -or $_.status -cne "unknown" }).Count -ne 0) {
    throw "Consumer promoted legacy metadata."
}
Write-Host "PASS: 3 synthetic cross-runtime handoff replays; native parity, stale denial, legacy unknown."
