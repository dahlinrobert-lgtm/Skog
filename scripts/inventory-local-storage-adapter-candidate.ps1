# Inert opt-in bridge for already decoded schema 2.1 reports and metadata batches.
# Dot-source the existing classifier and projection first. No filesystem,
# environment, scheduler, network, clock, or data-file operation is performed.
function Invoke-InventoryStatusAdapterCandidate {
    [CmdletBinding()]
    param(
        [AllowNull()][object]$Enabled = $false,
        [AllowNull()][object]$Report,
        [AllowNull()][object]$Bindings,
        [AllowNull()][object]$ObservationBatch,
        [AllowNull()][object]$NowUtc
    )
    function New-AdapterHold([string]$reason) {
        $result = New-InventoryStatusProjectionCandidate -Report $null -Bindings $null -EvidenceRows $null -NowUtc $NowUtc
        $result.reason = $reason
        foreach ($dataset in $result.datasets) { $dataset.reason = $reason }
        return $result
    }
    function Read-AdapterUtc($value) {
        if ($value -isnot [string] -or $value -cnotmatch '\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z\z') { return $null }
        $parsed = [datetime]::MinValue
        $formats = [string[]]@("yyyy-MM-dd'T'HH:mm:ss'Z'", "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'")
        $style = [System.Globalization.DateTimeStyles]::AssumeUniversal -bor [System.Globalization.DateTimeStyles]::AdjustToUniversal
        if ([datetime]::TryParseExact($value, $formats, [System.Globalization.CultureInfo]::InvariantCulture, $style, [ref]$parsed)) {
            return $parsed
        }
        return $null
    }
    if ($Enabled -isnot [bool] -or -not $Enabled) { return (New-AdapterHold "adapter_disabled") }
    try {
        # Legacy report without a batch remains usable for metadata only.
        if ($null -eq $ObservationBatch) {
            return (New-InventoryStatusProjectionCandidate -Report $Report -Bindings $Bindings -EvidenceRows $null -NowUtc $NowUtc)
        }
        if ($Report -isnot [pscustomobject] -or $ObservationBatch -isnot [pscustomobject] -or
            $ObservationBatch.schema_version -isnot [string] -or $ObservationBatch.schema_version -cne "inventory-observation-candidate-1" -or
            $ObservationBatch.rows -isnot [array] -or $ObservationBatch.rows.Count -gt 3) {
            return (New-AdapterHold "invalid_observation_batch")
        }
        $reported = Read-AdapterUtc $Report.generated_at_utc
        $bound = Read-AdapterUtc $ObservationBatch.report_generated_at_utc
        $observed = Read-AdapterUtc $ObservationBatch.observed_at_utc
        # The producer supplies the observation time explicitly. Do not invent
        # it from the report or re-stamp old evidence. Five minutes is a test
        # window, not trusted time or proof that the same file still exists.
        if ($null -eq $reported -or $null -eq $bound -or $null -eq $observed -or
            $bound -ne $reported -or $observed -gt $reported -or ($reported - $observed).TotalSeconds -gt 300) {
            return (New-AdapterHold "observation_batch_time_mismatch")
        }
        # Row identity, exact case, size, timestamp, duplicate detection,
        # classifier and output allowlist remain the existing projector's job.
        return (New-InventoryStatusProjectionCandidate -Report $Report -Bindings $Bindings -EvidenceRows $ObservationBatch.rows -NowUtc $NowUtc)
    }
    catch {
        return (New-AdapterHold "adapter_rejected")
    }
}
