# Inert in-memory producer for one already bounded report byte array.
# Dot-source existing residency, projection and adapter candidates first.
# No reading, writing, network, clock, output file or live execution on import.
function New-InventoryOwnerStatusReceiptCandidate {
    [CmdletBinding()]
    param(
        [AllowNull()][object]$ReportBytes,
        [AllowNull()][object]$Bindings,
        [AllowNull()][object]$NowUtc
    )
    function New-ReceiptHold {
        [pscustomobject]@{ decision='HOLD'; byte_count=0; sha256=$null; base64=$null }
    }
    try {
        # Windows PowerShell 5.1 preserves JSON timestamp strings for the adapter.
        if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1 -or
            $ReportBytes -isnot [byte[]] -or $ReportBytes.Length -lt 1 -or
            $ReportBytes.Length -gt 16777216) { return (New-ReceiptHold) }
        $encoding = [System.Text.UTF8Encoding]::new($false,$true)
        $offset = 0
        # The existing Windows scanner uses Set-Content -Encoding UTF8 (BOM).
        if ($ReportBytes.Length -ge 3 -and $ReportBytes[0] -eq 239 -and
            $ReportBytes[1] -eq 187 -and $ReportBytes[2] -eq 191) { $offset=3 }
        $json = $encoding.GetString($ReportBytes,$offset,$ReportBytes.Length-$offset)
        # Reject ambiguous JSON before the legacy PowerShell decoder. The native
        # candidate assembly must already be loaded; missing guard fails closed.
        if (-not [InventoryStrictReportJsonCandidate]::IsValid($json)) { return (New-ReceiptHold) }
        $report = ConvertFrom-Json -InputObject $json -ErrorAction Stop
        if ($report -isnot [pscustomobject] -or $report.files -isnot [array] -or
            $report.files.Count -gt 100000 -or $report.roots -isnot [array] -or
            $report.roots.Count -gt 64 -or $Bindings -isnot [array] -or $Bindings.Count -ne 3) {
            return (New-ReceiptHold)
        }
        $projection = Invoke-InventoryStatusAdapterCandidate -Enabled $true -Report $report -Bindings $Bindings -ObservationBatch $null -NowUtc $NowUtc
        if ($projection.report_state -cne 'metadata_ready' -or
            $projection.reason -cne 'fresh_complete_declared_scope' -or $projection.datasets.Count -ne 3 -or
            $projection.observed_at_utc -isnot [string] -or
            $projection.observed_at_utc -cnotmatch '\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{7}Z\z') {
            return (New-ReceiptHold)
        }
        # The legacy projector matches case-insensitively. Do not issue a receipt
        # for a case-ambiguous binding in this stricter owner handoff.
        foreach ($binding in $Bindings) {
            foreach ($row in $report.files) {
                if ($row.root_id -ceq $binding.root_id -and $row.relative_path -ieq $binding.relative_path -and
                    $row.relative_path -cne $binding.relative_path) { return (New-ReceiptHold) }
            }
        }
        $aliases = @('boden_property','planned_harvest','completed_harvest')
        $rows = @(for ($i=0; $i -lt 3; $i++) {
            $d = $projection.datasets[$i]
            if ($d.dataset_alias -cne $aliases[$i] -or $d.status -cne 'unknown' -or
                $d.scope_covered -isnot [bool] -or
                $d.file_read_authorized -isnot [bool] -or $d.file_read_authorized -or
                $d.physical_residency_verified -isnot [bool] -or $d.physical_residency_verified) { throw 'receipt_hold' }
            if ($null -eq $d.candidate_count) {
                if ($d.scope_covered -or $d.reason -cne 'scope_not_covered') { throw 'receipt_hold' }
                $why='scope_not_covered'; $count=$null; $scope=$false
            } elseif ($d.candidate_count -eq 0 -and $d.scope_covered -and $d.reason -ceq 'candidate_not_observed') {
                $why='candidate_not_observed'; $count=0; $scope=$true
            } elseif ($d.candidate_count -eq 1 -and $d.scope_covered -and $d.reason -ceq 'residency_evidence_missing') {
                $why='residency_evidence_missing'; $count=1; $scope=$true
            } else { throw 'receipt_hold' }
            [pscustomobject][ordered]@{
                dataset_alias=$aliases[$i]; candidate_count=$count; scope_covered=$scope
                status='unknown'; reason=$why; physical_residency_verified=$false; file_read_authorized=$false
            }
        })
        # Reconstruct the fixed wire schema; never serialize report/binding objects.
        $wire = [pscustomobject][ordered]@{
            schema_version='status-candidate-1'; report_state='metadata_ready'
            reason='fresh_complete_declared_scope'; observed_at_utc=$projection.observed_at_utc
            max_age_hours=36; datasets=$rows; physical_residency_verified=$false; file_read_authorized=$false
        }
        $bytes = $encoding.GetBytes(($wire | ConvertTo-Json -Depth 6 -Compress))
        if ($bytes.Length -lt 1 -or $bytes.Length -gt 8192) { return (New-ReceiptHold) }
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try { $digest = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        # 'candidate' is not transport, custody, permission, or pilot authority.
        [pscustomobject]@{ decision='candidate'; byte_count=$bytes.Length; sha256=$digest; base64=[Convert]::ToBase64String($bytes) }
    }
    catch { return (New-ReceiptHold) }
}
