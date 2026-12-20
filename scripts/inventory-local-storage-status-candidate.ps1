# Inert, in-memory projection of the existing private schema 2.1 inventory.
# Dot-source the verified residency candidate first. No file, network or clock I/O.
function New-InventoryStatusProjectionCandidate {
    [CmdletBinding()]
    param(
        [AllowNull()][object]$Report,
        [AllowNull()][object]$Bindings,
        [AllowNull()][object]$EvidenceRows,
        [AllowNull()][object]$NowUtc
    )
    $aliases = @("boden_property", "planned_harvest", "completed_harvest")
    $observed = $null
    $failure = "invalid_report"
    # Report/binding/evidence inputs are plain, already decoded JSON objects.
    # This candidate does not parse unbounded input or authenticate evidence.
    function Is-Object($value) {
        return ($null -ne $value -and $value -is [pscustomobject])
    }
    function Is-Count($value, [long]$maximum) {
        return (($value -is [int] -or $value -is [long]) -and $value -ge 0 -and $value -le $maximum)
    }
    function Is-RootId($value) {
        return ($value -is [string] -and $value -cmatch '\A[0-9a-f]{64}\z')
    }
    function Is-RelativePath($value) {
        return ($value -is [string] -and $value.Length -gt 0 -and $value.Length -le 32768 -and
            $value -cnotmatch '[/|:\x00-\x1f]' -and $value -cnotmatch '(^|\\)\.{1,2}(\\|$)' -and
            $value -cnotmatch '^\\|\\$|\\\\')
    }
    function Parse-Utc($value) {
        if ($value -isnot [string] -or $value -cnotmatch '\A\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,7})?Z\z') {
            return $null
        }
        $parsed = [datetime]::MinValue
        $formats = [string[]]@("yyyy-MM-dd'T'HH:mm:ss'Z'", "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'")
        $style = [System.Globalization.DateTimeStyles]::AssumeUniversal -bor [System.Globalization.DateTimeStyles]::AdjustToUniversal
        if ([datetime]::TryParseExact($value, $formats, [System.Globalization.CultureInfo]::InvariantCulture, $style, [ref]$parsed)) {
            return $parsed
        }
        return $null
    }
    function New-Dataset($alias, $count, $scope, $status, $reason) {
        [pscustomobject]@{
            dataset_alias = $alias
            candidate_count = $count
            scope_covered = $scope
            status = $status
            reason = $reason
            physical_residency_verified = $false
            file_read_authorized = $false
        }
    }
    function New-Result($state, $reason, $datasets) {
        [pscustomobject]@{
            schema_version = "status-candidate-1"
            report_state = $state
            reason = $reason
            observed_at_utc = $observed
            max_age_hours = 36
            datasets = @($datasets)
            physical_residency_verified = $false
            file_read_authorized = $false
        }
    }
    function New-Unknown($reason) {
        New-Result "unknown" $reason @($aliases | ForEach-Object {
            New-Dataset $_ $null $false "unknown" $reason
        })
    }

    try {
        $now = Parse-Utc $NowUtc
        if ($null -eq $now) { return (New-Unknown "invalid_reference_time") }
        if ($null -eq $Report) { return (New-Unknown "report_unavailable") }
        if (-not (Is-Object $Report) -or $Report.schema_version -isnot [string] -or
            $Report.schema_version -cne "2.1" -or $Report.scan_mode -isnot [string] -or
            $Report.scan_mode -cne "read-only") { return (New-Unknown "unsupported_report") }
        $at = Parse-Utc $Report.generated_at_utc
        if ($null -eq $at) { return (New-Unknown "invalid_report_time") }
        $observed = $at.ToString("yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'", [System.Globalization.CultureInfo]::InvariantCulture)
        if ($at -gt $now) { return (New-Unknown "future_report") }
        if (($now - $at).TotalHours -gt 36) { return (New-Unknown "stale_report") }
        if ($Report.inventory_status -isnot [string] -or $Report.inventory_status -cne "complete" -or
            $Report.discovery_complete -isnot [bool] -or -not $Report.discovery_complete -or
            $Report.hash_enabled -isnot [bool] -or $Report.hash_enabled -or
            -not (Is-Count $Report.error_count 0)) { return (New-Unknown "incomplete_or_unsupported_inventory") }
        if ($Report.roots -isnot [array] -or $Report.files -isnot [array] -or
            -not (Is-Count $Report.root_count 64) -or $Report.root_count -eq 0 -or
            $Report.roots.Count -ne $Report.root_count -or
            -not (Is-Count $Report.file_count 100000) -or $Report.files.Count -ne $Report.file_count) {
            return (New-Unknown "inventory_count_mismatch")
        }

        $failure = "invalid_inventory_scope"
        $roots = [System.Collections.Generic.Dictionary[string,object]]::new([System.StringComparer]::Ordinal)
        $counts = [System.Collections.Generic.Dictionary[string,long]]::new([System.StringComparer]::Ordinal)
        foreach ($root in $Report.roots) {
            if (-not (Is-Object $root) -or -not (Is-RootId $root.root_id) -or
                $root.status -isnot [string] -or $root.status -cne "complete" -or
                -not (Is-Count $root.error_count 0) -or -not (Is-Count $root.file_count 100000) -or
                $roots.ContainsKey($root.root_id)) { return (New-Unknown $failure) }
            $roots.Add($root.root_id, $root)
            $counts.Add($root.root_id, 0)
        }

        $failure = "invalid_binding"
        $keys = [System.Collections.Generic.Dictionary[string,string]]::new([System.StringComparer]::Ordinal)
        $targets = [System.Collections.Generic.Dictionary[string,string]]::new([System.StringComparer]::OrdinalIgnoreCase)
        if ($Bindings -isnot [array] -or $Bindings.Count -ne $aliases.Count) { return (New-Unknown $failure) }
        foreach ($binding in $Bindings) {
            if (-not (Is-Object $binding) -or $binding.dataset_alias -isnot [string] -or
                $aliases -cnotcontains $binding.dataset_alias -or -not (Is-RootId $binding.root_id) -or
                -not (Is-RelativePath $binding.relative_path) -or $keys.ContainsKey($binding.dataset_alias)) {
                return (New-Unknown $failure)
            }
            $key = $binding.root_id + "|" + $binding.relative_path
            if ($targets.ContainsKey($key)) { return (New-Unknown $failure) }
            $keys.Add($binding.dataset_alias, $key)
            $targets.Add($key, $binding.dataset_alias)
        }

        $failure = "invalid_inventory_row"
        $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
        $hits = [System.Collections.Generic.Dictionary[string,object]]::new([System.StringComparer]::OrdinalIgnoreCase)
        foreach ($row in $Report.files) {
            if (-not (Is-Object $row) -or -not (Is-RootId $row.root_id) -or
                -not $roots.ContainsKey($row.root_id) -or -not (Is-RelativePath $row.relative_path) -or
                -not (Is-Count $row.size_bytes ([long]::MaxValue))) { return (New-Unknown $failure) }
            $key = $row.root_id + "|" + $row.relative_path
            if (-not $seen.Add($key)) { return (New-Unknown "duplicate_inventory_identity") }
            $counts[$row.root_id] += 1
            if ($targets.ContainsKey($key)) { $hits.Add($key, $row) }
        }
        foreach ($id in $roots.Keys) {
            if ($counts[$id] -ne $roots[$id].file_count) { return (New-Unknown "root_count_mismatch") }
        }

        $failure = "invalid_evidence_set"
        $evidence = [System.Collections.Generic.Dictionary[string,object]]::new([System.StringComparer]::OrdinalIgnoreCase)
        if ($null -ne $EvidenceRows) {
            if ($EvidenceRows -isnot [array] -or $EvidenceRows.Count -gt $aliases.Count) { return (New-Unknown $failure) }
            foreach ($item in $EvidenceRows) {
                if (-not (Is-Object $item) -or -not (Is-RootId $item.root_id) -or
                    -not (Is-RelativePath $item.relative_path)) { return (New-Unknown $failure) }
                $key = $item.root_id + "|" + $item.relative_path
                if (-not $targets.ContainsKey($key) -or $evidence.ContainsKey($key)) {
                    return (New-Unknown $failure)
                }
                $evidence.Add($key, $item)
            }
        }

        $failure = "projection_failed"
        $datasets = @(foreach ($alias in $aliases) {
            $key = $keys[$alias]
            $id = $key.Substring(0, 64)
            if (-not $roots.ContainsKey($id)) {
                New-Dataset $alias $null $false "unknown" "scope_not_covered"
                continue
            }
            if (-not $hits.ContainsKey($key)) {
                New-Dataset $alias 0 $true "unknown" "candidate_not_observed"
                continue
            }
            if (-not $evidence.ContainsKey($key)) {
                New-Dataset $alias 1 $true "unknown" "residency_evidence_missing"
                continue
            }
            $row = $hits[$key]
            $item = $evidence[$key]
            $writeAt = Parse-Utc $row.last_write_time_utc
            $evidenceWriteAt = Parse-Utc $item.last_write_time_utc
            $evidenceReportAt = Parse-Utc $item.report_generated_at_utc
            # Exact case-preserving record binding in addition to Windows
            # case-insensitive lookup. Size and times are not integrity proofs.
            if ($item.root_id -cne $row.root_id -or $item.relative_path -cne $row.relative_path -or
                $null -eq $writeAt -or $null -eq $evidenceWriteAt -or $writeAt -ne $evidenceWriteAt -or
                $null -eq $evidenceReportAt -or $evidenceReportAt -ne $at -or
                -not (Is-Count $item.size_bytes ([long]::MaxValue)) -or $item.size_bytes -ne $row.size_bytes) {
                New-Dataset $alias 1 $true "unknown" "residency_evidence_mismatch"
                continue
            }
            $hint = Get-InventoryResidencyHint -Attributes $item.attributes -AttributeSource $item.attribute_source -FixedLocalVolume $item.fixed_local_volume
            New-Dataset $alias 1 $true $hint.status $hint.reason
        })
        return (New-Result "metadata_ready" "fresh_complete_declared_scope" $datasets)
    }
    catch {
        # Never disclose exception text or arbitrary input in a status summary.
        return (New-Unknown $failure)
    }
}
