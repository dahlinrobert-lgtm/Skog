# Inert metadata-only candidate. Not imported by the installed inventory scanner.
# Numeric Win32 file attributes; do not query or open any file here.
# https://learn.microsoft.com/en-us/windows/win32/fileio/file-attribute-constants
function Get-InventoryResidencyHint {
    [CmdletBinding()]
    param(
        [AllowNull()][object]$Attributes,
        [AllowNull()][object]$AttributeSource,
        [AllowNull()][object]$FixedLocalVolume
    )

    # Do not coerce strings, booleans, floats or enums into plausible metadata.
    $status = "unknown"
    $reason = "invalid_attributes"
    if (($Attributes -is [int] -or $Attributes -is [long] -or $Attributes -is [uint32]) -and
        $Attributes -gt 0 -and $Attributes -le [uint32]::MaxValue) {
        $bits = [long]$Attributes
        # Only the documented enumeration context disambiguates 0x40000
        # (RECALL_ON_OPEN); the same bit can mean EA in other contexts.
        $ordinary = 0x00000027 -bor 0x00000080 -bor 0x00000100 -bor 0x00002000
        $directory = 0x10
        $device = 0x40
        $sparse = 0x200
        $reparse = 0x400
        $compressed = 0x800
        $offline = 0x1000
        $encrypted = 0x4000
        $recallOpen = 0x40000
        $pinned = 0x80000
        $unpinned = 0x100000
        $recallData = 0x400000
        $known = $ordinary -bor $directory -bor $device -bor $sparse -bor $reparse -bor $compressed -bor $offline -bor $encrypted -bor $recallOpen -bor $pinned -bor $unpinned -bor $recallData

        if ($AttributeSource -isnot [string] -or $AttributeSource -cne "directory_enumeration") {
            $reason = "attribute_source_unverified"
        } elseif ($FixedLocalVolume -isnot [bool] -or -not $FixedLocalVolume) {
            $reason = "fixed_local_volume_unverified"
        } elseif (($bits -band ($directory -bor $device)) -ne 0) {
            $reason = "not_regular_file"
        } elseif (($bits -band 0x80) -ne 0 -and $bits -ne 0x80) {
            $reason = "normal_attribute_conflict"
        } elseif (($bits -band (-bnot [long]$known)) -ne 0) {
            $reason = "unknown_attribute_bits"
        } elseif (($bits -band $pinned) -ne 0 -and ($bits -band $unpinned) -ne 0) {
            $reason = "pin_state_conflict"
        } elseif (($bits -band $recallOpen) -ne 0) {
            $status = "remote_or_virtual_hint"
            $reason = "recall_on_open"
        } elseif (($bits -band $recallData) -ne 0) {
            $status = "not_fully_local_hint"
            $reason = "recall_on_data_access"
        } elseif (($bits -band $offline) -ne 0) {
            $status = "not_fully_local_hint"
            $reason = "offline"
        } elseif (($bits -band ($reparse -bor $sparse -bor $pinned -bor $unpinned -bor $encrypted -bor $compressed)) -ne 0) {
            # Pin intent, reparse points, sparse/compressed/encrypted files are
            # not evidence that all data are locally available.
            $reason = "special_storage_attributes"
        } else {
            $status = "local_candidate_hint"
            $reason = "ordinary_fixed_volume_metadata"
        }
    }

    # Allowlisted fields only. Even a positive hint is not a residency proof
    # or authorization to open a candidate. No arbitrary input is echoed.
    [pscustomobject]@{
        status = $status
        reason = $reason
        physical_residency_verified = $false
        file_read_authorized = $false
    }
}
