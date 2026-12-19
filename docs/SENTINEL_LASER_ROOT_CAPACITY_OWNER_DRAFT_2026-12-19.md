# Fixed C-root capacity owner one-shot — HELD DRAFT (2026-12-19)

**Do not run or edit this draft.** Explicit separate owner consent is not yet recorded. The unconditional false consent guard stops before registry reads, directory creation, downloads, approval or invocation. Only a separately reviewed authorized command after recorded consent may replace this draft. No previous intent may be reused.

Proposed scope: private Windows PC, without employer VPN/proxy, verified direct pinned Python 3.12, four immutable GitHub source fetches, fixed C: root only, at most two drive-type and two disk-capacity queries, one worker with 20-second deadline plus cleanup. No original directory scan, cloud API, credentials, Skogsstyrelsen call, raster or repeat. Staging and durable approval/consumption files are the only intended writes. Parent and PowerShell staging are outside the worker deadline; each intended code fetch has a 30-second timeout and no redirect. Lexical C: checks do not prove physical identity. No additional drive-type/capacity API in the wrapper. Return only sanitized JSON/exit or STOP; no raw counters, paths, account identifiers or screenshots. Never retry/delete custody even if STOP.

Static review: immutable merge `fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead`; 4/4 source bytes match main and pins. Python parser accepted equivalent synthetic record and rejected four scope mutations without marker/dispatch. Draft source hash (LF with terminal newline) `b279c7de71c553474e893632f812550dd932af8169ec5800d2042933843c4155`. Static checks of exact pin/size table, scope, preflight/report shape, no extra disk API and single invocation pass. PowerShell is unavailable in this environment, so this is not parsed or executed by PowerShell or verified on Windows.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        # Draft deliberately inert; do not edit or execute before fresh consent.
        $OwnerConsentRecorded = $false
        if (-not $OwnerConsentRecorded) { throw 'stop' }
        foreach ($Name in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','SSLKEYLOGFILE')) {
            if (-not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) { throw 'stop' }
        }
        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^C:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path) { throw 'stop' }
            for ($i=0; $i -lt 24; $i++) {
                $D = Get-Item -LiteralPath $Path -Force
                if ($D -isnot [IO.DirectoryInfo] -or ([long]$D.Attributes -band 0x441400) -ne 0) { throw 'stop' }
                if ($null -eq $D.Parent) { return }
                $Path = $D.Parent.FullName
            }
            throw 'stop'
        }
        function Safe-File([string]$Path, [long]$Max) {
            $F = Get-Item -LiteralPath $Path -Force
            if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt $Max -or
                ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
            Safe-Directory $F.Directory.FullName
        }
        function Assert-Pin([string]$Path,[long]$Size,[string]$Pin) {
            Safe-File $Path $Size
            if ((Get-Item -LiteralPath $Path -Force).Length -ne $Size -or
                (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ine $Pin) { throw 'stop' }
        }

        $Stage = 'python_registry'
        $Candidates = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($Hive in @([Microsoft.Win32.RegistryHive]::CurrentUser,[Microsoft.Win32.RegistryHive]::LocalMachine)) {
            foreach ($View in @([Microsoft.Win32.RegistryView]::Registry64,[Microsoft.Win32.RegistryView]::Registry32)) {
                $Base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($Hive,$View)
                try {
                    foreach ($Tag in @('3.12','3.12-32')) {
                        $K = $Base.OpenSubKey(('SOFTWARE\Python\PythonCore\' + $Tag + '\InstallPath'),$false)
                        if ($null -eq $K) { continue }
                        try {
                            $Opt = [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames
                            $Install = $K.GetValue('', $null, $Opt)
                            $Exe = $K.GetValue('ExecutablePath', $null, $Opt)
                            if ($Install -isnot [string] -or $Install -notmatch '^[A-Za-z]:\\') { throw 'stop' }
                            $Expected = [IO.Path]::Combine($Install,'python.exe')
                            if ($null -eq $Exe) { $Exe = $Expected }
                            if ($Exe -isnot [string] -or $Exe -ine $Expected -or
                                [IO.Path]::GetFullPath($Exe) -ine $Exe) { throw 'stop' }
                            [void]$Candidates.Add($Exe)
                        } finally { $K.Dispose() }
                    }
                } finally { $Base.Dispose() }
            }
        }
        if ($Candidates.Count -ne 1) { throw 'stop' }
        $Py = @($Candidates)[0]
        $PythonPin = '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a'
        function Assert-Python {
            Safe-File $Py 67108864
            if ([IO.Path]::GetFileName($Py) -ine 'python.exe' -or
                (Get-FileHash -LiteralPath $Py -Algorithm SHA256).Hash -ine $PythonPin) { throw 'stop' }
        }
        Assert-Python
        & $Py -I -S -B -c "import sys,os; assert os.name=='nt' and sys.version_info[:2]==(3,12) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode" 2>$null
        if ($LASTEXITCODE -ne 0) { throw 'stop' }

        $Stage = 'custody'
        $Local = $env:LOCALAPPDATA
        Safe-Directory $Local
        $Parent = Join-Path $Local 'Skogssikt'
        Safe-Directory $Parent
        $Custody = Join-Path $Parent 'LaserRootCapacityOwner'
        if (Test-Path -LiteralPath $Custody) { throw 'stop' }
        New-Item -ItemType Directory -Path $Custody | Out-Null
        Safe-Directory $Custody
        function Assert-EmptyCustody {
            Safe-Directory $Custody
            if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 0) { throw 'stop' }
        }
        Assert-EmptyCustody
        $Intent = 'laser-local-root-capacity-owner-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserRootCapacity-code-' + [guid]::NewGuid().ToString('N'))
        $Launcher = Join-Path $Root 'launcher'
        $Bundle = Join-Path $Root 'bundle'
        $Scripts = Join-Path $Bundle 'scripts'
        foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) {
            New-Item -ItemType Directory -Path $D | Out-Null
            Safe-Directory $D
        }
        $Commit = 'fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead'
        $Entry = 'sentinel_reference_laser_archive_capacity_owner_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_archive_capacity_owner_candidate.py' = '34dbdb7fc973329cf1c3677649b33559a58cf9a03474dcfabfe049eb005b2dcd'
            'sentinel_reference_laser_archive_capacity_readonly_rehearsal.py' = '4b9481594548dacd3ac457f952c194bd00210bdde530083631293d73472e9a4f'
            'sentinel_reference_laser_private_archive_contract.py' = '3cc7d3f5c5f2ed80d2946e8055ec812fd27ab2ec6017c35dcdb2fad41752cd09'
            'sentinel_reference_laser_ftps_inventory_contract.py' = 'f075563e07611905083d91623f195d459eb37d473cf71d6d15e6e1eb88c14e2e'
        }
        $Sizes = @(17984,5128,7898,5155)
        $Paths = [ordered]@{}
        $i = 0
        foreach ($Name in $Pins.Keys) {
            $Dir = $Scripts
            if ($Name -ceq $Entry) { $Dir = $Launcher }
            $Dest = Join-Path $Dir $Name
            $Paths[$Name] = $Dest
            Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri ('https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/' + $Commit + '/scripts/' + $Name) -OutFile $Dest
            Assert-Pin $Dest $Sizes[$i] $Pins[$Name]
            $i++
        }
        function Assert-Bundle {
            foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) { Safe-Directory $D }
            if (@(Get-ChildItem -LiteralPath $Root -Force).Count -ne 2 -or
                @(Get-ChildItem -LiteralPath $Launcher -Force).Count -ne 1 -or
                @(Get-ChildItem -LiteralPath $Bundle -Force).Count -ne 1 -or
                @(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 3) { throw 'stop' }
            $j = 0
            foreach ($Name in $Pins.Keys) {
                Assert-Pin $Paths[$Name] $Sizes[$j] $Pins[$Name]
                $j++
            }
        }

        $Stage = 'inert_preflight'
        Assert-Python
        Assert-Bundle
        $Script = $Paths[$Entry]
        $Preflight = & $Py -I -S -B $Script 2>$null
        $Exit = $LASTEXITCODE
        if (@($Preflight).Count -ne 1 -or $Preflight -isnot [string] -or $Preflight.Length -gt 2048) { throw 'stop' }
        $Check = $Preflight | ConvertFrom-Json
        $Flags = @('actual_target_volume_verified','actual_cloud_quota_verified','actual_capacity_reserved','actual_reference_verified','actual_historical_coverage_verified','model_evaluation_authorized','live_execution_authorized','download_authorized','storage_write_authorized','retry_authorized','capacity_plan_authorized')
        $Zero = @('network_requests','cloud_requests','source_files_opened')
        function Is-Integer($Value) { return ($Value -is [int] -or $Value -is [long]) }
        function Assert-Report($R) {
            $Expected = @('status','reason','approval_consumed','capacity_worker_attempts_upper_bound','drive_type_queries_upper_bound','disk_capacity_queries_upper_bound','root_capacity_observed','available_floor_gib') + $Flags + $Zero
            $Names = @($R.PSObject.Properties.Name)
            if ($Names.Count -ne $Expected.Count -or @($Names | Where-Object { $_ -cnotin $Expected }).Count -ne 0) { throw 'stop' }
            if ($R.status -cne 'blocked' -or $R.reason -isnot [string] -or
                $R.approval_consumed -isnot [bool] -or $R.root_capacity_observed -isnot [bool] -or
                -not (Is-Integer $R.capacity_worker_attempts_upper_bound) -or
                $R.capacity_worker_attempts_upper_bound -notin @(0,1)) { throw 'stop' }
            foreach ($Flag in $Flags) { if ($R.$Flag -isnot [bool] -or $R.$Flag -ne $false) { throw 'stop' } }
            foreach ($Field in $Zero) { if (-not (Is-Integer $R.$Field) -or $R.$Field -ne 0) { throw 'stop' } }
            foreach ($Field in @('drive_type_queries_upper_bound','disk_capacity_queries_upper_bound')) {
                if (-not (Is-Integer $R.$Field) -or $R.$Field -ne (2 * $R.capacity_worker_attempts_upper_bound)) { throw 'stop' }
            }
            if ($R.capacity_worker_attempts_upper_bound -eq 1 -and -not $R.approval_consumed) { throw 'stop' }
            if ($R.root_capacity_observed) {
                if ($R.reason -cne 'root_capacity_observed' -or -not $R.approval_consumed -or
                    $R.capacity_worker_attempts_upper_bound -ne 1 -or -not (Is-Integer $R.available_floor_gib) -or
                    $R.available_floor_gib -lt 0 -or $R.available_floor_gib -gt 1048576) { throw 'stop' }
            } elseif ($null -ne $R.available_floor_gib -or $R.reason -ceq 'root_capacity_observed') { throw 'stop' }
        }
        Assert-Report $Check
        if ($Exit -ne 2 -or $Check.reason -cne 'confirmation_required' -or
            $Check.capacity_worker_attempts_upper_bound -ne 0 -or $Check.approval_consumed -ne $false -or
            $Check.root_capacity_observed -ne $false) { throw 'stop' }

        $Stage = 'approval_create_once'
        Assert-Python
        Assert-Bundle
        Assert-EmptyCustody
        $Deps = [ordered]@{}
        foreach ($Name in $Pins.Keys) {
            if ($Name -cne $Entry) { $Deps[$Name] = $Pins[$Name] }
        }
        $Now = [DateTime]::UtcNow
        $Format = "yyyy-MM-dd'T'HH:mm:ss'Z'"
        $Culture = [Globalization.CultureInfo]::InvariantCulture
        $Record = [ordered]@{
            intent = $Intent
            owner_confirmed = $true
            private_windows = $true
            no_retry_no_credentials = $true
            launcher_sha256 = $Pins[$Entry]
            scope = [ordered]@{
                purpose = 'fixed_c_root_capacity_only'
                max_workers = 1; deadline_seconds = 20; max_drive_type_queries = 2; max_disk_capacity_queries = 2
                network = $false; credentials = $false; cloud = $false; original_files = $false; hydration = $false
            }
            interpreter_sha256 = $PythonPin
            dependency_sha256 = $Deps
            issued_utc = $Now.ToString($Format,$Culture)
            expires_utc = $Now.AddMinutes(15).ToString($Format,$Culture)
        }
        $Bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Record | ConvertTo-Json -Depth 6 -Compress))
        if ($Bytes.Length -lt 1 -or $Bytes.Length -gt 4096) { throw 'stop' }
        $Stream = [IO.File]::Open($Approval,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try { $Stream.Write($Bytes,0,$Bytes.Length); $Stream.Flush($true) } finally { $Stream.Dispose() }
        Safe-File $Approval 4096
        $ApprovalHash = (Get-FileHash -LiteralPath $Approval -Algorithm SHA256).Hash.ToLowerInvariant()

        $Stage = 'one_shot'
        Assert-Python
        Assert-Bundle
        Safe-Directory $Custody
        if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 1) { throw 'stop' }
        Safe-File $Approval 4096
        if ((Get-FileHash -LiteralPath $Approval -Algorithm SHA256).Hash -ine $ApprovalHash) { throw 'stop' }
        Write-Host 'Code and inert preflight verified. Starting one fixed-root local capacity attempt. No retry.'
        $Result = & $Py -I -S -B $Script '--confirm-owner-one-shot-root-capacity-only' $Pins[$Entry] $ApprovalHash 2>$null
        $Exit = $LASTEXITCODE
        # The pinned launcher returns bounded, sanitized JSON; exit 2 is expected.
        if ($Exit -ne 2) { throw 'stop' }
        if (@($Result).Count -ne 1 -or $Result -isnot [string] -or $Result.Length -gt 2048) { throw 'stop' }
        $Parsed = $Result | ConvertFrom-Json
        Assert-Report $Parsed
        $Reasons = @('root_binding_unavailable','root_not_fixed','root_capacity_query_failed','root_capacity_inconsistent','caller_total_changed','root_capacity_fixture_failure','root_capacity_observed','deadline','input_cancelled','deadline_or_receipt','worker_failure','request_outside_plan','worker_cleanup_unverified','untrusted_receipt','unsafe_path','owner_windows_required','owner_runtime_required','interpreter_digest','owner_staging_required','bundle_shape','bundle_digest','byte_budget','file_changed','import_already_loaded','import_origin','approval_digest','approval_record','approval_expiry','custody_shape','already_consumed','marker_write_failed','outside_scope','local_failure')
        if ($Parsed.reason -cnotin $Reasons) { throw 'stop' }
        $Parsed | ConvertTo-Json -Compress
        Write-Host ('Probe exit code: ' + $Exit)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```
