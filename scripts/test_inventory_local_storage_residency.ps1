# Synthetic values only; no OS metadata acquisition, cloud or file-content I/O.
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "inventory-local-storage-residency-candidate.ps1")

$cases = @(
    @{ A=0x20; S="directory_enumeration"; F=$true; E="local_candidate_hint"; R="ordinary_fixed_volume_metadata" },
    @{ A=0x80; S="directory_enumeration"; F=$true; E="local_candidate_hint"; R="ordinary_fixed_volume_metadata" },
    @{ A=0x21; S="directory_enumeration"; F=$true; E="local_candidate_hint"; R="ordinary_fixed_volume_metadata" },
    @{ A=0x1000; S="directory_enumeration"; F=$true; E="not_fully_local_hint"; R="offline" },
    @{ A=0x440400; S="directory_enumeration"; F=$true; E="remote_or_virtual_hint"; R="recall_on_open" },
    @{ A=0x400400; S="directory_enumeration"; F=$true; E="not_fully_local_hint"; R="recall_on_data_access" },
    @{ A=0x480400; S="directory_enumeration"; F=$true; E="not_fully_local_hint"; R="recall_on_data_access" },
    @{ A=0x40000; S="fileinfo_attributes"; F=$true; E="unknown"; R="attribute_source_unverified" },
    @{ A=0x400; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x80000; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x100000; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x180000; S="directory_enumeration"; F=$true; E="unknown"; R="pin_state_conflict" },
    @{ A=0x10; S="directory_enumeration"; F=$true; E="unknown"; R="not_regular_file" },
    @{ A=0x40; S="directory_enumeration"; F=$true; E="unknown"; R="not_regular_file" },
    @{ A=0xa0; S="directory_enumeration"; F=$true; E="unknown"; R="normal_attribute_conflict" },
    @{ A=0x200; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x800; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x4000; S="directory_enumeration"; F=$true; E="unknown"; R="special_storage_attributes" },
    @{ A=0x200000; S="directory_enumeration"; F=$true; E="unknown"; R="unknown_attribute_bits" },
    @{ A=0x20; S="directory_enumeration"; F=$false; E="unknown"; R="fixed_local_volume_unverified" },
    @{ A=0x20; S="directory_enumeration"; F=$null; E="unknown"; R="fixed_local_volume_unverified" },
    @{ A=0x20; S="directory_enumeration"; F="true"; E="unknown"; R="fixed_local_volume_unverified" },
    @{ A=0x20; S=$null; F=$true; E="unknown"; R="attribute_source_unverified" },
    @{ A=0x20; S="DIRECTORY_ENUMERATION"; F=$true; E="unknown"; R="attribute_source_unverified" },
    @{ A="32"; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=$true; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=32.0; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=$null; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=-1; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=0; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=4294967296L; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=@(32,32); S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=@{ value=32 }; S="directory_enumeration"; F=$true; E="unknown"; R="invalid_attributes" },
    @{ A=0x1000; S="directory_enumeration"; F=$false; E="unknown"; R="fixed_local_volume_unverified" },
    @{ A=0x580400; S="directory_enumeration"; F=$true; E="unknown"; R="pin_state_conflict" },
    @{ A=[uint32]::MaxValue; S="directory_enumeration"; F=$true; E="unknown"; R="not_regular_file" }
)

$index = 0
foreach ($case in $cases) {
    $index++
    $hint = Get-InventoryResidencyHint -Attributes $case.A -AttributeSource $case.S -FixedLocalVolume $case.F
    if (@($hint).Count -ne 1 -or $hint.status -cne $case.E -or $hint.reason -cne $case.R -or
        $hint.physical_residency_verified -isnot [bool] -or $hint.physical_residency_verified -or
        $hint.file_read_authorized -isnot [bool] -or $hint.file_read_authorized -or
        (@($hint.PSObject.Properties.Name | Sort-Object) -join ",") -cne "file_read_authorized,physical_residency_verified,reason,status") {
        throw "Synthetic residency assertion failed at case $index."
    }
}
Write-Host "PASS: $index synthetic residency metadata cases; no residency proof or file-open authorization."
