# Sentinel V2 – godkänd engångskörning av två metadata-rötter

**FÖRBRUKAD OCH STOPPAD – alla PowerShell-block nedan är historiska. Ägaren rapporterade http_status, approval_consumed=true, exit 2. Kör inte igen, ta inte bort godkännande/markör och försök inte med en alternativ tjänst. Se sista avsnittet.**

**Ägaren har uttryckligen godkänt en engångskörning på sin privata Windowsdator, högst två metadataanrop till de fastställda tjänsterna, utan rasterhämtning eller upprepning.** Inte utförd vid denna dokumentation. Godkännandet gäller bara detta fasta intent; det utvidgar inte rättigheterna eller andra projektgrindar.

## Verifieringsgrund

[#1805](https://github.com/dahlinrobert-lgtm/Skog/pull/1805) mergad i bcaf0840c275822e14d88aad9dcf3df5d4ea6e0a; slutlig [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50478699161) Linux 371/371 job 155755836568, Windows 13+12/25 job 155755836403; UI 50478699215 och snapshot 50478699134 success. Exakta fyra kodblobbar på main matchar dokumenterad commit c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, lokala SHA-256 återverifierade. [Kandidatens säkerhetsgränser](SENTINEL_LASER_OWNER_ONE_SHOT_CANDIDATE_2026-12-19.md) gäller oförändrat.

Max ett GET per rot (trädhöjd ImageServer först, skanningsdatum MapServer därefter endast om första validerats); 15 s per arbetare, separat best-effort städning, högst 262144 deklarerade/returnerade JSON-bodybytes per rot. Ingen credential, omdirigering, retry, alternativ host, proxyintegration, query, AOI, raster, export eller tillgång till originalfiler. Plattformens TLS-tillit och OS-beteende är fortfarande beroenden. Root-schema är inte historisk täckning eller faktisk referens; oberoende referensetiketter ännu 0/0.

## Kör en gång

Kör bara från privat betrodd Windowsdator utan arbetsgivar-VPN/proxy, med befintlig Python 3.12 och lokal fast disk. Fyra separata, commitbundna GitHub-kodhämtningar ingår i förberedelsen, **inte** i budgeten om högst två Skogsstyrelsen-anrop. Inga installationer. Kodmapp och godkännandefil skapas lokalt; den senare har 30 min giltighet och skrivs create-only. Kandidaten skapar förbrukad markör före nätverksdispatch. Om godkännandefil eller markör finns måste körningen stoppas, inte återställas. Kontrollera kommandot och skriv JA endast om miljövillkoren gäller. Inga faktiska anrop gjorda här. PowerShell-blocket är kodgranskat men inte kört eller syntaxverifierat i en PowerShell-runtime i assistentmiljön.

Kopiera hela följande PowerShell-block **en gång** efter att dokumentations-PR:n är mergad.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        $Answer = Read-Host 'Privat Windowsdator, utan arbetsgivar-VPN/proxy, en engangskorning? Skriv JA'
        if ($Answer -cne 'JA') { throw 'stop' }
        foreach ($Name in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','SSLKEYLOGFILE')) {
            if (-not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) { throw 'stop' }
        }

        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                ([IO.Path]::GetFullPath($Path) -ine $Path) -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
            for ($Depth = 0; $Depth -lt 24; $Depth++) {
                $Dir = Get-Item -LiteralPath $Path -Force
                if ($Dir -isnot [IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                    ([long]$Dir.Attributes -band 0x441400) -ne 0) { throw 'stop' }
                if ($null -eq $Dir.Parent) { return }
                $Path = $Dir.Parent.FullName
            }
            throw 'stop'
        }
        function Safe-File([string]$Path, [long]$Cap) {
            $F = Get-Item -LiteralPath $Path -Force
            if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt $Cap -or
                ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
        }

        $Stage = 'python'
        $Py = (Get-Command py.exe -CommandType Application -ErrorAction Stop).Source
        & $Py -3.12 -I -S -B -c "import sys,os; assert os.name=='nt' and sys.version_info[:2]==(3,12) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode"
        if ($LASTEXITCODE -ne 0) { throw 'stop' }

        $Stage = 'custody'
        $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
        Safe-Directory $Parent
        $Custody = Join-Path $Parent 'LaserMetadataOneShot'
        if (-not (Test-Path -LiteralPath $Custody)) {
            New-Item -ItemType Directory -Path $Custody | Out-Null
        }
        Safe-Directory $Custody
        $Intent = 'laser-two-root-metadata-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')
        $Consumed = Join-Path $Custody ($Intent + '.consumed')
        if ((Test-Path -LiteralPath $Approval) -or (Test-Path -LiteralPath $Consumed)) { throw 'stop' }

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserRoot-code-' + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $Root | Out-Null
        Safe-Directory $Root
        $Scripts = Join-Path $Root 'scripts'
        New-Item -ItemType Directory -Path $Scripts | Out-Null
        Safe-Directory $Scripts
        $Commit = 'c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b'
        $Entry = 'sentinel_reference_laser_activation_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_activation_candidate.py' = '00c492e217089c7463c55ec1a83048b491d63a73ff74e1450706956c2204e700'
            'sentinel_reference_laser_composed.py' = 'fd4d268e164ef7751643130a3d40707b4509adf95fe237921c9cc2106da3c390'
            'sentinel_reference_laser_https_transport.py' = 'fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9'
            'sentinel_reference_laser_service_metadata.py' = 'c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080'
        }
        foreach ($Name in $Pins.Keys) {
            $Dest = Join-Path $Scripts $Name
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/' + $Commit + '/scripts/' + $Name
            Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Dest
            Safe-File $Dest 65536
            if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash -ine $Pins[$Name]) { throw 'stop' }
        }

        $Stage = 'inert_preflight'
        $Script = Join-Path $Scripts $Entry
        $Preflight = & $Py -3.12 -I -S -B $Script
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
            $Check.reason -ne 'confirmation_required' -or
            $Check.request_attempts_upper_bound -ne 0 -or
            $Check.approval_consumed -ne $false) { throw 'stop' }

        $Stage = 'final_code_check'
        Safe-Directory $Scripts
        if (@(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 4) { throw 'stop' }
        foreach ($Name in $Pins.Keys) {
            $Dest = Join-Path $Scripts $Name
            Safe-File $Dest 65536
            if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash -ine $Pins[$Name]) { throw 'stop' }
        }
        Safe-Directory $Custody
        if ((Test-Path -LiteralPath $Approval) -or (Test-Path -LiteralPath $Consumed)) { throw 'stop' }

        $Stage = 'approval_create_once'
        $Deps = [ordered]@{}
        foreach ($Name in $Pins.Keys) {
            if ($Name -cne $Entry) { $Deps[$Name] = $Pins[$Name] }
        }
        $Record = [ordered]@{
            intent = $Intent
            owner_confirmed = $true
            activation_sha256 = $Pins[$Entry]
            dependency_sha256 = $Deps
            expires_utc = [DateTime]::UtcNow.AddMinutes(30).ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [Globalization.CultureInfo]::InvariantCulture)
        }
        $Bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Record | ConvertTo-Json -Depth 4 -Compress))
        if ($Bytes.Length -lt 1 -or $Bytes.Length -gt 4096) { throw 'stop' }
        $Stream = [IO.File]::Open($Approval, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try {
            $Stream.Write($Bytes, 0, $Bytes.Length)
            $Stream.Flush($true)
        } finally { $Stream.Dispose() }
        Safe-File $Approval 4096
        $ApprovalHash = (Get-FileHash -LiteralPath $Approval -Algorithm SHA256).Hash.ToLowerInvariant()

        $Stage = 'one_shot'
        Write-Host 'SHA-256 and inert preflight verified. Starting one authorized attempt; no retry.'
        $Result = & $Py -3.12 -I -S -B $Script --confirm-owner-one-shot-root-metadata-only $ApprovalHash
        $ExitCode = $LASTEXITCODE
        $Result
        Write-Host ('Probe exit code: ' + $ExitCode)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```

## Återrapportering

Klistra in enbart slutlig sanerad JSON och Probe exit code, eller den fasta STOP-raden. Ingen rå servicebody, privat sökväg, godkännandefil, rå traceback, credential eller screenshot. Exit 0 betyder två observerade root-scheman, inte faktisk historisk täckning. Exit 2, STOP eller oväntad output: avbryt och återrapportera; kör inte igen, ta inte bort godkännandefil eller förbrukad markör. Request_attempts_upper_bound är ett konservativt övre tak för arbetardispatch, inte verifierat antal wire-requests.

Nästa: bedöm det sanerade utfallet, dokumentera observationerna och utred historiska datum/versionsmöjligheter separat. Inga raster/tile/AOI/query, faktisk urvals- eller modellutvärdering, Azure, native/XML, installation eller kundpublicering godkända. Befintliga 5+5, 2022–2025, 60/360, source-rights/custody/F03/F04/Norrbotten/Satmosaik-grindar oförändrade.


## STOP history — Python preflight, owner report 2026-12-19

[#1812](https://github.com/dahlinrobert-lgtm/Skog/pull/1812) merged at 1ca327914ab20e46f858deb2c08e34153ff88252; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50479534236) success. Owner reports JA followed by `STOP at stage: python; do not retry or remove files.` The stage is before custody/code staging, approval creation and live dispatch; transcript indicates no attempted supplier GET or GitHub code download by this block, not independent machine-state proof. Exact launcher resolution/exit/assertion failure unknown because errors are suppressed. Do not retry activation, remove files or infer source availability. Separate local read-only Python diagnosis only. It queries launcher installed-version listing, never requests installation or a missing version, and invokes a unique existing local executable directly only if it passes local path checks. No Python packages, network, code download, approval or consumed marker use. Output only counts/booleans/exit code, no paths. The PowerShell block was reviewed but not executed or parsed here. If ambiguous, stop and return result; no fallback.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $R = [ordered]@{
        status = 'blocked'
        stage = 'launcher'
        launcher_count = 0
        default_source_string = $false
        launcher_local_safe = $false
        list_exit = $null
        python312_candidates = 0
        interpreter_local_safe = $false
        probe_exit = $null
        flags = $null
    }
    function Safe-Exe([string]$Path) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or
            [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
        $F = Get-Item -LiteralPath $Path -Force
        if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or
            ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
        $Path = $F.Directory.FullName
        for ($i = 0; $i -lt 24; $i++) {
            $D = Get-Item -LiteralPath $Path -Force
            if ($D -isnot [IO.DirectoryInfo] -or
                ([long]$D.Attributes -band 0x441400) -ne 0) { throw 'stop' }
            if ($null -eq $D.Parent) { return }
            $Path = $D.Parent.FullName
        }
        throw 'stop'
    }
    try {
        $Apps = @(Get-Command py.exe -CommandType Application -All -ErrorAction SilentlyContinue)
        $R.launcher_count = $Apps.Count
        $Default = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
        $R.default_source_string = ($null -ne $Default -and $Default.Source -is [string])
        if ($Apps.Count -ne 1 -or -not $R.default_source_string) { throw 'stop' }
        $Launcher = $Apps[0].Source
        Safe-Exe $Launcher
        $R.launcher_local_safe = $true
        $R.stage = 'installed_versions'
        $Listing = @(& $Launcher -0p 2>$null)
        $R.list_exit = $LASTEXITCODE
        if ($R.list_exit -ne 0) { throw 'stop' }
        $Found = @()
        foreach ($Line in $Listing) {
            if ($Line -match '^\s*-(?:V:(?:PythonCore/)?)?3\.12(?:-64|-32)?\s+(?:\*\s+)?(?<exe>[A-Za-z]:\\.+?\.exe)\s*$') {
                $Found += $Matches['exe']
            }
        }
        $R.python312_candidates = $Found.Count
        if ($Found.Count -ne 1) { throw 'stop' }
        $R.stage = 'interpreter'
        $Interpreter = $Found[0]
        Safe-Exe $Interpreter
        $R.interpreter_local_safe = $true
        $R.stage = 'flags'
        $Probe = & $Interpreter -I -S -B -c "import json,sys,os; print(json.dumps(dict(os_windows=os.name=='nt',version_312=sys.version_info[:2]==(3,12),isolated=bool(sys.flags.isolated),no_site=bool(sys.flags.no_site),dont_write_bytecode=bool(sys.dont_write_bytecode))))" 2>$null
        $R.probe_exit = $LASTEXITCODE
        if ($R.probe_exit -ne 0) { throw 'stop' }
        $Check = $Probe | ConvertFrom-Json
        $R.flags = [ordered]@{
            os_windows = ($Check.os_windows -eq $true)
            version_312 = ($Check.version_312 -eq $true)
            isolated = ($Check.isolated -eq $true)
            no_site = ($Check.no_site -eq $true)
            dont_write_bytecode = ($Check.dont_write_bytecode -eq $true)
        }
        $R.status = 'python_diagnostic_complete'
    } catch { }
    $R | ConvertTo-Json -Depth 4 -Compress
}
```

Return only the JSON line. After diagnosis, review correction and ask separately before any further attempt at live metadata. Prior run remains stopped, not replayed. No source coverage/reference or evaluation inferred.


## STOP history — ambiguous launcher; direct registry-only diagnosis (completed)

[#1814](https://github.com/dahlinrobert-lgtm/Skog/pull/1814) merged at f1b46f5e9c044d637dd04ff87f89a6da79b44eba; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480189600) success. Owner diagnostic reported blocked/launcher, launcher_count=2, default_source_string=false; no launcher executed, list_exit/probe_exit null, no interpreter findings. This establishes ambiguous command discovery; it is consistent with the earlier preflight's use of Get-Command.Source, not proof of the exact swallowed exception. Do not select either launcher arbitrarily or retry the live block.

Follow-up uses only fixed PythonCore 3.12/3.12-32 InstallPath keys in HKCU/HKLM in both registry views (read-only, maximum eight keys), based on [PEP 514](https://peps.python.org/pep-0514/). Require literal local path, consistent explicit/default path, exactly one distinct registered executable after case-insensitive deduplication. No arbitrary registry enumeration; missing or ambiguous registrations stop. Check executable/ancestors on fixed disk, no reparse/offline/recall, then direct existing python.exe isolated flag probe, SHA-256 checked before/after. Hash is local byte continuity evidence, not publisher proof. No launcher, installation, download, source, approval, or supplier access; no file changes intended. Output only sanitized counts/flags/hash. Not executed or parsed in assistant PowerShell environment.

Copy only the following diagnostic (prior executable blocks historical):

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $R = [ordered]@{
        status = 'blocked'
        stage = 'registry'
        registration_hits = 0
        distinct_interpreters = 0
        interpreter_local_safe = $false
        interpreter_sha256 = $null
        probe_exit = $null
        flags = $null
    }
    function Safe-Exe([string]$Path) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or
            [IO.Path]::GetFullPath($Path) -ine $Path -or
            [IO.Path]::GetFileName($Path) -ine 'python.exe' -or
            [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
        $F = Get-Item -LiteralPath $Path -Force
        if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt 67108864 -or
            ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
        $Path = $F.Directory.FullName
        for ($i = 0; $i -lt 24; $i++) {
            $D = Get-Item -LiteralPath $Path -Force
            if ($D -isnot [IO.DirectoryInfo] -or
                ([long]$D.Attributes -band 0x441400) -ne 0) { throw 'stop' }
            if ($null -eq $D.Parent) { return }
            $Path = $D.Parent.FullName
        }
        throw 'stop'
    }
    try {
        $Candidates = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($Hive in @([Microsoft.Win32.RegistryHive]::CurrentUser,[Microsoft.Win32.RegistryHive]::LocalMachine)) {
            foreach ($View in @([Microsoft.Win32.RegistryView]::Registry64,[Microsoft.Win32.RegistryView]::Registry32)) {
                $Base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($Hive,$View)
                try {
                    foreach ($Tag in @('3.12','3.12-32')) {
                        $K = $Base.OpenSubKey(('SOFTWARE\Python\PythonCore\' + $Tag + '\InstallPath'),$false)
                        if ($null -eq $K) { continue }
                        try {
                            $R.registration_hits++
                            $Option = [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames
                            $Install = $K.GetValue('', $null, $Option)
                            $Exe = $K.GetValue('ExecutablePath', $null, $Option)
                            if ($Install -isnot [string] -or $Install -notmatch '^[A-Za-z]:\\') { throw 'stop' }
                            $Expected = [IO.Path]::Combine($Install,'python.exe')
                            if ($null -eq $Exe) { $Exe = $Expected }
                            if ($Exe -isnot [string] -or $Exe -ine $Expected) { throw 'stop' }
                            if ($Exe -notmatch '^[A-Za-z]:\\' -or [IO.Path]::GetFullPath($Exe) -ine $Exe) { throw 'stop' }
                            [void]$Candidates.Add($Exe)
                        } finally { $K.Dispose() }
                    }
                } finally { $Base.Dispose() }
            }
        }
        $R.distinct_interpreters = $Candidates.Count
        if ($Candidates.Count -ne 1) { throw 'stop' }
        $R.stage = 'interpreter'
        $Interpreter = @($Candidates)[0]
        Safe-Exe $Interpreter
        $R.interpreter_local_safe = $true
        $Hash = (Get-FileHash -LiteralPath $Interpreter -Algorithm SHA256).Hash.ToLowerInvariant()
        $R.stage = 'flags'
        $Probe = & $Interpreter -I -S -B -c "import json,sys,os; print(json.dumps(dict(os_windows=os.name=='nt',version_312=sys.version_info[:2]==(3,12),isolated=bool(sys.flags.isolated),no_site=bool(sys.flags.no_site),dont_write_bytecode=bool(sys.dont_write_bytecode))))" 2>$null
        $R.probe_exit = $LASTEXITCODE
        if ($R.probe_exit -ne 0) { throw 'stop' }
        Safe-Exe $Interpreter
        if ((Get-FileHash -LiteralPath $Interpreter -Algorithm SHA256).Hash -ine $Hash) { throw 'stop' }
        $Check = $Probe | ConvertFrom-Json
        $R.flags = [ordered]@{
            os_windows = ($Check.os_windows -eq $true)
            version_312 = ($Check.version_312 -eq $true)
            isolated = ($Check.isolated -eq $true)
            no_site = ($Check.no_site -eq $true)
            dont_write_bytecode = ($Check.dont_write_bytecode -eq $true)
        }
        $R.interpreter_sha256 = $Hash
        $R.status = 'python_direct_diagnostic_complete'
    } catch { }
    $R | ConvertTo-Json -Depth 4 -Compress
}
```

Return the JSON only. If blocked, stop; if completed and all flags true, review a separately authorized corrected runbook using the verified direct interpreter. No live retry, no marker deletion, no coverage/evaluation inference.


## STOP history — direct Python 3.12 diagnosis completed; activation held at that time

PR [#1816](https://github.com/dahlinrobert-lgtm/Skog/pull/1816) verified merged at `858ea5a00aad9629fe998754f128090091e14601`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50480955476) success. Owner reports `python_direct_diagnostic_complete`, stage flags, registration_hits=2, distinct_interpreters=1, interpreter_local_safe=true, probe_exit=0 and all five flags true (Windows, 3.12, isolated, no_site, dont_write_bytecode). Local executable hash `4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a` stable before/after probe. Two registrations resolved to one executable, not two Python 3.12 installations. This is owner-reported local continuity, not independent publisher/trust attestation or proof of the exact swallowed #1812 exception. No supplier requests, source reads or approval creation by the reported diagnostic; prior run stopped before custody/staging. All four pinned code blobs on current main equal the reviewed commit c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b (Git blob SHA equality). No activation or code change. The review-only correction below prepares direct fixed-registry resolution with observed executable digest, no launcher, fail closed on ambiguity/hash/flag/continuity or existing approval/marker; retain original intent, pins, scope and all other guards. No runnable corrected activation delivered; no new authorization assumed. Next: explicitly ask owner for a corrected single bounded attempt before assembling/delivering the live block; no repeats or deletion. Actual reference, historical coverage and evaluation still unverified; 0/0 labels. Fixed 5+5, 2022–2025, 60/360 and all source-rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

### Review-only correction fragment (do not execute as an activation)

Reuse the actual owner-tested fixed registry traversal and Safe-Exe checks, requiring one distinct path and the observed executable digest. The fragment below only defines functions; no invocation or supplier access. This is preparation for a subsequently authorized complete block, not a new run instruction. The executable digest is local evidence only, not a publisher signature or DLL/stdlib attestation. No arbitrary fallback or fresh digest substitution.

```powershell
    function Safe-Exe([string]$Path) {
        if ($Path -notmatch '^[A-Za-z]:\\' -or
            [IO.Path]::GetFullPath($Path) -ine $Path -or
            [IO.Path]::GetFileName($Path) -ine 'python.exe' -or
            [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
        $F = Get-Item -LiteralPath $Path -Force
        if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt 67108864 -or
            ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
        $Path = $F.Directory.FullName
        for ($i = 0; $i -lt 24; $i++) {
            $D = Get-Item -LiteralPath $Path -Force
            if ($D -isnot [IO.DirectoryInfo] -or
                ([long]$D.Attributes -band 0x441400) -ne 0) { throw 'stop' }
            if ($null -eq $D.Parent) { return }
            $Path = $D.Parent.FullName
        }
        throw 'stop'
    }
    function Resolve-VerifiedPython312 {
        $Candidates = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach ($Hive in @([Microsoft.Win32.RegistryHive]::CurrentUser,[Microsoft.Win32.RegistryHive]::LocalMachine)) {
            foreach ($View in @([Microsoft.Win32.RegistryView]::Registry64,[Microsoft.Win32.RegistryView]::Registry32)) {
                $Base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($Hive,$View)
                try {
                    foreach ($Tag in @('3.12','3.12-32')) {
                        $K = $Base.OpenSubKey(('SOFTWARE\Python\PythonCore\' + $Tag + '\InstallPath'),$false)
                        if ($null -eq $K) { continue }
                        try {
                            $Option = [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames
                            $Install = $K.GetValue('', $null, $Option)
                            $Exe = $K.GetValue('ExecutablePath', $null, $Option)
                            if ($Install -isnot [string] -or $Install -notmatch '^[A-Za-z]:\\') { throw 'stop' }
                            $Expected = [IO.Path]::Combine($Install,'python.exe')
                            if ($null -eq $Exe) { $Exe = $Expected }
                            if ($Exe -isnot [string] -or $Exe -ine $Expected) { throw 'stop' }
                            if ($Exe -notmatch '^[A-Za-z]:\\' -or [IO.Path]::GetFullPath($Exe) -ine $Exe) { throw 'stop' }
                            [void]$Candidates.Add($Exe)
                        } finally { $K.Dispose() }
                    }
                } finally { $Base.Dispose() }
            }
        }
        if ($Candidates.Count -ne 1) { throw 'stop' }
        $Interpreter = @($Candidates)[0]
        Safe-Exe $Interpreter
        if ((Get-FileHash -LiteralPath $Interpreter -Algorithm SHA256).Hash -ine '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a') { throw 'stop' }
        return $Interpreter
    }
```

When separately authorized, replace only the launcher selection in the historical block with direct resolution via the function above; run the unchanged isolated Python assertion with direct `-I -S -B` (omit launcher-only `-3.12` on all three invocations). Re-resolve and check same path/hash immediately after the flag probe and before inert preflight and final approval creation; repeat the direct path/hash check before dispatch, stop if any mismatch. Require checks again after the inert preflight. Existing scope, exact four GitHub pins, code checks, private host confirmation, fixed approval intent, create-only and consumed marker protections remain; do not generate or remove a marker here. No alternate intent, retry, installation or download at this review stage. Prior no-retry instruction remains in force until a separate explicit owner authorization of the corrected attempt. No completed Windows validation of the assembled corrected block yet; the fragment is derived from the successful owner diagnostic, not separately executed. The next live attempt, if approved, has at most one GET per fixed service in the existing order and stops on first failure. No raster, query, AOI, credentials, historical coverage inference, evaluation or publication.


## Historisk korrigerad engångskörning (förbrukad)

PR [#1818](https://github.com/dahlinrobert-lgtm/Skog/pull/1818) verified merged at `6e17bd06daa65c5f07dc84ff5b1653bc864beba1`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50481440168) success. Owner explicitly renewed approval after the stopped attempt for one corrected run from their private Windows host with the previously diagnosed direct Python 3.12 interpreter, maximum two metadata requests to the same fixed roots, no raster retrieval or repetition. The current block below assembled from the historical authorized block and the #1818 review-only resolver. Unique fixed registry resolution with the observed executable SHA-256 pin, direct -I -S -B on all three launches, five path/digest continuity checks (after flags, before/after inert preflight, before approval creation and before dispatch). Old blocks historical; no alternative selector, intent, or retry. Existing scope/proxy, fixed-drive, four GitHub source pins, inert zero-attempt check, approval expiry/create-only/consumed-marker guards unchanged. All four main blobs match pinned commit c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b; exact SHA-256 and Python AST parse verified locally, inert candidate executed locally without arguments: status blocked, confirmation_required, exit 2, request_attempts_upper_bound=0, approval_consumed=false. Static text comparison confirms original custody-to-dispatch block unchanged except direct invocation and five continuity checks (only four of these inside custody onward), one activation call, no deletion. These checks are not a PowerShell runtime parse or Windows activation test; no PowerShell available in assistant environment. No live requests, no code changes, no approval/marker created by assistant. Owner only after merge/green checks: copy the last complete PowerShell block once, confirm private host JA, return only final sanitized JSON plus exit code or STOP line. Four GitHub pinned source downloads separate from the maximum two supplier root requests; stop on first failure, never repeat/remove files. No actual historical coverage/reference/evaluation, 0/0 labels; no original data, raster, query, AOI, Azure, native/XML, installation or customer publication. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next: review observed root schemas or blocked outcome without retry; any expansion needs separate explicit approval.

**Kör endast en gång efter merge och gröna kontroller, på din privata Windowsdator utan arbetsgivar-VPN/proxy.** Kopiera hela det sista blocket nedan. Skriv JA endast när villkoren gäller. Inga installationer; fyra kodhämtningar från GitHub, separat från högst två metadataanrop. Vid STOP eller oväntat utfall: kör inte igen och ta inte bort några filer. Delge bara sista sanerade JSON-raden och exitkod, eller STOP-raden. Ingen rå sökväg, traceback, rå servicebody, approvalfil eller credential. SHA-256 är observerad lokal kontinuitet, inte publisher-/DLL-/stdlib-attestation. Faktisk lokal PowerShell-körning och live-TLS är ej tidigare verifierade.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        $Answer = Read-Host 'Privat Windowsdator, utan arbetsgivar-VPN/proxy, korrigerad engangskorning? Skriv JA'
        if ($Answer -cne 'JA') { throw 'stop' }
        foreach ($Name in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','SSLKEYLOGFILE')) {
            if (-not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) { throw 'stop' }
        }

        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                ([IO.Path]::GetFullPath($Path) -ine $Path) -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
            for ($Depth = 0; $Depth -lt 24; $Depth++) {
                $Dir = Get-Item -LiteralPath $Path -Force
                if ($Dir -isnot [IO.DirectoryInfo] -or $Dir.PSIsContainer -ne $true -or
                    ([long]$Dir.Attributes -band 0x441400) -ne 0) { throw 'stop' }
                if ($null -eq $Dir.Parent) { return }
                $Path = $Dir.Parent.FullName
            }
            throw 'stop'
        }
        function Safe-File([string]$Path, [long]$Cap) {
            $F = Get-Item -LiteralPath $Path -Force
            if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt $Cap -or
                ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
        }

        function Safe-Exe([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path -or
                [IO.Path]::GetFileName($Path) -ine 'python.exe' -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
            $F = Get-Item -LiteralPath $Path -Force
            if ($F -isnot [IO.FileInfo] -or $F.Length -lt 1 -or $F.Length -gt 67108864 -or
                ([long]$F.Attributes -band 0x441400) -ne 0) { throw 'stop' }
            $Path = $F.Directory.FullName
            for ($i = 0; $i -lt 24; $i++) {
                $D = Get-Item -LiteralPath $Path -Force
                if ($D -isnot [IO.DirectoryInfo] -or
                    ([long]$D.Attributes -band 0x441400) -ne 0) { throw 'stop' }
                if ($null -eq $D.Parent) { return }
                $Path = $D.Parent.FullName
            }
            throw 'stop'
        }
        function Resolve-VerifiedPython312 {
            $Candidates = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
            foreach ($Hive in @([Microsoft.Win32.RegistryHive]::CurrentUser,[Microsoft.Win32.RegistryHive]::LocalMachine)) {
                foreach ($View in @([Microsoft.Win32.RegistryView]::Registry64,[Microsoft.Win32.RegistryView]::Registry32)) {
                    $Base = [Microsoft.Win32.RegistryKey]::OpenBaseKey($Hive,$View)
                    try {
                        foreach ($Tag in @('3.12','3.12-32')) {
                            $K = $Base.OpenSubKey(('SOFTWARE\Python\PythonCore\' + $Tag + '\InstallPath'),$false)
                            if ($null -eq $K) { continue }
                            try {
                                $Option = [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames
                                $Install = $K.GetValue('', $null, $Option)
                                $Exe = $K.GetValue('ExecutablePath', $null, $Option)
                                if ($Install -isnot [string] -or $Install -notmatch '^[A-Za-z]:\\') { throw 'stop' }
                                $Expected = [IO.Path]::Combine($Install,'python.exe')
                                if ($null -eq $Exe) { $Exe = $Expected }
                                if ($Exe -isnot [string] -or $Exe -ine $Expected) { throw 'stop' }
                                if ($Exe -notmatch '^[A-Za-z]:\\' -or [IO.Path]::GetFullPath($Exe) -ine $Exe) { throw 'stop' }
                                [void]$Candidates.Add($Exe)
                            } finally { $K.Dispose() }
                        }
                    } finally { $Base.Dispose() }
                }
            }
            if ($Candidates.Count -ne 1) { throw 'stop' }
            $Interpreter = @($Candidates)[0]
            Safe-Exe $Interpreter
            if ((Get-FileHash -LiteralPath $Interpreter -Algorithm SHA256).Hash -ine '4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a') { throw 'stop' }
            return $Interpreter
        }

        $Stage = 'python'
        $Py = Resolve-VerifiedPython312
        & $Py -I -S -B -c "import sys,os; assert os.name=='nt' and sys.version_info[:2]==(3,12) and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode"
        if ($LASTEXITCODE -ne 0) { throw 'stop' }

        if ((Resolve-VerifiedPython312) -ine $Py) { throw 'stop' }

        $Stage = 'custody'
        $Parent = Join-Path $env:LOCALAPPDATA 'Skogssikt'
        Safe-Directory $Parent
        $Custody = Join-Path $Parent 'LaserMetadataOneShot'
        if (-not (Test-Path -LiteralPath $Custody)) {
            New-Item -ItemType Directory -Path $Custody | Out-Null
        }
        Safe-Directory $Custody
        $Intent = 'laser-two-root-metadata-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')
        $Consumed = Join-Path $Custody ($Intent + '.consumed')
        if ((Test-Path -LiteralPath $Approval) -or (Test-Path -LiteralPath $Consumed)) { throw 'stop' }

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserRoot-code-' + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $Root | Out-Null
        Safe-Directory $Root
        $Scripts = Join-Path $Root 'scripts'
        New-Item -ItemType Directory -Path $Scripts | Out-Null
        Safe-Directory $Scripts
        $Commit = 'c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b'
        $Entry = 'sentinel_reference_laser_activation_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_activation_candidate.py' = '00c492e217089c7463c55ec1a83048b491d63a73ff74e1450706956c2204e700'
            'sentinel_reference_laser_composed.py' = 'fd4d268e164ef7751643130a3d40707b4509adf95fe237921c9cc2106da3c390'
            'sentinel_reference_laser_https_transport.py' = 'fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9'
            'sentinel_reference_laser_service_metadata.py' = 'c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080'
        }
        foreach ($Name in $Pins.Keys) {
            $Dest = Join-Path $Scripts $Name
            $Uri = 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/' + $Commit + '/scripts/' + $Name
            Invoke-WebRequest -UseBasicParsing -MaximumRedirection 0 -TimeoutSec 30 -Uri $Uri -OutFile $Dest
            Safe-File $Dest 65536
            if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash -ine $Pins[$Name]) { throw 'stop' }
        }

        $Stage = 'inert_preflight'
        $Script = Join-Path $Scripts $Entry
        if ((Resolve-VerifiedPython312) -ine $Py) { throw 'stop' }
        $Preflight = & $Py -I -S -B $Script
        $PreflightExit = $LASTEXITCODE
        $Check = $Preflight | ConvertFrom-Json
        if ($PreflightExit -ne 2 -or $Check.status -ne 'blocked' -or
            $Check.reason -ne 'confirmation_required' -or
            $Check.request_attempts_upper_bound -ne 0 -or
            $Check.approval_consumed -ne $false) { throw 'stop' }

        if ((Resolve-VerifiedPython312) -ine $Py) { throw 'stop' }

        $Stage = 'final_code_check'
        Safe-Directory $Scripts
        if (@(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 4) { throw 'stop' }
        foreach ($Name in $Pins.Keys) {
            $Dest = Join-Path $Scripts $Name
            Safe-File $Dest 65536
            if ((Get-FileHash -LiteralPath $Dest -Algorithm SHA256).Hash -ine $Pins[$Name]) { throw 'stop' }
        }
        Safe-Directory $Custody
        if ((Test-Path -LiteralPath $Approval) -or (Test-Path -LiteralPath $Consumed)) { throw 'stop' }

        $Stage = 'approval_create_once'
        if ((Resolve-VerifiedPython312) -ine $Py) { throw 'stop' }
        $Deps = [ordered]@{}
        foreach ($Name in $Pins.Keys) {
            if ($Name -cne $Entry) { $Deps[$Name] = $Pins[$Name] }
        }
        $Record = [ordered]@{
            intent = $Intent
            owner_confirmed = $true
            activation_sha256 = $Pins[$Entry]
            dependency_sha256 = $Deps
            expires_utc = [DateTime]::UtcNow.AddMinutes(30).ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [Globalization.CultureInfo]::InvariantCulture)
        }
        $Bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Record | ConvertTo-Json -Depth 4 -Compress))
        if ($Bytes.Length -lt 1 -or $Bytes.Length -gt 4096) { throw 'stop' }
        $Stream = [IO.File]::Open($Approval, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
        try {
            $Stream.Write($Bytes, 0, $Bytes.Length)
            $Stream.Flush($true)
        } finally { $Stream.Dispose() }
        Safe-File $Approval 4096
        $ApprovalHash = (Get-FileHash -LiteralPath $Approval -Algorithm SHA256).Hash.ToLowerInvariant()

        $Stage = 'one_shot'
        if ((Resolve-VerifiedPython312) -ine $Py) { throw 'stop' }
        Write-Host 'SHA-256 and inert preflight verified. Starting one authorized attempt; no retry.'
        $Result = & $Py -I -S -B $Script --confirm-owner-one-shot-root-metadata-only $ApprovalHash
        $ExitCode = $LASTEXITCODE
        $Result
        Write-Host ('Probe exit code: ' + $ExitCode)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```

Vid exit 0: två observerade root-scheman, inte faktisk historisk täckning. Vid exit 2/STOP: stoppa; ingen upprepning, ändring av intent eller borttagning av markör. Rapportera endast sanerat utfall. Ingen nästa liveaktivitet utan separat beslut.


## Ägarkörning förbrukad – HTTP-status och nästa grind

PR [#1820](https://github.com/dahlinrobert-lgtm/Skog/pull/1820) verified merged at `701ab48c1ec201a7e7a97dbaa30ed51ca0e7683b`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50481914782) success. Owner-supplied sanitized Windows transcript: JA, SHA-256 and inert preflight verified, `status=blocked, reason=http_status, request_attempts_upper_bound=1, approval_consumed=true, services=[], actual_historical_coverage_verified=false, actual_reference_verified=false, model_evaluation_authorized=false`, exit 2. Code-path review of the unchanged pinned activation/transport/receipt/schema: the first tree-height ImageServer worker was dispatched and received a response with status not equal to 200 under the candidate's reported execution; second scan-date MapServer was not attempted. The dispatch count is a conservative upper bound, not a measured wire counter. HTTP response implies progress through connect/request/getresponse under this implementation, not independent proof of server identity or source availability. The exact numerical status, headers, responder and response body were not retained or returned. Could be non-200 2xx, redirect, access denial, missing route, throttling or server error; no specific cause established. No error body read by application code; no metadata schema observed, no historical/coverage/reference evidence. Owner report indicates intent laser-two-root-metadata-20261219-v1 consumed; never repeat, delete approval/marker or switch intent/host to circumvent stop. No local custody inspection by assistant.

New [synthetic regression](../tests/test_sentinel_reference_laser_activation_candidate.py) exercises the actual pinned exchange and receipt/activation plan with fake connections for 17 non-200 statuses; exact owner-shaped result, one dispatch/GET to first root only, no headers/body read, both objects closed, no output status number. Local 38/38 transport/composed/activation tests pass (13 activation, 13 composed, 12 transport). CI floors updated to 372 and Windows activation 13; hosted verification pending. No change to production/activation code or service URLs, no real requests or new approval. This runbook marked consumed and historical. Next: clarify the canonical public tree-height root and access requirements with provider using existing documentary links, ask about historical raster version availability and scan-date field semantics. Prepare only offline diagnostic contract for a bounded numeric HTTP status in a future separately reviewed candidate (no raw headers/body, no retry/redirect, no activation). Do not claim exact old status can be recovered. Any later real attempt requires separate explicit authorization and a reviewed new intent, not a reset/replay of this one. Actual independent labels 0/0, fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. No source bytes, hydration, raster/query/AOI, Azure, native/XML, installation, evaluation or publication.

### Förberedd leverantörsfråga (inte skickad)

Hej! Vi läser er tekniska beskrivning för Trädhöjd Laserdata Skog och vill bekräfta vilket publikt REST-root som ska användas för en begränsad anonym metadataförfrågan (f=json), utan rasterhämtning. Den dokumenterade Tradhöjd_3_2/ImageServer-roten gav vid ett enstaka avgränsat försök ett HTTP-svar annat än 200; exakt kod sparades inte. Kan ni bekräfta aktuell kanonisk root, eventuell behörighet eller särskilda åtkomstvillkor, samt om tidigare omgångars historiska trädhöjdsraster finns tillgängliga som versions- eller arkivdata? Vi vill även gärna bekräfta den dokumenterade skanningsdatumtjänstens kanoniska root och vilka datumfält som beskriver själva laserskanningen, inte publicering. Inga ytterligare anrop planeras innan förutsättningarna klargjorts. Tack!

Ingen kontakt skickad och inga nya API-anrop i detta arbete. Ett leverantörssvar är inte i sig ägargodkännande för ny teknisk åtkomst.


## Offline numerisk HTTP-statusdiagnostik – ingen ny körning

PR [#1822](https://github.com/dahlinrobert-lgtm/Skog/pull/1822) verified merged at `78d7417af1fbea04b877c350066552e3cf9b011d`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50482370101) Linux job 155767006892 logs 372/372 OK; Windows job 155767006531 logs 13 composed/13 activation OK; PR UI and snapshot checks success. Owner continues offline development only. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked; old exact HTTP status irrecoverable from sanitized transcript. Provider clarification draft in this runbook not sent by assistant; no new API requests.

New independent [offline diagnostic contract](../scripts/sentinel_reference_laser_http_status_contract.py) and [tests](../tests/test_sentinel_reference_laser_http_status_contract.py): fixed role index 0/1, exact integer 100–599 (no bool, subclass, float, string or coercion), or null when no status observed, derived category and fixed reason, strict canonical receipt shape/type/role and false authority fields. Non-200 remains blocked; 200 is explicitly http_200_unvalidated and does not permit schema/second root/activation. No response body, headers, Location, URL, exception, credential or arbitrary text accepted; invalid inputs raise fixed reasons. No transport, I/O, approval/marker/custody access, retry or redirect integration; default and arbitrary CLI invocations inert (exit 2, zero network requests). Receipt validation checks consistency, not authenticity/worker provenance; a different consistent numeric status cannot be distinguished without separate trusted worker binding. No retrospective claim. All four historical pinned code blobs on branch match c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, no modifications to them or existing service plan. Isolated local Python 3.12.16 tests 10/10 OK, exhaustive 500 statuses x 2 fixed roles plus malformed/authority/mutation/CLI cases; CI minimum 382 and separate Windows offline 10-case step (hosted pending). No real source/reference/coverage/evaluation evidence, actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after merge/green CI: provider confirms canonical anonymous root/access, historic version availability and scan-date field semantics; review synthetic-only transport/worker binding of new numeric receipt including non-200 stop-order, no headers/body/redirect/retry, 200 still subject to full schema gate. Any future live candidate needs separately reviewed code/pins and explicit fresh distinct scoped authorization; never replay/reset consumed intent. No raster, original data, hydration, query/AOI, Azure, native/XML, installation, evaluation or publication.

Samtliga gamla PowerShell-block förblir förbrukade/historiska. Ingen ny ägarkörning eller åtgärd i lokal custody behövs nu. Leverantörsfrågan ovan kan skickas manuellt efter ägarens beslut; ingen kontakt skickad här.


## Syntetisk HTTP-statusbindning och oberoende dokumentgranskning

PR [#1826](https://github.com/dahlinrobert-lgtm/Skog/pull/1826) verified merged at `ae591e9a6029385f85ce0d239ff0a2a2d6e92623`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50483056551) Linux job 155769102627 logs 382/382 OK, Windows job 155769102862 logs 13 composed/13 activation/10 diagnostic OK; PR UI/snapshot success. Owner prefers independent public documentary clarification rather than provider contact; no new API request, no provider communication. Prior consumed intent laser-two-root-metadata-20261219-v1 remains blocked.

Documentary recheck only: provider [product description v4, 2026-05-13 pp. 2–4](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-tradhojd-laserdata-skog---produktbeskrivning.pdf#page=3) corroborates current candidate public tree-height root and geodpags scan metadata root, describes generations 2 (2016–25) and 3 (from 2025), updates when new laser data arrive and multiple acquisition dates per 2.5-km grid cell; not a version archive or dated pixel proof. [Technical specification 2026-05-13 pp. 2,4](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-skog---teknisk-beskrivning.pdf#page=4) names layer 0 and acquisition example fields `Datum`, `Lov_Avlov`; p. 2 geodapgs spelling conflicts with p. 4 geodpags and product p. 3. Example on p. 4 describes earlier rounds, not verified current schema. [Separate NH technical description 2026-05-20 p. 3](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-nh---teknisk-beskrivning.pdf#page=3) lists Samverkan rather than Publikt; not an interchangeable public fallback. Public documents therefore support unchanged chosen URLs at documentary level; no live anonymous access or historic version availability established. No API pages opened directly, no query/export/FTP/download/credential used. Old HTTP status remains unknowable; no source-specific access/rights expansion.

New [synthetic-only numeric binding](../scripts/sentinel_reference_laser_http_status_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_http_status_rehearsal.py) use unchanged pinned exchange and supervisor with unconditional fake factory, fixed two ordered roles and synthetic fixtures, capture numeric status at fake getresponse, bind to nonce/index/contract and exact canonical diagnostic plus legacy schema receipt. Cross-check status vs legacy failure/success and synthetic fixture; no non-200 headers/body, no retry/redirect, first failure stops second; null means no response, HTTP 200 still requires full existing schema gate. Second failure retains only completed first schema; local failure does not fabricate diagnostic. CLI always inert, no live candidate or approval/custody path. Correlation/fixture consistency is not live cryptographic attestation; a compromised real worker could still forge a coherent receipt. All four historical pinned code blobs on main match c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, no modifications to them or existing service plan. Local isolated Python 3.12.16 tests 10/10 OK including real spawned fake workers, 13 non-200 variants, no response, schema failure, cross-role/same-role replay and manipulated envelopes; CI minimum 392 and Windows separate 10 tests, hosted pending. No source/reference/coverage/evaluation evidence, actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: review isolated future diagnostic activation design and independently clarify documentary historic version and field semantics; no provider contact required at present. Any new real metadata request requires separately reviewed/pinned candidate, distinct explicitly authorized intent, no repeat/reset of consumed intent. No raster, source bytes, hydration, query/AOI, Azure, native/XML, installation, evaluation or publication.

Alla äldre körblock förblir förbrukade/historiska. Ingen lokal ägaråtgärd krävs i detta steg.


## Avgränsad statusdiagnostik – kandidat, inte körinstruktion

PR [#1830](https://github.com/dahlinrobert-lgtm/Skog/pull/1830) verified merged at `839e9c2a3285cf99f2a43d76ba484cefce2beeb1`, reconciled head f6bb38b3410a3177c33e18098cf79f8dab5e1be8 preserves both handover histories and all seven changes. [Reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50501350055) Linux job 155825191196 logs 392/392 OK, Windows job 155825190916 logs 13 composed/13 activation/10 status/10 binding OK; PR UI/snapshot success. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked; no new approval.

[Status-only candidate](../scripts/sentinel_reference_laser_http_status_probe_candidate.py) and [tests](../tests/test_sentinel_reference_laser_http_status_probe_candidate.py) deliberately narrow a possible future distinct diagnostic to first tree-height root only (one fixed GET attempt upper bound; second role rejected before factory). No default connection factory, no activation, no approval/marker/custody path; any CLI argument inert exit 2 with zero requests. Private primitive requires explicit injected factory; not a security sandbox, a supplied real factory could access the network, do not invoke with one. Platform TLS certificate/hostname checks and TLS >= 1.2, fixed host/path, no redirect/retry/reconnect, no credential, no app-level header/Location/reason-phrase or body read even on 200. HTTP library may parse/read ahead protocol bytes; not a total wire-byte cap or a full schema probe. Exact bounded numeric status only with canonical diagnostic, all authority flags false. Missing/invalid/late status or unverified cleanup fail closed, no fabricated code, fixed reasons. Status 200 does not establish schema; first-root status only is proposed to minimize future supplier requests, not approved for live execution. Local isolated Python 3.12.16 tests 12/12 OK including fake spawned worker, status boundaries, wrong role, no-body/headers, late response, cleanup and exception sanitization; hosted CI minimum 404 and Windows targeted 12 staged, pending. Future live worker correlation, exact code/dependency pins, reviewed local create-only distinct approval/consumed record and expiry, isolation and preflight still required; no new intent issued or runnable command. Four historical pinned code blobs on current main equal reviewed c25be7c74f1bbfc2fd9d1b65224cd62c74bf407b, unchanged.

Independent public documentation review only: Skogsstyrelsen [FTP product information, updated 2026-11-10](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) lists the newer tree-height product from 2018 onward for download, but earlier NH tree-height raster 2009–2016 separately in the geodatasamverkan participation context. No claim of entitlement or that the newer downloadable product exposes all prior versions; the page identifies no such raster archive. Lantmäteriet [Geotorget FAQ, Höjddata](https://www.lantmateriet.se/sv/geotorget-produktstod/fragor-och-svar/) distinguishes fixed nationwide NH acquisition from continuously updated skog acquisition; [Laserdata Nedladdning skog product description](https://www2.lantmateriet.se/globalassets/geodata/geodataprodukter/hojddata/pb_laserdata_nedladdning_skog.pdf#page=3) is classified point-cloud data, not a prederived tree-height raster archive. These are candidate documentary tracks with separate rights/cost/processing/custody gates, not an available substitute or permission to derive/download. No FTP/API connection, login, credential, source bytes, supplier communication or new evidence of historical coverage/actual reference. Actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after merge/green CI: prepare isolated, inert owner-gate candidate for one first-root status-only intent with strict new approval binding/receipt correlation and synthetic replay/cleanup tests; obtain separate explicit authorization only after review. Independently document archival access and date/coverage limitations; do not reset old intent. No raster, query/AOI, Azure, native/XML, installation, evaluation or publication.

Alla äldre körblock är förbrukade/historiska. Ingen lokal ägaråtgärd eller ny godkännandefil behövs nu.


## Syntetisk separat engångsgrind – ingen körinstruktion

PR [#1835](https://github.com/dahlinrobert-lgtm/Skog/pull/1835) verified merged at `0d4e77253cf57e2fdc5eaa35c48533d5f9ecf334`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50502135127) Linux job 155827621133 logs 404/404 OK; Windows job 155827621343 logs 13 composed/13 activation/10 status/10 binding/12 candidate OK, 58 targeted total; PR UI/snapshot success. Historical consumed intent laser-two-root-metadata-20261219-v1 remains blocked. No live authorization issued.

New [synthetic-only distinct gate rehearsal](../scripts/sentinel_reference_laser_http_status_gate_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_http_status_gate_rehearsal.py): synthetic intent and confirmation are not live owner approval. Bounded strict JSON/duplicate-key and exact scope/digest/code/dependency/UTC expiry checks (max 30 min), four exact dependency SHA-256 pins, gate self digest, local path and bounded raw-byte checks. LF checkout attributes for gate, probe and status contract added, existing pins unchanged. Disposable synthetic custody only; create-only marker with fsync before dispatch, no retry/deletion by gate, existing marker/marker-write failure blocks. Concurrent test has exactly one winning marker creation. One fixed spawned fake worker, receipt bound to role/index/contract/nonce/approval digest and expected synthetic status; canonical diagnostic with all authority flags false; HTTP 200 remains blocked and unvalidated, malformed or replayed receipt discarded, supervisor timeout/cleanup failure leaves marker consumed. Default and arbitrary CLI inert exit 2, no live factory, real approval file path, owner custody access, provider requests or runnable command. Private test seams and local trusted non-adversarial custody are not OS sandbox, cryptographic owner identity, global replay ledger or live worker attestation; timestamps injected for tests, temporary marker lifecycle not a real retention policy, exact isolated staging/import-origin/owner Python and local fixed-drive preflight still required for future candidate. Local isolated Python 3.12.16 tests 13/13 OK; CI minimum 417 and Windows targeted 13 staged, hosted pending. No new historical source evidence; prior documentary distinction of 2018 onward public product vs NH separate access and raw point-cloud candidate remains, not confirmed version history/coverage or entitlement. Actual independent labels 0/0. Fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: review actual distinct owner activation candidate design including exact isolated bundle/import origin, verified direct Python, fresh Windows custody/expiry and trusted spawned real factory wiring, strict final receipt shape and no body/header read, with synthetic tests only before separate owner approval. No real intent issued, no old marker reset, no API/FTP request, supplier communication, raster, query/AOI, Azure, native/XML, installation, evaluation or publication.

Ingen ny lokal ägaråtgärd eller godkännandefil behövs nu; samtliga tidigare körblock är historiska.


### 2026-12-19 – First-root owner preflight candidate (offline)

PR [#1838](https://github.com/dahlinrobert-lgtm/Skog/pull/1838) verified merged at `4a83e3b7020e37eb6f45c3f82a7fec4942c7c823`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50504172472) job 155833859365 logs 417/417 OK; Windows job 155833859141 logs 13+13+10+10+12+13 = 71/71 OK; UI and snapshot checks success.

New [first-root owner preflight candidate](../scripts/sentinel_reference_laser_first_root_owner_candidate.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_candidate.py): inert CLI always blocked, no activation or requests. Exact isolated five-file staging layout (four unchanged dependency SHA-256 pins and externally supplied candidate SHA-256), bounded regular-file/ancestor checks with reparse/offline/recall rejection, Windows fixed drive and direct Python 3.12 isolated/no-site/no-bytecode flags and previously owner-reported interpreter digest, proxy/certificate override environment rejection. Import plan inspected with PathFinder before repository execution; rejects preloaded scripts and unexpected namespace/loader/source origin. Proposed distinct intent, strict bounded record with digest, owner confirmation, exact scope and interpreter/code/deps, max 30 min UTC lifetime; old and synthetic intent rejected. Proposed separate custody directory, read-only path/marker existence check; no real approvals or markers created/read/deleted. Proposed final child receipt bound to role/index/nonce/approval digest, exact canonical status with every authority flag false; 200 still unvalidated, no response not fabricated. 14/14 local Python 3.12.16 isolated tests (all 500 numeric statuses, mutation, stale/old approval, distinct custody, inert CLI); Linux CI minimum 431 and Windows targeted 14 staged; hosted pending. Fixed drive test actual only on Windows CI; owner interpreter and private custody not inspected here. Candidate has no wired real factory, actual import/child rechecks, approval-file read or marker consumption; private helpers are not a sandbox, owner identity proof, immutable/anti-TOCTOU guarantee or attestation. Proposed intent name is not an issued intent. Historical consumed intent remains blocked; no repeat/reset. No API/FTP call, raster, query/AOI, original data, Azure, installation, supplier contact, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: integrate fixed owner custody root and bounded approval read, actual isolated import and spawned-child origin/hash checks, create-only durable marker before a single trusted fixed HTTPS worker, then rehearse complete path with fake-only I/O and strict cleanup/receipt checks. Real activation requires separately reviewed final pins and fresh explicit owner approval; no live instructions yet.


### 2026-12-19 – Full first-root owner chain synthetic rehearsal

PR [#1840](https://github.com/dahlinrobert-lgtm/Skog/pull/1840) verified merged at `5ebae1231bcb2b45505c8fcee8cef9ea39c748b2`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505009122) job 155836513059 logs 431/431 OK; Windows job 155836513346 logs 13+13+10+10+12+13+14 = 85/85 OK; UI and snapshot checks success.

New [full-chain synthetic owner rehearsal](../scripts/sentinel_reference_laser_first_root_owner_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_rehearsal.py): separate temporary launcher/bundle/synthetic-custody layout, launcher digest and five unchanged preflight/dependency SHA-256 pins, bounded safe-path/byte checks, actual source-module imports only after namespace/spec checks and rehash; true spawned child starts from launcher target, not a preloaded repository transport module, and repeats bundle/origin, approval digest/expiry and exact marker-content checks. Isolated Python 3.12 required, fixed-drive check on Windows. Bounded synthetic-only approval envelope on disk with nested proposed candidate record as fixture, separate synthetic intent and create-only fsync marker before dispatch; concurrent separate parent processes exactly one winner, no marker deletion or retry. Fixed first-role fake factory only; actual process deadline/kill/reap rehearsal, bounded JSON receipt and exact nonce/approval/role/status validation; HTTP 200 remains blocked and unvalidated; no response not fabricated. CLI always inert. 12/12 local isolated Python 3.12.16 tests, including actual spawn/no response, concurrent process marker, parent and child code/marker mutations, replay, fsync failure, actual stalled worker timeout, malformed receipt and simulated cleanup failure; CI minimum 443 and targeted Windows 12 staged, hosted pending. No real owner approval record or custody touched, no live factory or owner interpreter verification; local fixture root trusted, checks not an OS sandbox, cryptographic owner identity/attestation, anti-TOCTOU guarantee or proof of marker survival across every filesystem/power failure. Process scheduling/cleanup not a hard realtime guarantee. Historical consumed intent and proposed distinct intent unchanged/unissued. No API/FTP call, raster, query/AOI, original data, Azure, installation, supplier contact, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: prepare reviewed actual activation candidate using fixed private Windows custody root, verified direct Python and final code pins, distinct explicit real approval bound to one first-root status-only GET, create-only marker before trusted fixed HTTPS worker and strict child rechecks/receipt/cleanup. Do not execute or deliver live run instructions until separate owner authorization and review; no retry or old intent reset.


### 2026-12-19 – First-root owner activation candidate, approval held

PR [#1842](https://github.com/dahlinrobert-lgtm/Skog/pull/1842) verified merged at `48bca37bc878c9588c6a628b8b4d9a6ccb7a087d`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50505728998) job 155838715361 logs 443/443 OK; Windows job 155838715994 logs 13+13+10+10+12+13+14+12 = 97/97 OK; UI and snapshot checks success.

New [first-root owner activation candidate](../scripts/sentinel_reference_laser_first_root_owner_activation.py) and [tests](../tests/test_sentinel_reference_laser_first_root_owner_activation.py): launcher SHA-256 `a4704269bebbc6c8228fe72ce1e84871bd41d626c65246ff3a122b975046520e` and five unchanged preflight/dependency pins; default, historical and malformed confirmation CLI inert. Fixed existing LOCALAPPDATA/Skogssikt root, GUID-named exact launcher/bundle layout and separate LaserMetadataFirstRootStatus custody, Windows fixed drive and reparse/offline/recall rejection, direct Python 3.12 isolated/no-site/no-bytecode flags and previously owner-reported interpreter digest, proxy/certificate override environment rejection. Distinct proposed intent laser-first-root-status-owner-20261219-v1, bounded exact outer approval includes explicit owner confirmation, private Windows/no employer VPN/proxy and no retry/no raster acknowledgments, launcher hash and nested pinned candidate record, raw approval digest and max 30 min UTC expiry. No record supplied or issued here. Create-only fsync marker before one spawn, no marker deletion/reset/retry; spawned launcher checks runtime, exact namespace/source/import and pins, approval/expiry and exact marker contents again before fixed stdlib HTTPSConnection is passed only to pinned first-root status-only probe. No factory/endpoint parameter through actual CLI, no second root, no redirect/retry, application no body/header read; library may parse/read ahead protocol bytes, not a wire-byte cap. Bounded receipt and parent deadline/kill/reap, HTTP 200 remains blocked and unvalidated, no response not fabricated; all evidence/authority flags false. Output attempt count is upper bound, not a measured network counter. 12/12 local isolated Python 3.12.16 tests, mocked runtime/owner path and supervisor, actual marker and bounded file/approval tests, mocked capture confirms fixed factory without invoking it, actual spawn with benign test fixture; CI minimum 455 and Windows targeted 12 staged, hosted pending. Full live Windows chain and actual owner environment/HTTPS factory untested; earlier #1842 full chain was synthetic only. Trusted local owner machine and fixed staging assumptions, not an OS sandbox, cryptographic owner identity/attestation, anti-TOCTOU guarantee or proof of marker survival across every filesystem/power failure; flags/env checks are not proof of no employer VPN/proxy; scheduling/cleanup not hard realtime. No real approval file, private custody access, supplier call, raster, query/AOI, original data, Azure, installation, evaluation or publication. Historical two-root consumed intent remains blocked, proposed new intent unissued. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: verify final pinned bytes and review an owner runbook with explicit one-time consent for exactly one first-root status-only GET from private Windows using verified direct interpreter, no retry/raster; only after fresh explicit approval stage owner command and record. No live run instructions in this PR. No repeat/reset of old intent.


### 2026-12-19 – First-root activation pins/CI verified; fresh owner consent held

PR [#1843](https://github.com/dahlinrobert-lgtm/Skog/pull/1843) verified merged at `66abcbc780759839da0d377122b8eeda390aa175`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50507162512) job 155843182379 logs 455/455 OK; Windows job 155843182064 logs 13+13+10+10+12+13+14+12+12 = 109/109 OK; UI and snapshot checks success. All six source files on observed main exactly equal merged commit contents and SHA-256 pins independently recalculated; isolated default invocation on local Python 3.12.16 returned exit 2, blocked/confirmation_required, attempt upper bound 0, approval_consumed=false, diagnostic=null and all authority flags false. This did not verify actual owner Windows runtime or live supplier access. 

**Approval held:** proposed scope exactly one first-root status-only GET to the established public tree-height service, on private Windows without employer VPN/proxy using verified direct Python 3.12; no credentials, second root, redirect, retry, application body/header read, source/raster download, query/AOI or model evaluation. New intent laser-first-root-status-owner-20261219-v1 remains unissued; historical consumed two-root intent unchanged. No real approval file created or local custody inspected, no live instructions, API/FTP call, Azure, installation, supplier contact or publication. See [review checklist and fixed pins](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md). Next: obtain fresh explicit owner consent for this exact scope; after this documentation is merged and consent recorded, assemble reviewed PowerShell owner command with six immutable GitHub source downloads (separate from provider request budget), registry-based direct interpreter re-verification, fixed staging and create-only new approval, and fail-closed sanitized output. Do not retry even on a preflight stop without a new review. Actual independent labels 0/0, existing rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

#### Granskad körplan – inte en körinstruktion

**Föreslagen omfattning:** ett enda HTTPS GET mot den fasta trädhöjdsroten `https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json`. Endast numerisk HTTP-status, ingen läsning av svarskropp eller headers i applikationen (HTTP-biblioteket kan internt läsa protokollbytes). Ingen rasterhämtning, omdirigering, upprepning, annan tjänst eller utökad behörighet. HTTP 200 innebär inte verifierat schema, historik eller referensdata. Alla authority flags förblir false. En begäran är en övre gräns, inte ett uppmätt nätverksantal; DNS/TLS kan medföra egna protokolloperationer.

**Frysta källor, commit `66abcbc780759839da0d377122b8eeda390aa175` (ej flytande main):**

| Fil under scripts/ | Byte | SHA-256 |
| --- | ---: | --- |
| sentinel_reference_laser_first_root_owner_activation.py | 14964 | a4704269bebbc6c8228fe72ce1e84871bd41d626c65246ff3a122b975046520e |
| sentinel_reference_laser_first_root_owner_candidate.py | 10611 | f42b9493c7b02a471c95cc2bcb8c5a5c9691646829fde8257139f126187f57cf |
| sentinel_reference_laser_http_status_contract.py | 2868 | a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b |
| sentinel_reference_laser_http_status_probe_candidate.py | 4521 | fa8fcb47106472d655c51f6db44e0c5322e75f4ad8d17e00c63b7a1cd0ca85c8 |
| sentinel_reference_laser_https_transport.py | 7513 | fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9 |
| sentinel_reference_laser_service_metadata.py | 6392 | c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080 |

Totalt 46869 kodbytes. Alla sex filer exakt lika observerad main. Tidigare ägarverifierad direkt Python 3.12 SHA-256 `4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a`; ny lokal kontroll krävs.

**Planerade stoppgrindar efter separat godkännande:**
1. Bekräfta privat Windows utan arbetsgivar-VPN/proxy och engångsramen; avbryt vid proxy-/certifikatöverskrivningsvariabler. Kontrollera direkt tolk via tidigare avgränsade registry-nycklar, en unik interpreter, lokal fast disk, säkra kataloger, exakt digest och isolerade flaggor; använd inte tvetydig py-launcher.
2. Kontrollera separat ny custody under befintlig LOCALAPPDATA/Skogssikt. Stopp om ny approval eller consumed finns; ingen äldre fil får läsas för att återställa, tas bort eller ändras.
3. Först därefter ny GUID-staging med exakt launcher/bundle-layout, sex kodfiler från fryst GitHub-commit utan omdirigering, verifiera byteantal och SHA-256, lokal filtyp/attribut och katalogkedja. Dessa sex GitHub-hämtningar är separata från högst ett anrop till Skogsstyrelsen; ingen annan källa.
4. Inert preflight med direkt tolk, exit 2 och exakt blockerad status, noll attempt upper bound, approval_consumed false, diagnostic null, alla authority flags false. Ny kontroll av kod, tolk och custody före skapande av godkännande.
5. Ny create-only godkännandefil, max 4096 bytes, UTC expiry högst 30 minuter, launcher/candidate/interpreter/dependency pins och exakt scope. Actual CLI binds to file digest; consumed marker created by pinned Python before one spawn. Ingen godkännandefil eller körkommando genererat i denna PR.
6. Sanerad JSON och exitkod endast. Exit 2 är avsiktligt även vid observerad HTTP-status; varken exit 2 eller 200 betyder att datakällan kan användas. Vid stopp: ingen upprepning eller borttagning av filer; invänta granskning. Vid utebliven status går gammal orsak inte att fastställa. Ingen rå response, lokal sökväg eller skärmdump behövs.

**Godkännande som fortfarande saknas:** ägaren behöver uttryckligen godkänna en ny engångskörning av just denna kandidat på privat Windows utan arbetsgivar-VPN/proxy, högst ett statusdiagnostiskt trädhöjds-GET, sex fastpinnade GitHub-kodhämtningar, ingen rasterhämtning eller upprepning. Godkännande av implementation/merge räcker inte. Ingen körning och ingen aktiveringsinstruktion före detta beslut.


### 2026-12-19 – First-root 401 observed; account requirement documented

**Owner-reported real status-only result, 2026-12-19:** authorized first-root PowerShell transcript supplied after #1845 merge. It reports private-scope confirmation and verified inert preflight, one authorized attempt; sanitized receipt contract laser-http-status-diagnostic-v1, service tree_height/index 0, HTTP 401/client_error, reason http_status, status blocked, approval_consumed=true, request_attempts_upper_bound=1, exit 2. All evidence/authority flags false. This establishes owner-reported numeric response, not measured wire count, raw header/body, current schema, historical coverage, entitlement or authentication scheme. No second root was executed in the reported chain. No local custody/marker independently inspected. #1847 was still open at time of review; retain command as historical only. New intent laser-first-root-status-owner-20261219-v1 consumed; historical two-root intent still consumed. Do not retry, reset, delete or reuse either approval.

**Important documentary resolution:** Skogsstyrelsen [Geodata att använda i eget GIS](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) explicitly says an account is needed for raster data in own systems and the same account is used for raster REST and WMS. [Account information and order form](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/anvandarkonto/) (page marked updated 2026-01-19) states account use for each download or service connection, tree-height from 2018 onward accessible for all subject to account, earlier first scan restricted to authorities participating in geodatasamverkan. [REST overview](https://www.skogsstyrelsen.se/rest) describes newer tree-height product as open data and earlier first scan as restricted; [technical description dated 2026-05-13 p.2](https://skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-skog---teknisk-beskrivning.pdf#page=2) names the tested public REST root. Thus account requirement is an evidenced explanation consistent with 401, not proof of precise server authentication challenge or validity of any particular credentials. Open data is not anonymous endpoint access. No direct service request, login, account order, credentials use, supplier communication, raster download, source bytes, query/AOI, Azure, installation, evaluation or publication in this review. Do not guess credentials or scheme; owner checks whether an existing raster account is available, without sharing secrets; otherwise use official order form after owner decision, then design separately approved authenticated status/metadata-only candidate with safe secret handling, no credential logging or persistence in repo, and fixed target. Historical version availability and independent reference coverage still unverified; 0/0 labels. Existing rights, scope, F03/F04/Norrbotten/Satmosaik holds remain.


### 2026-12-19 – First-root owner consent recorded, one-shot command

PR [#1845](https://github.com/dahlinrobert-lgtm/Skog/pull/1845) verified merged at `0c83c2ab904ca6c5a91256f2cd857058b037871c`. Owner explicitly approved in conversation 2026-12-19 the distinct one-shot from private Windows without employer VPN/proxy, verified Python 3.12, six pinned GitHub code downloads, maximum one tree-height status diagnostic GET, no raster, redirect or repeat. This is approval to perform precisely that owner-run scope, not evidence of execution or automatic activation. Historical consumed two-root intent unchanged. Six exact source files independently re-read from immutable `66abcbc780759839da0d377122b8eeda390aa175` and observed main, size/hash pins 6/6 again; inert default exit 2/zero attempts; synthetic 15-minute record accepted by actual parser in temporary test custody, no dispatch/marker. Reviewed PowerShell block [in runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md) only: fixed registry candidates and direct interpreter pin, fixed-drive/ancestor checks, fresh separate empty custody, exact new staging, six immutable code downloads without redirect, exact byte/hash checks, inert preflight and rechecks, create-only 15-minute approval, one invocation. No actual local owner approval or marker generated by assistant, no API/FTP or source/raster request. Static review on Linux only; PowerShell not installed here, actual private Windows execution unverified, no claim of end-to-end live success. Owner must merge this docs PR, copy only newest block, execute once, return sanitized JSON/exit or STOP stage only; no retry or deletion even if preflight stops. HTTP 200 remains unvalidated; attempt upper bound not measured wire count. All authority flags false. Independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next: review owner-reported output, record evidence, choose subsequent offline investigation or separately approved action, never reset intent.

#### Historisk engångskörning – FÖRBRUKAD, KÖR INTE

**HISTORIK ENDAST. Ägaren har redan rapporterat 401 och approval_consumed=true. Kopiera eller kör inte blocket.** Det sparas oförändrat som historisk körinstruktion; aktuell status och nästa steg finns ovan. Ingen radering, återställning eller upprepning.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        if ((Read-Host 'Privat Windows, ingen arbetsgivar-VPN/proxy, exakt en engangskorning? Skriv JA') -cne 'JA') { throw 'stop' }
        foreach ($Name in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','SSLKEYLOGFILE')) {
            if (-not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) { throw 'stop' }
        }
        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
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
        $Custody = Join-Path $Parent 'LaserMetadataFirstRootStatus'
        if (-not (Test-Path -LiteralPath $Custody)) {
            New-Item -ItemType Directory -Path $Custody | Out-Null
        }
        Safe-Directory $Custody
        function Assert-EmptyCustody {
            Safe-Directory $Custody
            if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 0) { throw 'stop' }
        }
        Assert-EmptyCustody
        $Intent = 'laser-first-root-status-owner-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserFirstRoot-code-' + [guid]::NewGuid().ToString('N'))
        $Launcher = Join-Path $Root 'launcher'
        $Bundle = Join-Path $Root 'bundle'
        $Scripts = Join-Path $Bundle 'scripts'
        foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) {
            New-Item -ItemType Directory -Path $D | Out-Null
            Safe-Directory $D
        }
        $Commit = '66abcbc780759839da0d377122b8eeda390aa175'
        $Entry = 'sentinel_reference_laser_first_root_owner_activation.py'
        $Candidate = 'sentinel_reference_laser_first_root_owner_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_first_root_owner_activation.py' = 'a4704269bebbc6c8228fe72ce1e84871bd41d626c65246ff3a122b975046520e'
            'sentinel_reference_laser_first_root_owner_candidate.py' = 'f42b9493c7b02a471c95cc2bcb8c5a5c9691646829fde8257139f126187f57cf'
            'sentinel_reference_laser_http_status_contract.py' = 'a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b'
            'sentinel_reference_laser_http_status_probe_candidate.py' = 'fa8fcb47106472d655c51f6db44e0c5322e75f4ad8d17e00c63b7a1cd0ca85c8'
            'sentinel_reference_laser_https_transport.py' = 'fe5e7854fc6660cd06dd6948c009187558eec761c99c6770b493f01f0bc054e9'
            'sentinel_reference_laser_service_metadata.py' = 'c40a74e5941b2dc39ff97909e9a9fca56720d6787249c0286355efba640d4080'
        }
        $Sizes = @(14964,10611,2868,4521,7513,6392)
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
                @(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 5) { throw 'stop' }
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
        $Check = $Preflight | ConvertFrom-Json
        $Flags = @('actual_historical_coverage_verified','actual_reference_verified','model_evaluation_authorized','live_execution_authorized','root_schema_observed')
        if ($Exit -ne 2 -or $Check.status -cne 'blocked' -or $Check.reason -cne 'confirmation_required' -or
            $Check.request_attempts_upper_bound -ne 0 -or $Check.approval_consumed -isnot [bool] -or
            $Check.approval_consumed -ne $false -or $null -ne $Check.diagnostic) { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Check.$Flag -isnot [bool] -or $Check.$Flag -ne $false) { throw 'stop' } }

        $Stage = 'approval_create_once'
        Assert-Python
        Assert-Bundle
        Assert-EmptyCustody
        $Deps = [ordered]@{}
        foreach ($Name in $Pins.Keys) {
            if ($Name -cne $Entry -and $Name -cne $Candidate) { $Deps[$Name] = $Pins[$Name] }
        }
        $Now = [DateTime]::UtcNow
        $Format = "yyyy-MM-dd'T'HH:mm:ss'Z'"
        $Culture = [Globalization.CultureInfo]::InvariantCulture
        $Record = [ordered]@{
            intent = $Intent
            owner_confirmed = $true
            private_windows_no_employer_vpn_proxy = $true
            no_retry_no_raster = $true
            launcher_sha256 = $Pins[$Entry]
            candidate_record = [ordered]@{
                intent = $Intent
                owner_confirmed = $true
                scope = [ordered]@{
                    role = 'tree_height'; index = 0; method = 'GET'
                    url = 'https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json'
                    max_attempts = 1; status_only = $true
                }
                candidate_sha256 = $Pins[$Candidate]
                interpreter_sha256 = $PythonPin
                dependency_sha256 = $Deps
                issued_utc = $Now.ToString($Format,$Culture)
                expires_utc = $Now.AddMinutes(15).ToString($Format,$Culture)
            }
        }
        $Bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Record | ConvertTo-Json -Depth 6 -Compress))
        if ($Bytes.Length -lt 1 -or $Bytes.Length -gt 4096) { throw 'stop' }
        $Stream = [IO.File]::Open($Approval,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try { $Stream.Write($Bytes,0,$Bytes.Length); $Stream.Flush($true) } finally { $Stream.Dispose() }
        Safe-File $Approval 4096
        $ApprovalHash = (Get-FileHash -LiteralPath $Approval -Algorithm SHA256).Hash.ToLowerInvariant()

        $Stage = 'one_shot'
        Write-Host 'Code and inert preflight verified. Starting one authorized status-only attempt; no retry.'
        $Result = & $Py -I -S -B $Script '--confirm-owner-one-shot-first-root-status-only' $Pins[$Entry] $ApprovalHash 2>$null
        $Exit = $LASTEXITCODE
        # The pinned launcher returns bounded, sanitized JSON; exit 2 is expected.
        if ($Exit -ne 2) { throw 'stop' }
        $Parsed = $Result | ConvertFrom-Json
        if ($Parsed.status -cne 'blocked' -or $Parsed.request_attempts_upper_bound -notin @(0,1) -or
            $Parsed.approval_consumed -isnot [bool]) { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Parsed.$Flag -isnot [bool] -or $Parsed.$Flag -ne $false) { throw 'stop' } }
        $Result
        Write-Host ('Probe exit code: ' + $Exit)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```


### 2026-12-19 – First-root authentication offline rehearsal

PR [#1847](https://github.com/dahlinrobert-lgtm/Skog/pull/1847) verified merged at `446f04b8a46063ab08c5a2d446a60d4f1099ab2a`; owner wishes to reuse existing supplier account. Existing account correspondence identified in private context; no personal identifiers, credential values, mail contents or validity claim published. No new account or authenticated connection authorized. Both prior intents remain consumed.

Documentary method review: [Skogsstyrelsen WMS/GIS documentation](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) confirms shared account for raster REST/WMS; older [SLU moisture technical description 2020-11-04 p.2](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-markfuktighetskarta-slu---teknisk-beskrivning.pdf#page=2) illustrates user/password for a different WMS service. This supports investigating password authentication, not proof of Basic for current tree-height REST. [RFC 7617](https://www.rfc-editor.org/rfc/rfc7617) Basic must be protected by TLS; no credentials in URL/query. [Python 3.12 getpass documentation](https://docs.python.org/3.12/library/getpass.html) describes warning on echo fallback; fail closed.

New [offline authentication rehearsal](../scripts/sentinel_reference_laser_first_root_auth_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_auth_rehearsal.py): Basic hypothesis only, private masked-input seam requiring interactive stdin/stderr and blocking getpass fallback warning/cancel, conservative printable ASCII credentials with bounded lengths and colon/whitespace username rejection, no normalization or password display; one-use redacted secret, pickle blocked, mutable buffer best-effort overwritten, Python/OS/network-library copies cannot be guaranteed erased. Fixed first-root GET only, exact headers/path, one factory/connection/request/response, TLS certificate/hostname and minimum 1.2 checks, authorization header constructed only at request, no redirect, reconnect, retry, second root, URL credentials, token endpoint or application response body/header read. Existing pinned probe remains unchanged; private factory seam accepts trusted synthetic fakes only, no default real factory, live CLI, approval, real prompt reachable via CLI or custody. Fixed sanitized receipts, HTTP 200 remains blocked/unvalidated and scheme_verified=false. 12/12 local isolated Python 3.12.16 tests, all synthetic (mocked getpass; actual Windows interactive console not tested), CI minimum 467 and targeted Windows 12 staged, hosted pending. No credential message copied to repo, real account input, secret use, live request, supplier contact, download/raster, query/AOI, Azure, installation, evaluation or publication. Actual independent labels 0/0; previous holds unchanged. Next after green CI: determine actual authentication scheme for exact first-root endpoint from authoritative instructions or separately approved bounded unauthenticated challenge observation returning only safe scheme enum (no raw headers/realm/URLs, no credential use; prior 401 did not retain challenge). Only after confirmation design isolated owner credential entry/worker custody and distinct new approval; never replay consumed intent or send credentials on guessed scheme.


### 2026-12-19 – First-root challenge census offline rehearsal

PR [#1850](https://github.com/dahlinrobert-lgtm/Skog/pull/1850) verified merged at `a61c2c5a3da9004beeefd3b3870b4b33663647dd`; [reference PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50511043055) job 155855190066 logs 467/467 OK; Windows job 155855189715 logs 13+13+10+10+12+13+14+12+12+12 = 121/121 OK; UI and snapshot checks success.

New [offline first-root challenge census](../scripts/sentinel_reference_laser_first_root_challenge_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_challenge_rehearsal.py): [RFC 9110 sections 11.3/11.6.1](https://www.rfc-editor.org/rfc/rfc9110.html#section-11.6.1) challenge format; conservative single-challenge subset only, bounded 4 header fields/4096 ASCII characters/16 parameters, quote-aware parameter validation, duplicate/combined/unsupported/oversize/malformed values fail closed to fixed enums. Basic requires realm parameter and optional known UTF-8 charset; no parameter value, realm, token, URL, raw header, body, exception or credential emitted. Digest/Bearer/Negotiate/NTLM diagnostic labels only, not implementation or support claim. On numeric HTTP 401 only, accesses allowlisted WWW-Authenticate header; non-401 including 407 does not access headers; no credential, Authorization/Proxy-Authorization, body read, redirect, retry, second root, token endpoint or live factory. Fixed TLS 1.2+/hostname/cert checks, single GET with fake-only injected factory, deadline and close checks, canonical numeric and scheme receipt validation; 200 still blocked; malformed/no response/late/cleanup do not fabricate scheme. http.client may parse/read ahead protocol bytes internally; application cap not total wire cap. CLI always inert, no real prompt/approval/custody path. 12/12 local isolated Python 3.12.16 tests, including malformed/multiple/challenge budget, 401-only header, no secret export, forged receipt, timeout/cleanup, hosted CI minimum 479 and Windows targeted 12 staged, pending. Receipt consistency not proof of actual server scheme or attestation, private fake seam not OS sandbox. Actual scheme unverified, both old intents consumed. No real credentials, API/FTP call, supplier contact, download/raster, query/AOI, Azure, installation, evaluation or publication. Actual independent labels 0/0 and all existing scope, source-rights, F03/F04/Norrbotten/Satmosaik holds unchanged. Next after green CI: stage distinct credential-free scheme-only owner gate with fixed endpoint, new approval/marker and actual clean spawned worker rechecks/strict receipt; no activation without separately reviewed new explicit consent. If Basic is actually observed, review exact account and secure credential handoff before any independently approved authenticated run; if ambiguous/unknown, stop and clarify authoritative instructions.

## 2026-12-19 – First-root challenge owner gate staged; approval held

[#1852](https://github.com/dahlinrobert-lgtm/Skog/pull/1852) merged at `9a9798ca0cfb0208b3b3d9bb9dfdb25248c7eba3`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50511738040): Linux 479/479 (job 155857330055), Windows targeted 133/133 (job 155857329816); snapshot and UI successful. New candidate `scripts/sentinel_reference_laser_first_root_challenge_activation.py` adds a distinct intent `laser-first-root-auth-challenge-owner-20261219-v1` with separate custody and staging. No old approval or marker reset. Exact dependency bytes, direct Python 3.12 digest and isolated flags, Windows fixed local hierarchy, strict fresh approval including exact scope and credentials=false, exclusive durable consumed marker before at most one spawned worker, worker rechecks pinned bundle, approval and marker, 15-second supervisor and bound receipt. Shared challenge observer has no default factory; old rehearsal CLI remains inert and synthetic wrapper unchanged in purpose. The gated worker selects stdlib HTTPS only, fixed first-root GET, no credentials, authorization headers, redirect, retry, second root, body read, raster or token service. Application accesses only WWW-Authenticate on 401; only finite scheme label and canonical numeric status escape, no raw header or secret. http.client internal protocol parsing/read-ahead is not a wire-byte cap. Receipt validation is structural, not proof of actual server identity/scheme; reports blocked even for 200, all verification/authorization flags false. Parent upper bound conservative after worker start, not a measured network count. Gate default inert; no approval generated or execution command furnished. Local Linux isolated Python 3.12.16: 24/24 combined (12 existing + 12 new), including synthetic spawned worker, inert CLI, exact pins, expiry, old intent/scope/credential tampering, marker replay/write failure, child marker/role, forged scheme/receipt and no retry; no actual HTTPS factory invoked. CI minimum 491 and Windows targeted additional 12 staged, pending. Windows live custody/transport unverified. Next: verify hosted CI and exact final merged bytes; review runbook and request separate explicit owner consent for one credential-free scheme-only GET, as previous status-only consent does not allow header access. If Basic is observed, separately validate account and secure credential handoff before any authenticated request; ambiguous/unknown stop. Prior intents remain consumed. No live request, credential use, provider contact, Azure, original data access, model evaluation, publication or change to independent labels 0/0 and all other holds.

## 2026-12-19 – First-root challenge CI/pins verified; bulk archive option and consent held

[#1854](https://github.com/dahlinrobert-lgtm/Skog/pull/1854) merged at `d30f2091ded00096abe441dfff8ab278fabb2042` (PR head `3be311e3ae3a3e11c78af682687bf80e45648060`). [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50513025191) job logs verified: Linux 491/491 (155861310025), Windows 145/145 across 12 targeted suites (155861309810, 12 new tests); UI 50513025133 and snapshot 50513025146 successful. Exact main bytes independently fetched and hashed: launcher 16495 bytes SHA-256 `c242ef004acb4962a5ae5b7834c02bcc21e8a17d997514fd4fb07a33c92e02f0`; challenge observer 9254 bytes `e315121cf04f41f6f7162f715094ea5c2b99cad7fd347d8ff4b2d44e7a098f88`; numeric status contract 2868 bytes `a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b`. Both dependency pins match merged launcher. Inert local isolated Python -I -S -B exit 2, confirmation_required, attempts upper bound 0, approval_consumed=false, diagnostic null, scheme not_applicable. No live factory invoked; no owner custody inspected, approval created or run command furnished.

**Owner proposal / recommended candidate architecture:** If repeated height raster access is needed, prefer a bounded official bulk acquisition followed by a private, version-preserving OneDrive original archive and verified fixed-local working copy; subsequent analysis reads our copy instead of supplier per-AOI requests. [Skogsstyrelsen FTP/FTPS information, updated 2026-11-10](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) rechecked via public documentation search: tree-height raster from laserdata skog (2018 onward) listed for download; earlier NH 2009–2016 subject to geodatasamverkan participation. Public FTPS instructions exist separately from REST account instructions; do not copy credentials into source, logs or manifest, assume they apply across services or use restricted NH access. No FTP connection/login/listing or download performed. Product listed is not evidence that historic raster versions are downloadable, nor that point-in-time reference labels exist. Before separately authorized FTPS listing/acquisition: confirm rights for intended storage, processing and commercial use; confirm product, geographic/time scope, archive/file layout, version availability and scan-date provenance, size, transfer/request limits, available private OneDrive and local disk capacity; no full-country pull by default and no blind recursive downloads. Prefer small approved geographic sample if supported; inventory first. Stage downloads outside sync folder, verify size and transfer integrity, SHA-256 and provider checksum where available, bounded format/schema and CRS QA; preserve originals and distinct versions, then separately authorize private OneDrive copy; verify copied bytes, sync completion and access scope; refuse online-only/recall-required files for local analysis and do not auto-hydrate or overwrite older baselines. Manifest proposed: source/product/generation, artifact identifier and SHA-256, retrieval UTC, separately recorded acquisition date provenance, coverage/CRS/resolution, bytes, rights evidence, validation state; no private paths, credentials or sensitive file inventory in public GitHub. Missing/partial delivery never replaces baseline. No actual storage, sync, data, model, customer or publication changes; OneDrive capacity and delivery packaging unverified, no claimed entitlement. Azure serving not authorized by this proposal.

**Next authorization held:** one credential-free scheme-only GET to the established exact first-root endpoint from private Windows without employer VPN/proxy, verified direct pinned Python 3.12 with isolated flags; three immutable GitHub source fetches bound to above merged bytes; on HTTP 401 only allow finite WWW-Authenticate scheme classification, no raw header/realm, body, credentials, retry, redirect, second root, raster or token service. Separate new consent required; earlier two intents remain consumed. After recording fresh approval and scope, prepare owner runbook command with distinct custody and create-only approval, then review sanitized receipt. If Basic observed, separately consider authenticated metadata gate; if ambiguous/unknown stop. Bulk route may reduce or remove need for repeated REST raster requests; separately plan offline bounded FTPS inventory contract without actual access and review permissions/capacity before requesting listing authorization. Actual independent labels 0/0, fixed 5+5, 2022–2025, 60/360 and all rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged. No model evaluation authorized.

## 2026-12-19 – Authorized credential-free challenge owner runbook

[#1856](https://github.com/dahlinrobert-lgtm/Skog/pull/1856) verified merged at `3d78b22a6aff8ba82ca4261b547cb16205b4e6ee`. Owner explicitly approved in conversation 2026-12-19 one private Windows run without employer VPN/proxy, verified direct Python 3.12, three pinned GitHub code fetches and at most one GET to identify the tree-height service authentication scheme, no credentials, raster, redirect or repeat. Consent covers only the distinct scheme-only intent `laser-first-root-auth-challenge-owner-20261219-v1`; previous intents remain consumed. No authenticated request, second root, body read, raw challenge export, FTP listing/download, OneDrive or Azure change authorized. Actual scheme unverified; independent labels 0/0 and all previous holds unchanged. Three source files re-read from immutable `d30f2091ded00096abe441dfff8ab278fabb2042` and current main, exact bytes and SHA-256 3/3 again; isolated inert CLI exit 2, no attempts, approval_consumed=false, challenge not_applicable. Actual parser accepted equivalent fresh 15-minute synthetic approval record (893 bytes) in temporary custody without marker or dispatch. Reviewed [new PowerShell block](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-scheme-only-owner-command) only: fixed registry candidates, interpreter pin, safe fixed drive/ancestor checks, fresh separate empty custody, three immutable GitHub source fetches without redirect, exact byte/hash rechecks, inert preflight, create-only 15-minute approval and one bounded invocation, fixed safe output. Static PowerShell review only on Linux, PowerShell unavailable here; this is not Windows end-to-end execution evidence. No live service or credential used. Owner merges this docs PR, copies only the new scheme-only block and runs it once from private Windows; returns only sanitized JSON/exit code or STOP stage, no retry or deletion even if preflight stops. HTTP 200 remains blocked and unvalidated; attempt upper bound not measured wire count. Next: review owner-reported receipt and record actual scheme observation if any. If Basic observed, separately review authenticated metadata gate; if ambiguous/unknown, stop. Separately prepare offline bounded FTPS inventory contract for potential OneDrive archive without live connection, listing/download or storage changes.

### Authorized scheme-only owner command

**Only after merging this documentation PR:** copy the complete single block below into your private Windows PowerShell, not a workplace computer, without employer VPN/proxy. Confirm JA only once. The result is a fixed sanitized JSON and exit 2 (expected even if the diagnostic returns 401). If a STOP occurs, do not repeat, remove files or use previous commands. Return only output JSON/exit code or STOP stage, never approval contents, private paths, headers or credentials. The command creates local staging and approval/consumed custody; it does not fetch raster, credentials, FTP, or OneDrive data. Three GitHub fetches are separate from the at-most-one supplier GET. Only the finite WWW-Authenticate scheme classification on HTTP 401 may be returned; no response body or raw header printed. The HTTP library may parse/read ahead protocol bytes. A 15-second supervisor bounds the worker; DNS/TLS operations are not measured HTTP requests. All authority flags false. This is a static PowerShell review, not a real Windows execution test.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        if ((Read-Host 'Privat Windows, ingen arbetsgivar-VPN/proxy, exakt en engangskorning for autentiseringsmetod, utan inloggningsuppgifter? Skriv JA') -cne 'JA') { throw 'stop' }
        foreach ($Name in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','SSLKEYLOGFILE')) {
            if (-not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($Name))) { throw 'stop' }
        }
        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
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
        $Custody = Join-Path $Parent 'LaserMetadataFirstRootChallenge'
        if (-not (Test-Path -LiteralPath $Custody)) {
            New-Item -ItemType Directory -Path $Custody | Out-Null
        }
        Safe-Directory $Custody
        function Assert-EmptyCustody {
            Safe-Directory $Custody
            if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 0) { throw 'stop' }
        }
        Assert-EmptyCustody
        $Intent = 'laser-first-root-auth-challenge-owner-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserChallenge-code-' + [guid]::NewGuid().ToString('N'))
        $Launcher = Join-Path $Root 'launcher'
        $Bundle = Join-Path $Root 'bundle'
        $Scripts = Join-Path $Bundle 'scripts'
        foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) {
            New-Item -ItemType Directory -Path $D | Out-Null
            Safe-Directory $D
        }
        $Commit = 'd30f2091ded00096abe441dfff8ab278fabb2042'
        $Entry = 'sentinel_reference_laser_first_root_challenge_activation.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_first_root_challenge_activation.py' = 'c242ef004acb4962a5ae5b7834c02bcc21e8a17d997514fd4fb07a33c92e02f0'
            'sentinel_reference_laser_first_root_challenge_rehearsal.py' = 'e315121cf04f41f6f7162f715094ea5c2b99cad7fd347d8ff4b2d44e7a098f88'
            'sentinel_reference_laser_http_status_contract.py' = 'a69a478871499dca3dfae343887b765b9df0ec578bd15779cdf7ce32cc251d4b'
        }
        $Sizes = @(16495,9254,2868)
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
                @(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 2) { throw 'stop' }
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
        $Check = $Preflight | ConvertFrom-Json
        $Flags = @('actual_historical_coverage_verified','actual_reference_verified','model_evaluation_authorized','live_execution_authorized','root_schema_observed','authentication_scheme_verified')
        if ($Exit -ne 2 -or $Check.status -cne 'blocked' -or $Check.reason -cne 'confirmation_required' -or
            $Check.request_attempts_upper_bound -ne 0 -or $Check.approval_consumed -isnot [bool] -or
            $Check.approval_consumed -ne $false -or $null -ne $Check.diagnostic -or $Check.challenge_scheme_observed -cne 'not_applicable') { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Check.$Flag -isnot [bool] -or $Check.$Flag -ne $false) { throw 'stop' } }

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
            private_windows_no_employer_vpn_proxy = $true
            no_retry_no_raster = $true
            launcher_sha256 = $Pins[$Entry]
            scope = [ordered]@{
                role = 'tree_height'; index = 0; method = 'GET'
                url = 'https://geodata.skogsstyrelsen.se/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json'
                max_attempts = 1; challenge_only = $true; credentials = $false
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
        Write-Host 'Code and inert preflight verified. Starting one authorized scheme-only attempt; no retry.'
        $Result = & $Py -I -S -B $Script '--confirm-owner-one-shot-first-root-challenge-only' $Pins[$Entry] $ApprovalHash 2>$null
        $Exit = $LASTEXITCODE
        # The pinned launcher returns bounded, sanitized JSON; exit 2 is expected.
        if ($Exit -ne 2) { throw 'stop' }
        $Parsed = $Result | ConvertFrom-Json
        if ($Parsed.status -cne 'blocked' -or $Parsed.request_attempts_upper_bound -notin @(0,1) -or
            $Parsed.approval_consumed -isnot [bool]) { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Parsed.$Flag -isnot [bool] -or $Parsed.$Flag -ne $false) { throw 'stop' } }
        if ($Parsed.challenge_scheme_observed -cnotin @('not_applicable','basic','digest','bearer','negotiate','ntlm','missing','malformed','ambiguous','unsupported','budget_exceeded','unavailable')) { throw 'stop' }
        $Result
        Write-Host ('Probe exit code: ' + $Exit)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```

## 2026-12-19 – Owner observed Basic; offline FTPS inventory contract staged

[#1857](https://github.com/dahlinrobert-lgtm/Skog/pull/1857) verified merged at `24d9572c08f138a0c1fff7d6e7ff8f576d8768ee`; #1856 merged as previously recorded. Owner supplied local transcript of authorized challenge-only run: code and inert preflight verified per transcript, HTTP 401/client_error and `challenge_scheme_observed=basic`, approval_consumed=true, request_attempts_upper_bound=1, exit 2, all authority/reference/schema/authentication_verified flags false. Canonical numeric diagnostic revalidated with pinned status contract locally; no independent packet capture, server attestation, actual credential validity or root schema evidence. Intent `laser-first-root-auth-challenge-owner-20261219-v1` is reported consumed; both previous intents remain consumed. Do not retry/reset. No raw challenge header, account identifiers, private paths or transcript published. Basic observation supports pursuing Basic specifically at fixed first root, not an authenticated connection or FTP credential equivalence. Prior owner consent was credential-free only.

New [offline FTPS inventory contract](../scripts/sentinel_reference_laser_ftps_inventory_contract.py) and [tests](../tests/test_sentinel_reference_laser_ftps_inventory_contract.py): pure artificial JSON MLSD-like fixture only; no FTP client, real transport, actual directory, credential prompt, live listing or file operations. Strict complete fixture, unique JSON keys, exact row shape, cap 64 KiB/256 entries, conservative ASCII single names with no traversal/Windows reserved names or casefold collisions, explicit file/dir only, bounded decimal sizes (1 TiB/file and 16 TiB total synthetic arithmetic ceilings, not approved transfer budgets), validated optional whole-second modify timestamp (not scan/acquisition date), unknown facts/type/noncanonical names fail closed. No directory recursion. Aggregate-only synthetic count, declared byte sum/largest, suffix categories (not content evidence), modify presence; any invalid/truncated fixture suppresses all partial aggregates. Empty fixture is not actual absence. Inert CLI exit 2, flags false and zero source requests/downloads/storage writes. Real server MLSD support/format, fractional timestamps, non-ASCII names, extra facts, product path, listing completeness, geographic/time scope, historical coverage and total data volume all unverified; contract deliberately fails closed on unsupported input. Local isolated Python 3.12.16 tests 12/12 OK; CI floor 503 and Windows targeted additional 12 staged, pending. No code change to previously pinned authentication/activation modules. No actual provider API/FTPS requests, credentials, raster, OneDrive, Azure, original data or model evaluation.

Next: (1) after CI, offline rehearse separately scoped authenticated first-root status-only gate using existing Basic seam, new intent/approval separate from all consumed intents, no raw real credentials in chat/args/env/files/parent pipe or serialization; design worker-local masked interactive prompt (Windows console/fallback behavior still unverified), bounded human input phase separate from network deadline, consume once before potential request, exact pins/TLS/host/path, bounded sanitized numeric response only, no body/redirect/retry/second root. Explicit new consent and account/rights review before any real run; a 200 status alone remains unvalidated. (2) Separately plan minimal fixed FTPS directory inventory with explicit TLS verification and protected data channel, no downgrade, bounded directory/row/byte/time/control-operation budgets, no RETR, no crawl, no case/path guessing, no credentials persisted; confirm official root/packaging guidance and test only fake transport until specific listing authorization. If no authoritative root available, stop rather than guess. Select only later separately authorized geographic/date/size download, capacity and rights before potential original archive to private OneDrive and verified local copy. No full-country pull by default and no assumption current raster is historical. All existing scope, source rights, custody, F03/F04/Norrbotten/Satmosaik holds and actual independent labels 0/0 unchanged.

## 2026-12-19 – Authenticated two-phase gate synthetic rehearsal staged

[#1860](https://github.com/dahlinrobert-lgtm/Skog/pull/1860) verified merged at `43fb46e77de9d592766c612f92b14a3efa07b830`; [hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50514764369) job logs: Linux 503/503 (155866675045), Windows 157/157 over 13 suites (155866675304), UI 50514764374 and snapshot 50514764366 success. Owner-reported 401/Basic scheme observation remains the evidence; actual credentials, account access, root schema/history not verified; three previous intents consumed per recorded owner receipts, no retry/reset.

New [synthetic authenticated two-phase gate](../scripts/sentinel_reference_laser_first_root_authenticated_gate_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_first_root_authenticated_gate_rehearsal.py): unique synthetic intent and fixed exact status-only Basic scope, four existing SHA-256 dependency pins checked before dispatch and in child, temporary synthetic approval with exact scope/nonce/digest and create-only fsynced consumed marker, worker rechecks approval/marker before and after phase permission. Spawned worker generates random artificial secret locally, no real prompt, no caller-supplied credentials/path/factory, no secret passed through IPC, environment, arguments, or custody. Private artificial credential and encoded copy can exist in child memory until exit; no guaranteed secure zeroization. Parent/child exchange bounded strict JSON with nonce/approval digest/intent and exact ready/permit/result phases; independent bounded simulated input and request phases, conservative attempt upper bound 0 before permit and 1 afterward, timeout kill/join and no second worker. Child only fixed fake connection using existing Basic seam, fixed host/path/TLS checks and canonical numeric status; 200 still blocked/unvalidated, 302 not followed. No output of raw headers or secret; strict canonical receipt with all authorization/reference flags false. This is trusted synthetic temporary custody, not OS sandbox, cryptographic attestation, live owner approval, expiry, hostile filesystem protection or actual Windows console test. Default CLI inert including arbitrary args. Local isolated Python 3.12.16 tests 12/12 OK including actual spawn, fake 401/200/302, cancel, replay, pin/scope/receipt mutation, separate stalled input/network phases and bounded cleanup. CI floor 515 and Windows additional 12 staged, pending. No changes to prior pinned modules. No access to real supplier, credentials, actual owner custody, FTP, original raster, OneDrive, Azure, model evaluation or publication.

Next after hosted CI: implement/rehearse Windows interactive input feasibility in separate inert owner candidate, with local-only masked console source and no echo fallback, prompt cancellation and timed parent supervision; specifically verify child console access instead of assuming spawn inherits viable getpass streams. Bind actual runtime, exact source pins, fresh expiring distinct owner approval and exclusive marker in fixed private custody, preserve separate input/network deadlines and numeric-only receipt. Real credential input/HTTPS activation remains held for explicit new approval after review; no username/password requested in chat. Independently prepare bounded fake FTPS transport/listing adapter on top of merged fixture contract; confirm actual directory and rights via documented source before real listing, no guessed paths, no RETR or storage writes. OneDrive archive remains a proposed design only. Actual independent labels 0/0 and all existing scope, source rights, custody, F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Windows masked console feasibility candidate staged

[#1862](https://github.com/dahlinrobert-lgtm/Skog/pull/1862) verified merged at `4118d9100a0f3c976e14d9fa2a3e80d4b081feb9`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50515464838) job logs verified Linux 515/515 (155868831739), Windows 169/169 across 14 targeted suites (155868831509), UI 50515464847 and snapshot 50515464831 successful. All prior intents still consumed. Owner-reported Basic/401 observation only; real account access not verified.

New [Windows masked console feasibility candidate](../scripts/sentinel_reference_laser_windows_console_rehearsal.py) and [tests](../tests/test_sentinel_reference_laser_windows_console_rehearsal.py): staged private explicit CONIN$/CONOUT$ Win32 adapter using CreateFileW, GetConsoleMode, GetNumberOfConsoleInputEvents, WaitForSingleObject, ReadConsoleInputW and fixed WriteConsoleW prompts. Microsoft [GetConsoleMode](https://learn.microsoft.com/en-us/windows/console/getconsolemode) documents echo/line modes affect ReadFile/ReadConsole, not low-level input events; [ReadConsoleInput](https://learn.microsoft.com/en-us/windows/console/readconsoleinput) reads/removes input records. No console mode edits or echo fallback, no redirected stdin/getpass reliance, no queue flush; refuses missing handles, pending input and VT input mode. Native adapter unreachable from CLI or synthetic supervisor. Fixed public dummy phrase SKOG-TEST-42 only, not a credential; bounded input/event count, ASCII keydown, reject repeated/unsupported input, fixed prompt/newline only, cancel/backspace, no typed characters or length returned, mutable buffer best-effort wiped (Python/OS copies not guaranteed erased). Spawned synthetic worker uses fixed fake console only, bounded nonce-bound strict JSON, timeout kill/join; all authority and actual-console flags false, zero network/source access. No real console API was invoked in local tests; same-console access, competing-reader behavior, actual mask/no echo and Ctrl-C/Windows terminal cancellation still unverified; adapter not a sandbox or attestation. 12/12 local isolated Python 3.12.16 tests including ABI size/offset, normalized key events, fixed writes, cancellation, budgets, actual spawn, forged receipt, timeout/cleanup. CI floor 527 and Windows additional 12 staged, pending. No changes to prior pinned code, no real prompt, approval, provider/FTP request, account credentials, source data, storage, model or publication.

Next after hosted CI: prepare distinct inert private Windows console-only feasibility launcher with exact runtime/source pins, separate expiring approval/create-only marker, explicitly bounded child console test using known public dummy phrase only, no network/credential code/real credentials. Require separate explicit owner authorization before real local test. Verify visible output/no echo, console availability, cancellation and parent cleanup with no mode changes; if unavailable, stop and reassess design, no fallback to echoed input or real secrets. Only after acceptable evidence design actual authenticated gate, with account/rights review and separate consent; do not infer credential validity from dummy test. Independently rehearse bounded fake FTPS transport/listing adapter on merged fixture contract, no real listing until fixed authorized directory and rights confirmed; OneDrive private archive remains proposed. Actual independent labels 0/0 and all previous source rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Console-only dummy owner candidate staged; approval held

[#1865](https://github.com/dahlinrobert-lgtm/Skog/pull/1865) verified merged at `e1f032716d003a1ff385cffa839f91e62017367a`. [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50529197567) job logs: Linux 527/527 (155911604166), Windows 181/181 across 15 targeted suites (155911604428), UI 50529197593 and snapshot 50529197651 success. All three prior provider intents remain consumed; Basic/401 owner observation only, no account validity or actual source/history evidence.

New [console-only owner candidate](../scripts/sentinel_reference_laser_windows_console_owner_candidate.py) and [tests](../tests/test_sentinel_reference_laser_windows_console_owner_candidate.py): distinct local intent `laser-local-console-dummy-owner-20261219-v1`, fixed private Windows staging/custody separate from provider gates, verified direct Python 3.12 digest and isolated flags, exact self/dependency bytes and source-origin checks before import, LF checkout attributes for two files. Launcher 17572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`; unchanged console adapter 12830 bytes `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Strict fresh expiring approval binds public phrase, zero network/credentials, max one worker and 60 s, exact pins; exclusive durable consumed marker before potential worker. Child rechecks approval/marker and pinned layout, checks bounded GetConsoleProcessList includes parent and itself (Microsoft [API documentation](https://learn.microsoft.com/en-us/windows/console/getconsoleprocesslist)); no PID output, no exclusive-access claim. Only then private low-level console adapter may read public dummy phrase SKOG-TEST-42. No console mode edits or echo fallback, no credential/transport module, no supplier/network requests. Parent bounds child lifetime and validates nonce/digest/finite reason/boolean receipt; same_console_observed and dummy_phrase_matched indicate bounded worker observation, visual_no_echo_verified and actual-console/credential/reference/authority flags stay false; user must separately report visual behavior, not typed input. Default CLI inert, fresh consent not yet recorded, no real approval or owner-run command issued. Local isolated Python 3.12.16: 12/12 synthetic tests (inert CLI, pins, scope/expiry, old intent/marker replay, fsync failure, shared-console requirement, fake phrase/cancel/mismatch, forged receipt, bounded spawned fake worker); no actual native console call or private host test. Hosted CI floor 539 and extra 12 Windows tests staged, pending. Process/console failure remains possible; local trusted custody not OS sandbox, exclusive keyboard access or attestation. No changes to prior activation files, data, FTP, OneDrive, Azure, model or publication.

Next: validate hosted CI and immutable final code pins; request fresh explicit owner consent for only one console-only test from private Windows with verified Python 3.12, two pin-bound GitHub code fetches, no provider calls, known public dummy phrase only, no credentials or retry. Then publish reviewed runbook; owner reports sanitized result and whether typed phrase was visible (do not enter real credentials). If console not shared, pending input, cancellation or timeout, stop without retry; assess actual terminal behavior before any separate credential-input/HTTPS gate. Independently plan fake FTPS transport/listing adapter on merged synthetic census, and verify authoritative product directory rights before any separately approved live listing; OneDrive private archive remains proposed. Actual independent labels 0/0 and all previous source rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.

## 2026-12-19 – Console-only owner pins and CI verified; consent held

[#1869](https://github.com/dahlinrobert-lgtm/Skog/pull/1869) verified merged at `c199584b60e38a6dc4d450fb74a141449598fe1f` (PR head `a289b4bcc7e843887bd5917230ba67f7238dc51a`). [Hosted CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50530203237) logs: Linux 539/539 (155914763517), Windows 193/193 across 16 targeted suites (155914764031), UI 50530203254 and snapshot 50530203204 success. Exact two files re-read from immutable merge commit: `sentinel_reference_laser_windows_console_owner_candidate.py` 17572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`; `sentinel_reference_laser_windows_console_rehearsal.py` 12830 bytes SHA-256 `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Both match previous evidence, dependency pin exact; isolated Python -I -S -B inert CLI returns exit 2, confirmation_required, approval_consumed=false, console_worker_attempts_upper_bound=0, network_requests=0, all observation/authority flags false. No actual Windows console operation executed here; no approval created or run command issued.

**Consent held:** proposed single local console-only attempt on owner's private Windows computer with verified direct Python 3.12, two immutable GitHub code fetches (separate from zero provider/network requests during diagnostic), known public phrase SKOG-TEST-42 only, no account/password/token, no Skogsstyrelsen REST/FTP or other source connection, no raster, no mode changes, no retry. Distinct intent `laser-local-console-dummy-owner-20261219-v1`, fixed local staging and new separate custody, strict fresh expiring owner approval bound to exact pins, create-only durable marker, one supervised child max 60 seconds. Pending exact owner consent; previous provider approvals remain consumed and unchanged. After consent is recorded, publish reviewed owner PowerShell command, separately validate synthetic record and static review, run once, return fixed JSON/exit or STOP (no private paths, typed input, real credential or screenshot necessary), and owner reports whether characters visibly echoed; no retry on mismatch/cancel/timeout/preflight stop. Actual console/no-echo behavior and account validity remain unverified; dummy match cannot imply secure real credential handling or source access. No real request, original file, storage/OneDrive/Azure/model/publication action. All existing scope/rights/F03/F04/Norrbotten/Satmosaik holds and independent labels 0/0 unchanged. FTPS bounded offline transport adapter remains parallel work, no actual listing/download.


## 2026-12-19 – Local console dummy-only owner consent recorded

Owner explicitly approved exactly one local attempt on the private Windows PC, verified Python 3.12, two pin-bound GitHub code fetches, public fixture SKOG-TEST-42 only, no real credentials, Skogsstyrelsen calls, raster, or repeat. Supersedes only the consent hold in #1872 for intent `laser-local-console-dummy-owner-20261219-v1`; prior provider gates remain consumed/unchanged. Candidate from #1869 immutable commit `c199584b60e38a6dc4d450fb74a141449598fe1f`, exact same bytes read from main; entry 17,572 bytes SHA-256 `23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1`, dependency 12,830 bytes SHA-256 `9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b`. Prior CI #1869/#1872 evidence: 539 Linux and 193 Windows synthetic cases, green; no actual owner console observation. Fresh inert execution locally returned exit 2, confirmation_required, zero workers, zero network, approval unconsumed, verification flags false. Synthetic equivalent approval record accepted by exact pinned Python parser; four altered scope fields individually rejected, no consumption marker created. PowerShell reviewed statically against exact launcher contract, not executed or parsed by PowerShell in this environment.

Next: merge this documentation PR, owner runs [the new local dummy command](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-local-console-only-dummy-command) exactly once in ordinary interactive PowerShell on private Windows (no IDE/CI or redirected input). Owner waits for the synthetic prompt, types only public fixture once and presses Enter; report bounded JSON/exit or STOP and separately visible echo yes/no/unclear (distinguish the printed prompt from typed characters). Never retry, remove custody or enter real credentials. Exit 2 and status blocked deliberately remain even for matched dummy; actual no-echo and console feasibility pending owner evidence. No source calls, provider auth, FTPS operation, raster, OneDrive/Azure changes or model evaluation authorized; independent labels remain 0/0. Next engineering after returned observation: classify result and reconcile console constraints; separate synthetic FTPS transport work can continue without live calls.


### Authorized local console-only dummy command

After this documentation PR is merged, copy the entire single block below into ordinary interactive PowerShell on the private Windows computer. Do not copy previous commands. Confirm JA only if the stated scope still holds. Wait for the Python synthetic console prompt before typing the public phrase SKOG-TEST-42 once, followed by Enter. No account or password. If no prompt appears, do not type the phrase; wait for the bounded result. Esc cancels; no retry in any outcome. Do not remove staging or custody files. Return only the sanitized JSON and probe exit code, or STOP stage, plus whether typed characters (not the prompt text) were visible: yes/no/unclear. No screenshots or local paths needed. The expected safe exit is 2 even on a dummy match. Two GitHub code downloads only, no provider calls; the actual local run is not yet verified.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        if ((Read-Host 'Privat Windows, en engangskorning med testfras SKOG-TEST-42, ingen riktig inloggning? Skriv JA') -cne 'JA') { throw 'stop' }
        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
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
        $Custody = Join-Path $Parent 'LaserConsoleDummyOwner'
        if (-not (Test-Path -LiteralPath $Custody)) {
            New-Item -ItemType Directory -Path $Custody | Out-Null
        }
        Safe-Directory $Custody
        function Assert-EmptyCustody {
            Safe-Directory $Custody
            if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 0) { throw 'stop' }
        }
        Assert-EmptyCustody
        $Intent = 'laser-local-console-dummy-owner-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserConsole-code-' + [guid]::NewGuid().ToString('N'))
        $Launcher = Join-Path $Root 'launcher'
        $Bundle = Join-Path $Root 'bundle'
        $Scripts = Join-Path $Bundle 'scripts'
        foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) {
            New-Item -ItemType Directory -Path $D | Out-Null
            Safe-Directory $D
        }
        $Commit = 'c199584b60e38a6dc4d450fb74a141449598fe1f'
        $Entry = 'sentinel_reference_laser_windows_console_owner_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_windows_console_owner_candidate.py' = '23007b1b34f82784c030dd6398c78432cef42b0e45094ee4ca6b7b24c68936d1'
            'sentinel_reference_laser_windows_console_rehearsal.py' = '9a9301ddf7221c5b9c9c6c1e233280285b883281f31120f6dad97b0c32c6a26b'
        }
        $Sizes = @(17572,12830)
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
                @(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 1) { throw 'stop' }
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
        $Check = $Preflight | ConvertFrom-Json
        $Flags = @('actual_console_verified','actual_credential_input_verified','actual_reference_verified','actual_historical_coverage_verified','model_evaluation_authorized','live_execution_authorized','visual_no_echo_verified')
        if ($Exit -ne 2 -or $Check.status -cne 'blocked' -or $Check.reason -cne 'confirmation_required' -or
            $Check.console_worker_attempts_upper_bound -ne 0 -or $Check.approval_consumed -isnot [bool] -or
            $Check.approval_consumed -ne $false -or $Check.network_requests -ne 0 -or $Check.same_console_observed -isnot [bool] -or $Check.same_console_observed -ne $false -or $Check.dummy_phrase_matched -isnot [bool] -or $Check.dummy_phrase_matched -ne $false) { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Check.$Flag -isnot [bool] -or $Check.$Flag -ne $false) { throw 'stop' } }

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
                purpose = 'console_feasibility'; phrase = 'SKOG-TEST-42'
                max_workers = 1; deadline_seconds = 60; network = $false; credentials = $false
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
        Write-Host 'Code and inert preflight verified. Starting one local dummy console attempt; no retry. Wait for the synthetic console prompt. Type only SKOG-TEST-42, then Enter.'
        $Result = & $Py -I -S -B $Script '--confirm-owner-one-shot-console-dummy-only' $Pins[$Entry] $ApprovalHash 2>$null
        $Exit = $LASTEXITCODE
        # The pinned launcher returns bounded, sanitized JSON; exit 2 is expected.
        if ($Exit -ne 2) { throw 'stop' }
        $Parsed = $Result | ConvertFrom-Json
        if ($Parsed.status -cne 'blocked' -or $Parsed.console_worker_attempts_upper_bound -notin @(0,1) -or
            $Parsed.approval_consumed -isnot [bool] -or $Parsed.network_requests -ne 0 -or
            $Parsed.same_console_observed -isnot [bool] -or $Parsed.dummy_phrase_matched -isnot [bool]) { throw 'stop' }
        foreach ($Flag in $Flags) { if ($Parsed.$Flag -isnot [bool] -or $Parsed.$Flag -ne $false) { throw 'stop' } }
        if ($Parsed.reason -cnotin @('dummy_phrase_matched','dummy_phrase_mismatch','console_unavailable','console_input_not_clean','console_output_blocked','console_read_blocked','console_cleanup_unverified','input_timeout','input_cancelled','input_event_blocked','input_budget','console_not_shared','console_failure','deadline','deadline_or_receipt','worker_failure','request_outside_plan','worker_cleanup_unverified','untrusted_receipt','unsafe_path','owner_windows_required','owner_runtime_required','interpreter_digest','owner_staging_required','bundle_shape','bundle_digest','byte_budget','file_changed','import_already_loaded','import_origin','approval_digest','approval_record','approval_expiry','custody_shape','already_consumed','marker_write_failed','outside_scope','local_failure')) { throw 'stop' }
        if ($Parsed.dummy_phrase_matched -and (-not $Parsed.same_console_observed -or -not $Parsed.approval_consumed -or $Parsed.console_worker_attempts_upper_bound -ne 1 -or $Parsed.reason -cne 'dummy_phrase_matched')) { throw 'stop' }
        $Result
        Write-Host ('Probe exit code: ' + $Exit)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```


## 2026-12-19 – Consumed dummy-console owner stop; offline preflight reason contract

[#1872](https://github.com/dahlinrobert-lgtm/Skog/pull/1872) and [#1874](https://github.com/dahlinrobert-lgtm/Skog/pull/1874) merged; #1874 merge `13b544b9d1a3d4b7c1b757056c229031cc1528e9` verified. Owner supplied bounded Windows result after code/inert preflight: exit 2, blocked, console_input_not_clean, approval_consumed=true, console_worker_attempts_upper_bound=1, same_console_observed=true, dummy_phrase_matched=false, network_requests=0; all actual/authority/visual verification flags false. This is owner-reported observation, not independent host execution. No synthetic prompt visible in supplied transcript and no separate typed-echo observation; no successful phrase input established. No local paths, raw transcript, or other private data published. Intent `laser-local-console-dummy-owner-20261219-v1` consumed; do not retry, reset or remove custody.

Exact pinned console implementation short-circuits on VT-input mode (0x0200), failed pending-count query, or nonzero count. Owner receipt cannot distinguish these three, so neither pending key-up events nor any specific terminal setting is established. New separate `scripts/sentinel_reference_laser_console_preflight_contract.py` models the reason split purely with synthetic typed observations and validates the bounded owner stop as unresolved; no Win32 adapter, keyboard/queue read, flush, mode change, secret input, network, or activation. Empty synthetic queue does not authorize prompt or retry; no counts/mode bits/records emitted. Original pinned launcher/dependency unchanged. Fourteen new unittest cases pass locally including malformed/contradictory observations, count bounds, exact short-circuit order, receipt mutations and all false authority flags; actual supplied sanitized receipt classified unresolved; inert CLI exit 2. Hosted Linux discovery minimum 553 and Windows additional exact 14-case suite (expected aggregate 207) staged, not yet observed.

Next after CI: review a distinct read-only console mode/pending-count diagnostic design without reading/removing records, changing mode, prompting or entering credentials; separate owner consent and immutable reviewed candidate required before actual local diagnostic. No replay of consumed intent or real credentials. Independent synthetic FTPS transport/listing adapter remains separate next work; no real listing/download or OneDrive upload. Independent labels 0/0 and all existing provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds unchanged.


## 2026-12-19 – Read-only console metadata binding rehearsal staged

[#1875](https://github.com/dahlinrobert-lgtm/Skog/pull/1875) merged at `9867b4e5c551403eda087cb190759b019c5b2912`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50531871331) success, Linux 553 tests (155919981504), Windows 207 (155919981938) with exact 14 new reason cases; UI and snapshot workflows success. The previous owner console stop remains ambiguous and the dummy intent remains consumed; no replay.

New `scripts/sentinel_reference_laser_console_metadata_rehearsal.py` rehearses four typed Win32 calls on **injected fabricated API only**: fixed CONIN$/CONOUT$ read-access open, GetConsoleMode, GetNumberOfConsoleInputEvents, CloseHandle; no DLL loader, real OS adapter invocation, arbitrary paths, raw queue record read, flush, mode changes, prompt, credentials, or network. Uses exact 32-bit DWORD/BOOL and pointer-sized handle signatures; both modes must be available, input VT stops before count, failed count or nonempty queue distinguished, only sanitized reason contract returned. Acquired handles closed reverse order, even after exceptions; cleanup failure overrides classification. Empty queue never authorizes input or retry. Direct isolated CLI is inert with or without arguments (exit 2). Not a real diagnostic or evidence of Windows runtime ABI/behavior; fabricated call signatures are staged for review, not live-tested. Existing pinned owner files unchanged.

Twenty new tests pass locally on Python 3.12: signature/call/access order, VT short-circuit, output mode distinct, failed/dirty/empty count, malformed BOOL, invalid/duplicate handles, exception/cleanup precedence, no forbidden API access, CLI inert. Hosted Linux minimum 573 and Windows additional exact 20 cases (expected 227) staged. Next: verify CI, review a separate immutable Windows metadata-only activation candidate and bounded one-shot approval/cleanup; no actual owner run until separately explicit consent. Real credential/no-echo gate remains held; independent synthetic FTPS listing adapter and private archive planning remain next separate work with no actual login, listing, download, cloud writes or data exposure. All prior provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Distinct console metadata-only owner candidate staged; consent held

[#1877](https://github.com/dahlinrobert-lgtm/Skog/pull/1877) merged at `e74f804cf9c353322b1d9b3d76472abead5328fb`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50532505494) success, Linux 573 tests (155921971894), Windows 227 (155921972330); UI and snapshot workflows success. The prior dummy owner intent remains consumed; no replay.

New independent `scripts/sentinel_reference_laser_console_metadata_owner_candidate.py` (SHA-256 `79f9a1af347323e18b9c09f1aec085c5af502ab444c99cc039e4dcdfc20e4f76`) stages a distinct intent `laser-local-console-metadata-owner-20261219-v1`, separate fixed local custody/staging, direct verified Python 3.12 pin, two exact source dependency pins (metadata rehearsal `22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6`, reason contract `dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e`); LF attributes added to preserve bytes. Default CLI and unrecognized arguments inert, exit 2. Exact separately expiring JSON approval and SHA-bound exclusive durable consumption marker required, one spawned worker max 20 seconds plus cleanup; no existing custody modification, no approval issued. Parent/worker verify fixed-drive paths, bytes, namespace origins and approval; reject replay/tampering, bound IPC and cleanup. Only the consumed worker may use same-console check and system32-only kernel32 metadata binding: fixed read-access devices, GetConsoleMode, GetNumberOfConsoleInputEvents and CloseHandle. Sanitized metadata reason only, no raw mode/count/records/PIDs, input prompt, phrase, credentials, queue reading/removal, mode changes, provider/network or raster. Empty queue maps to queue_empty_observed, not proof of safe secret input or authorization. All actual/authority flags stay false even on a clean result.

Twenty new tests pass locally on Python 3.12 including exact dependency pins, old intent rejection, expiry/scope, marker durability/replay/mismatch, mocked loader binding (no real DLL), reason/receipt forgery, deadline/no-retry, inert CLI and spawned synthetic worker. Hosted Linux minimum 593 and Windows additional exact 20 cases (expected 247) staged, not yet observed. Actual Windows metadata API path and runtime/cleanup behavior not exercised; no live owner command provided. Next after CI: independently verify immutable launcher and both dependency pins, review exact bounded owner runbook, ask for **separate explicit owner consent** for metadata-only one-shot before any local execution. No use of former consent. Independently proceed with synthetic FTPS transport/listing adapter and private archive planning without actual login/listing/download/cloud writes. All prior provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Metadata owner pins verified; synthetic FTPS transport staged

[#1879](https://github.com/dahlinrobert-lgtm/Skog/pull/1879) merged at `56ee9a37722f4282f93f094a5d8dd11bfe21090d`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50533380152) success, Linux 593/593 (155924709374), Windows 247/247 (155924709129), UI and snapshot workflows success. Three exact files read from immutable merge, fresh byte hashes verified: metadata owner candidate 18540 bytes `79f9a1af347323e18b9c09f1aec085c5af502ab444c99cc039e4dcdfc20e4f76`; metadata rehearsal 4087 bytes `22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6`; preflight contract 3514 bytes `dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e`. Isolated CLI exit 2 confirmation_required, zero attempts/network/queue or mode changes, all actual/authority flags false. The pinned parser accepted a fresh equivalent 15-minute synthetic approval (828 bytes) in temporary custody without marker or dispatch. Actual Windows path, metadata/cleanup and visible/no-echo remain unverified.

**Consent held** for exactly one read-only metadata-only test on owner's private Windows, verified direct pinned Python 3.12 isolated, three immutable GitHub source fetches bound to the above pins, separate custody and intent `laser-local-console-metadata-owner-20261219-v1`, fixed safe local staging, create-only 15-minute approval and one bounded worker max 20 seconds plus cleanup. No keyboard prompt/typing, account or credential, raw queue read/removed, mode changes, provider/network requests during diagnostic, raster, repeat or deletion of previous state. No previous intent reactivation. Scope and candidate reviewed; concrete PowerShell block is not yet issued and must be prepared/checked after fresh explicit consent, with exact pin/byte/inert checks and sanitized JSON/exit or STOP only. A clean reason is not authorization or proof of secure input. No actual local diagnostic performed here.

Independent new `scripts/sentinel_reference_laser_ftps_transport_rehearsal.py` exercises a finite artificial explicit FTPS transcript against the existing inventory contract. Fixed 11 phases (greeting, TLS acceptance, synthetic control peer verdict, fixture authentication, PBSZ zero, protected data, one inventory start, synthetic data peer verdict, bounded artificial JSON chunks, positive completion, clean close); exact typed phase/status and monotonic synthetic 10-second budget, max 16 chunks/64 KiB, existing 256-entry and declared-size bounds. No live host, path, callable, FTP client, socket, certificate or login; no RETR/crawl/retry; simulated TLS verdict not real peer verification, JSON is not MLSD wire format, timestamps not actual elapsed time. Invalid/incomplete/reordered transcript, TLS/protection failure, malformed data or close failure suppresses all aggregates. Inert CLI exit 2, all real source/download/storage/authority flags false. Twenty-one Python 3.12 local tests passed; Linux CI floor 614 and Windows additional exact 21 tests (expected 268) staged, not yet observed.

Next after CI: if separate metadata-only consent given, publish pinned runbook for local owner one-shot; independently design fake stream/MLSD parser and private archive manifest/capacity plan, establish official fixed directory, scope and rights before any separately approved live listing. No actual API/FTPS requests, credentials, raster, source bytes, storage or model evaluation. All previous provider/rights/custody/F03/F04/Norrbotten/Satmosaik/model/publication holds and labels 0/0 unchanged.


## 2026-12-19 – Authorized local console metadata-only owner command

[#1881](https://github.com/dahlinrobert-lgtm/Skog/pull/1881) merged at `040dbcace7386ae062153cbe5be5c22a46566507`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50534127906) success, Linux 614/614 (155927039619), Windows 268/268 (155927039251), UI and snapshot workflows success. Owner explicitly approved in conversation exactly one local read-only console metadata test on private Windows, verified direct Python 3.12 and three pin-bound GitHub code fetches, no keyboard input during diagnostic, console changes, credentials, provider calls, raster or repeat. Supersedes only consent hold for `laser-local-console-metadata-owner-20261219-v1`; prior provider and dummy intents remain consumed/unchanged.

Three source files re-read from immutable #1879 merge `56ee9a37722f4282f93f094a5d8dd11bfe21090d`, hashes and byte lengths verified again 3/3 as recorded above. Isolated inert CLI exit 2 confirmation_required, zero workers/network/queue read or removal/mode changes; all flags false. The actual pinned parser accepted a fresh equivalent 15-minute synthetic approval derived from command scope (828 bytes) in temporary custody without marker or dispatch. Static PowerShell review verified three exact pins/sizes, fixed source commit, no Read-Host or old intent, fixed registry Python pin, separate new-only custody, fixed safe paths, three no-redirect code fetches, inert preflight, exact bounded JSON schema and zero/false flags, create-only durable 15-minute approval, one bounded invocation, sanitized receipt only or STOP. PowerShell unavailable in this environment; not parsed or executed by PowerShell, not actual Windows metadata evidence.

Next: merge this documentation PR then owner copies only [the new metadata-only command](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md#authorized-local-console-metadata-only-command) into ordinary interactive PowerShell on private Windows once. After starting the block **do not type anything**; no test phrase, no login, no retry/remove/reset even if preflight stops. Return only sanitized JSON/exit code or STOP stage. Exit 2 and status blocked deliberate even for queue_empty_observed; no proof of masked input or real credential handling. Source requests, FTPS listing/download, raster, OneDrive/Azure writes, model/publication remain unauthorized; labels 0/0. Next engineering: classify owner receipt, then separately review any future dummy/credential feasibility steps; independently continue synthetic stream/MLSD parser and private archive planning. No actual local diagnostic or external provider traffic performed by this PR.


### Authorized local console metadata-only command

After this documentation PR is merged, copy the complete single block below into ordinary interactive PowerShell on your private Windows computer exactly once. Do not copy previous commands. After starting the block, do not type anything; there is no confirmation prompt, no test phrase, and no login. Wait for the bounded JSON/exit code or STOP stage; return only that output, no local paths or screenshots needed. Do not repeat the block or delete/alter staging or custody files, even if it stops before the diagnostic. Exit 2 is expected and status remains blocked even for an empty queue. The three code downloads are the only intended network operations; no provider call or credential input. The PowerShell block was statically checked, not executed on Windows.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $Stage = 'scope'
    try {
        function Safe-Directory([string]$Path) {
            if ($Path -notmatch '^[A-Za-z]:\\' -or
                [IO.Path]::GetFullPath($Path) -ine $Path -or
                [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) { throw 'stop' }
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
        $Custody = Join-Path $Parent 'LaserConsoleMetadataOwner'
        if (Test-Path -LiteralPath $Custody) { throw 'stop' }
        New-Item -ItemType Directory -Path $Custody | Out-Null
        Safe-Directory $Custody
        function Assert-EmptyCustody {
            Safe-Directory $Custody
            if (@(Get-ChildItem -LiteralPath $Custody -Force).Count -ne 0) { throw 'stop' }
        }
        Assert-EmptyCustody
        $Intent = 'laser-local-console-metadata-owner-20261219-v1'
        $Approval = Join-Path $Custody ($Intent + '.approval.json')

        $Stage = 'code_staging'
        $Root = Join-Path $Parent ('LaserConsoleMetadata-code-' + [guid]::NewGuid().ToString('N'))
        $Launcher = Join-Path $Root 'launcher'
        $Bundle = Join-Path $Root 'bundle'
        $Scripts = Join-Path $Bundle 'scripts'
        foreach ($D in @($Root,$Launcher,$Bundle,$Scripts)) {
            New-Item -ItemType Directory -Path $D | Out-Null
            Safe-Directory $D
        }
        $Commit = '56ee9a37722f4282f93f094a5d8dd11bfe21090d'
        $Entry = 'sentinel_reference_laser_console_metadata_owner_candidate.py'
        $Pins = [ordered]@{
            'sentinel_reference_laser_console_metadata_owner_candidate.py' = '79f9a1af347323e18b9c09f1aec085c5af502ab444c99cc039e4dcdfc20e4f76'
            'sentinel_reference_laser_console_metadata_rehearsal.py' = '22bf4cc415439aed4d95cb5ce98d8c85dda416735c36b1c8815e032d82059bb6'
            'sentinel_reference_laser_console_preflight_contract.py' = 'dfee4ea65ee08dbefb033afb7b7347d1334522d3a14127692bc55b8c300db94e'
        }
        $Sizes = @(18540,4087,3514)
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
                @(Get-ChildItem -LiteralPath $Scripts -Force).Count -ne 2) { throw 'stop' }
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
        $Flags = @('actual_console_verified','actual_credential_input_verified','actual_reference_verified','actual_historical_coverage_verified','model_evaluation_authorized','live_execution_authorized','visual_no_echo_verified','prompt_authorized','retry_authorized')
        $Zero = @('network_requests','queue_records_read','queue_records_removed','console_mode_changes')
        function Is-Integer($Value) { return ($Value -is [int] -or $Value -is [long]) }
        function Assert-Report($R) {
            $Expected = @('status','reason','approval_consumed','console_worker_attempts_upper_bound','same_console_observed') + $Flags + $Zero
            $Names = @($R.PSObject.Properties.Name)
            if ($Names.Count -ne $Expected.Count -or @($Names | Where-Object { $_ -cnotin $Expected }).Count -ne 0) { throw 'stop' }
            if ($R.status -cne 'blocked' -or $R.reason -isnot [string] -or
                $R.approval_consumed -isnot [bool] -or $R.same_console_observed -isnot [bool] -or
                -not (Is-Integer $R.console_worker_attempts_upper_bound) -or
                $R.console_worker_attempts_upper_bound -notin @(0,1)) { throw 'stop' }
            foreach ($Flag in $Flags) { if ($R.$Flag -isnot [bool] -or $R.$Flag -ne $false) { throw 'stop' } }
            foreach ($Field in $Zero) { if (-not (Is-Integer $R.$Field) -or $R.$Field -ne 0) { throw 'stop' } }
            if ($R.console_worker_attempts_upper_bound -eq 1 -and -not $R.approval_consumed) { throw 'stop' }
            if ($R.same_console_observed -and (-not $R.approval_consumed -or $R.console_worker_attempts_upper_bound -ne 1)) { throw 'stop' }
        }
        Assert-Report $Check
        if ($Exit -ne 2 -or $Check.reason -cne 'confirmation_required' -or
            $Check.console_worker_attempts_upper_bound -ne 0 -or $Check.approval_consumed -ne $false -or
            $Check.same_console_observed -ne $false) { throw 'stop' }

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
                purpose = 'console_metadata_only'
                max_workers = 1; deadline_seconds = 20; network = $false; credentials = $false
                prompt = $false; queue_records = $false; mode_changes = $false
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
        Write-Host 'Code and inert preflight verified. Starting one local read-only metadata attempt. Do not type anything; no retry.'
        $Result = & $Py -I -S -B $Script '--confirm-owner-one-shot-console-metadata-only' $Pins[$Entry] $ApprovalHash 2>$null
        $Exit = $LASTEXITCODE
        # The pinned launcher returns bounded, sanitized JSON; exit 2 is expected.
        if ($Exit -ne 2) { throw 'stop' }
        if (@($Result).Count -ne 1 -or $Result -isnot [string] -or $Result.Length -gt 2048) { throw 'stop' }
        $Parsed = $Result | ConvertFrom-Json
        Assert-Report $Parsed
        $Reasons = @('console_handle_unavailable','console_modes_unavailable','vt_input_enabled','queue_count_unavailable','queue_has_pending_events','queue_empty_observed','console_metadata_failure','console_metadata_cleanup_unverified','console_metadata_binding_unavailable','console_not_shared','deadline','input_cancelled','deadline_or_receipt','worker_failure','request_outside_plan','worker_cleanup_unverified','untrusted_receipt','unsafe_path','owner_windows_required','owner_runtime_required','interpreter_digest','owner_staging_required','bundle_shape','bundle_digest','byte_budget','file_changed','import_already_loaded','import_origin','approval_digest','approval_record','approval_expiry','custody_shape','already_consumed','marker_write_failed','outside_scope','local_failure')
        if ($Parsed.reason -cnotin $Reasons) { throw 'stop' }
        $SharedReasons = @('console_handle_unavailable','console_modes_unavailable','vt_input_enabled','queue_count_unavailable','queue_has_pending_events','queue_empty_observed','console_metadata_cleanup_unverified','console_metadata_binding_unavailable')
        if ($Parsed.reason -cin $SharedReasons -and -not $Parsed.same_console_observed) { throw 'stop' }
        if ($Parsed.reason -ceq 'console_not_shared' -and $Parsed.same_console_observed) { throw 'stop' }
        $Parsed | ConvertTo-Json -Compress
        Write-Host ('Probe exit code: ' + $Exit)
    } catch {
        Write-Host ('STOP at stage: ' + $Stage + '; do not retry or remove files.')
    }
}
```


## 2026-12-19 – Consumed metadata owner observation; synthetic MLSD-wire census staged

[#1881](https://github.com/dahlinrobert-lgtm/Skog/pull/1881) and [#1885](https://github.com/dahlinrobert-lgtm/Skog/pull/1885) merged; #1885 immutable merge `7fa22501c7afaf4df12d3e88229e853e3d66a297` verified. Owner supplied bounded Windows result after code/inert check: exit 2, blocked, queue_has_pending_events, approval_consumed=true, console_worker_attempts_upper_bound=1, same_console_observed=true, network_requests=0, queue_records_read=0, queue_records_removed=0, console_mode_changes=0, all prompt/retry/actual/authority flags false. The supplied sanitized JSON exactly matches the pinned metadata candidate report shape/types/values; owner-reported observation, not independent host execution. No private paths/transcript published. This establishes that nonzero pending events were observed in this distinct run, not which events, their count, origin, or the cause of the earlier ambiguous dummy stop. Both local console intents consumed; no replay/reset/remove. No masked input or real secret capability established. Do not flush, drain, peek record contents, change modes or automatically retry. Future input route requires separate security/design review and fresh authorization; a separately approved official bulk route may reduce dependency on custom console authentication.

New `scripts/sentinel_reference_laser_ftps_mlsd_rehearsal.py` and tests implement a restricted synthetic MLSD-style wire subset over the existing finite artificial transport transcript. Shared internal transport validation factored without changing original public JSON fixture behavior; successful terminal transfer and clean close required before parsing. Bounded 16 chunks/64 KiB, 256 lines, 512 bytes/line, strict CRLF and printable ASCII, one separating space, semicolon facts, case-insensitive keys with duplicate rejection, explicit file/dir only, conservative existing name/size/modify contract and casefold collision checks. Unknown facts, cdir/pdir, fractional timestamps, non-ASCII, empty wire payload, incomplete lines and malformed/oversize input fail closed rather than silently normalize or infer absence. Aggregate only; no path/name publication, no partial counts on failure. No actual MLSD compatibility, certificate, directory, source presence or historical coverage established. No FTP client/network/read/write operation; CLI inert exit 2.

Local isolated Python 3.12: 55/55 tests passed across 12 existing inventory, 21 existing transport and 22 new wire tests. Workflow Linux minimum 636 and Windows additional exact 22 (expected 290) staged; hosted CI not yet observed. Next: verify CI, build synthetic private archive manifest and capacity/transfer envelope (original preservation, SHA-256, no overwrite/hydration, date provenance, explicit sample scope); verify provider directory and rights via documentary route before any distinct live listing consent. Reassess safe input with no replay, no automatic console changes; separate approval before any actual diagnostic or authentication. No real service calls/login/listing/download/raster/OneDrive/Azure writes/model/publication. Independent labels 0/0 and all existing scope, rights, custody, F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic private archive manifest and capacity envelope staged

[#1887](https://github.com/dahlinrobert-lgtm/Skog/pull/1887) verified merged at `d42b924b8a4466be93e6ad747e1972d16d680d42`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541104234) success, Linux 636/636 (155948937360), Windows 290/290 (155948937026), UI and snapshot workflows success. The previous console observations and consumed intents are unchanged; no replay.

New `scripts/sentinel_reference_laser_private_archive_contract.py` stages a pure artificial sample manifest/capacity planner for future private OneDrive original archive. Exact shape, fixture-only sample scope, max 32 proposed files/256 prior rows, synthetic generation identifier, explicit complete prior fixture, create-only generation (reject any existing generation), conservative filenames and casefold collision checks, bounded declared bytes/transfer budget, explicit SHA-256, retrieval UTC and separate remote modification UTC. Unknown scan date stays null/unverified; no inferred historical coverage or licensing/source authority. Future live prior completeness, rights, capacity, sync and source identity require independent evidence; synthetic input flags are not such evidence.

Capacity envelope conservatively requires 3x declared original bytes of local free space (staging, locally available synced original, separate working copy) plus explicit local reserve and 1x declared bytes cloud free plus cloud reserve, independent transfer cap; no dedup savings, extraction, raster working-set or storage service overhead measured. This is a proposed synthetic planning decision, not a measured OneDrive quota or authorized transfer limit. Separate bounded synthetic copy verification compares exact byte lengths and SHA-256 across three artificial byte copies, requires explicit locally available/sync-complete fixture observations, no hydration or overwrite; any error suppresses all plan/manifest output. Canonical synthetic manifest digest binds scope, generation, rows and provenance; no raw names or artifacts in output. No path, filesystem, network or storage access, no credentials. Direct CLI inert exit 2, actual/authority flags stay false.

Thirty new unittest cases pass locally on Python 3.12 covering capacity boundaries and invalid types, sample scope, incomplete prior, generation collision, names/digests/dates, unavailable copies, sync/integrity errors, manifest stability and late failure suppression. Hosted Linux minimum 666 and Windows additional exact 30 (expected 320) staged, not yet observed. Next: verify CI, bind the synthetic listing/selection receipt to exact proposed manifest and review official product/directory/rights and actual local/cloud capacity via separate read-only approved scope; prepare only a small named sample acquisition plan, no full-country pull or guessing paths. Actual FTPS login/listing, raster download, OneDrive/Azure writes, credential input/model/publication remain unauthorized; labels 0/0 and all scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic listing-to-private-archive selection binding staged

[#1890](https://github.com/dahlinrobert-lgtm/Skog/pull/1890) verified merged at `2107a166aecc9873d14b8a007e590e4862cd7939`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541806586) success, Linux 666/666 (155951134800), Windows 320/320 (155951134682); UI success and snapshot [#1912](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50541806597) success after rerunning only failed jobs. Initial unrelated SQLite concurrency test lock failure, cause not independently resolved; no database/safety code changed. Consumed owner intents unchanged.

New `scripts/sentinel_reference_laser_archive_selection_contract.py` combines only fabricated complete MLSD transcripts, explicit bounded selection and the existing synthetic archive contract. Refactored MLSD row parsing internally; existing aggregate interface unchanged. Selection requires 1–32 exact case-sensitive names, casefold collision rejection, valid entire listing (including unselected rows), complete transfer and clean close, nonempty file only, no directory or inferred selection. Digest-only synthetic receipt binds exact wire bytes, generation, sample scope and sorted chosen names; stable across chunk boundaries and selection order but wire changes deliberately invalidate it. Receipt is not a signature, authority or live provenance.

Replays validated transcript and exact selection against manifest; rejects added/omitted/substituted files, size and remote-modification discrepancies (including absent timestamp), preserves unknown scan date, and requires complete three-copy size/SHA-256/sync checks and bounded capacity. Final synthetic binding digest joins receipt, verified manifest digest and capacity-plan aggregate. Not a complete capacity-observation/rights proof; raw names, partial counts or digests suppressed on failure. No live adapter, path, original-file access, network, download, cloud or local storage write by contract; CLI inert exit 2, all actual/authority flags false. Thirty new local tests and 52 existing archive/MLSD tests passed (82/82 Python 3.12 isolated); hosted Linux floor 696, Windows additional exact 30 (expected aggregate 350) staged, not yet observed.

Next after CI: independently verify official product/directory/rights from provider documentation or written confirmation, without guessing paths or issuing actual service requests; stage a separate synthetic local/cloud capacity-observation contract (no actual OneDrive inspection yet) and define fixed small named sample scope only after evidence. Any actual local/cloud capacity observation, authenticated listing, download or upload requires separate explicit approval with fixed bounds. No replay of previous intents, real credential entry, raster, original archive access, source/model/publication or production changes authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Synthetic local/cloud capacity observation contract staged

[#1892](https://github.com/dahlinrobert-lgtm/Skog/pull/1892) verified merged at `cd248a60ebed05e0349218b4daba88808d39812d`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543058273) success, Linux 696/696 (155955039317), Windows 350/350 (155955039000), UI and snapshot #1917 success. Previous consumed intents unchanged.

New `scripts/sentinel_reference_laser_archive_capacity_observation.py` rehearses exact fabricated local volume and cloud quota observations against the existing private archive plan, with no live adapter, actual clock, path, credentials or network. Requires same synthetic fixed local volume for staging, synced originals and separate working copies (multi-volume allocation deliberately held); exact synthetic target account and generation, two complete paired observations, exact fields/types, normal quota state, consistent bounded total/free/caller-available and total/used/remaining counters. Changed total, substituted identity, incomplete/unknown data, stale/future or overlapping/replayed readings fail closed. Proposed fixture policy: each sample no older than 300 seconds relative to supplied artificial evaluation UTC, pair skew max 30 seconds; subsequent pair strictly after first. These limits are synthetic design choices, not measured provider behavior or real clock evidence.

Uses the minimum caller-available local bytes and minimum reported cloud remaining bytes across both pairs, not raw disk free or total quota minus used. Requires exact match with existing manifest capacity inputs, retains 3x original-copy local and 1x cloud space plus explicit reserves, independent transfer cap, and computes conservative original-byte ceiling. No extraction overhead, network speed, quota reservations or subsequent free-space guarantees measured. Digest binds exact validated fixture and observation inputs; not a signature, real observation certificate or authority. No identifiers/raw readings in output; failures suppress all plan/ceiling/digest. CLI inert exit 2, all actual/authority flags false. Existing archive/selection code unchanged.

Local isolated Python 3.12: 119/119 cases passed (37 new, 82 existing selection/manifest/MLSD); exact 37 standalone passed. Hosted Linux minimum 733 and Windows additional exact 37 (expected aggregate 387) staged, not yet observed.

Next after CI: review a distinct read-only local capacity candidate and cloud quota evidence route (manual owner-reported aggregate or independently reviewed read-only adapter), with exact scope, privacy, fixed targets, no hydration and separate explicit owner approval before any actual observation; no selection of an actual sample until official product/directory/rights have been corroborated through documentation or provider confirmation. Actual local disk/OneDrive quota not observed; all previous consent gates remain consumed/unchanged. No real service calls, login/listing, original files, download/raster, OneDrive/Azure/production writes, model/publication authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Fixed-root read-only capacity and manual quota display rehearsal staged

[#1895](https://github.com/dahlinrobert-lgtm/Skog/pull/1895) verified merged at `e86f765a173d30917a56dcd0c7a22671a12076bb`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50543737312) success, Linux 733/733 (155957135140), Windows 387/387 (155957134822), UI and snapshot #1922 success. Previous consumed intents unchanged.

Official Microsoft documentation reviewed, not a local/provider observation: [GetDriveTypeW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getdrivetypew), [GetDiskFreeSpaceExW](https://learn.microsoft.com/en-us/windows/desktop/api/fileapi/nf-fileapi-getdiskfreespaceexw), and [personal Microsoft cloud storage quota](https://support.microsoft.com/en-us/onedrive/what-is-microsoft-cloud-storage). Caller-available bytes and caller-scoped total can differ from volume-wide figures under quotas; do not identify caller total as physical volume total or require raw free <= caller total. Personal cloud storage may be shared with other Microsoft services; do not infer dedicated OneDrive free bytes from subscription size alone.

New `scripts/sentinel_reference_laser_archive_capacity_readonly_rehearsal.py` rehearses injected fabricated Win32 binding only: fixed C:\\ root, GetDriveTypeW (DWORD) before each of two immediate GetDiskFreeSpaceExW calls (signed BOOL, three unsigned 64-bit outputs), no other APIs, no DLL loader. Reject non-fixed drive, unsuccessful/malformed results, unwritten counters, inconsistent or excessive counters and changing caller total. Uses the smaller caller-available value, floors to whole GiB for privacy, suppresses outputs on late failure. Root choice reflects previously observed local C: path, not evidence that archive/staging/working targets share that volume, that device is physically internal, or that identity remained stable. No real clock, quota or file/path inspection; not an exact input for the earlier capacity contract.

Separate pure synthetic manual personal-account quota display classification: exact shape, explicit private account selection, normal quota state, exact byte figures total/used/remaining, reject rounded/unknown/missing/contradictory values; even exact display is owner-reported, not direct account or quota proof. Shared aggregate quota caveat retained. Only whole-GiB lower bound emitted and no account identifiers, raw counters, paths, files or credentials. CLI inert exit 2, actual/authority flags false. Prior capacity/selection contracts unchanged. No actual local/OneDrive API access, no source traffic.

Local isolated Python 3.12: 97/97 cases pass (30 new, 67 prior capacity/manifest cases); exact 30 standalone passed. Hosted Linux minimum 763 and Windows additional exact 30 (expected aggregate 417) staged, not yet observed.

Next after CI: prepare and independently review distinct local owner one-shot candidate/runbook, with fresh separate consent before actual execution: private Windows PC, verified Python 3.12, pin-bound code fetches, only fixed C: root, at most two drive-type and two disk-capacity queries, bounded elapsed time/cleanup, report coarse lower-bound aggregate or STOP only, no scanning directories, no OneDrive sync/hydration, no provider API, no retry. Proposed manual cloud route: owner may separately choose to view their existing personal Microsoft storage dashboard and report only displayed quota/used/remaining figures plus unit and whether exact or rounded, no email/account ID, screenshots or credentials. No actual dashboard visit, automatic cloud read or owner command issued here; rounded values cannot establish exact capacity. Distinct target-volume identity, usable exact cloud remainder, paired freshness, actual free space and rights remain held; official Skogsstyrelsen directory/product/rights still require independent documentary confirmation before an actual sample. No old intent replay, actual listing/login/download/raster/model/publication or storage writes authorized. Independent labels 0/0 and all other scope/rights/custody/F03/F04/Norrbotten/Satmosaik holds unchanged.


## 2026-12-19 – Distinct fixed-root capacity owner candidate staged; consent held

[#1898](https://github.com/dahlinrobert-lgtm/Skog/pull/1898) verified merged at `0ce46a1e46c59cdae7ca5d4fc970a70b5eaa98ec`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50544564140) success, Linux 763/763 (155959725578), Windows 417/417 (155959725746), UI and snapshot #1928 success. Prior consumed owner intents unchanged.

New `scripts/sentinel_reference_laser_archive_capacity_owner_candidate.py` (17,984 bytes, SHA-256 `34dbdb7fc973329cf1c3677649b33559a58cf9a03474dcfabfe049eb005b2dcd`) stages distinct intent `laser-local-root-capacity-owner-20261219-v1`, separate fixed local custody LaserRootCapacityOwner and new LaserRootCapacity-code staging. Reuses prior reviewed structural owner gate pattern with direct pinned Python 3.12; three pinned source dependencies: readonly rehearsal `4b9481594548dacd3ac457f952c194bd00210bdde530083631293d73472e9a4f`, private archive contract `3cc7d3f5c5f2ed80d2946e8055ec812fd27ab2ec6017c35dcdb2fad41752cd09`, FTPS inventory contract `f075563e07611905083d91623f195d459eb37d473cf71d6d15e6e1eb88c14e2e`; LF pins staged. Default/unrecognized CLI inert exit 2. Exact expiring approval binds intent/scope/launcher/dependencies/interpreter; exclusive durable consumption marker before dispatch; no approval created here. Parent/worker verify lexical C: staging and safe ancestry (no actual drive type calls in path checks, not physical identity), hashes, namespace origins and bounded approval. Only one spawned worker after consumption, monotonic 20-second worker deadline plus bounded termination cleanup; parent preflight not included in worker deadline.

Only consumed worker may use system32-only kernel32 binding and existing reviewed fixed-root rehearsal call sequence: at most two GetDriveTypeW and two GetDiskFreeSpaceExW calls for C: root, no other capacity API, no original file or data-path scan; code/custody reads and durable approval marker separate. Suppress coarse result on failure/time/cleanup/unauthenticated IPC; exact nonce and approval digest-bound receipt, whole GiB floor of smaller caller-available reading only. Query counts are upper bounds, not actual observed counts. Root observation is not physical target identity, exact capacity input or reservation; all downstream/authority flags remain false. Actual Windows ABI/call/cleanup not executed; no code download, cloud, provider or original-file access. Manual quota route unchanged, requires owner-selected displayed aggregate, no exact remainder inferred from rounded values.

Thirty new Python 3.12 isolated local tests passed, including exact dependency hashes, inert CLI, approval shape/expiry/old intent/custody, marker replay, no dispatch before approval, worker deadline, mocked system32 loader (no actual DLL), IPC/receipt tampering and spawned synthetic success/failure/timeout; hosted Linux minimum 793, Windows additional exact 30 (expected aggregate 447) staged, not yet observed.

Next after CI: independently verify immutable launcher and three dependencies, prepare/review exact owner command; separate explicit approval required before actual one-shot on private Windows PC with verified direct Python 3.12, four immutable GitHub code fetches, C: root only, at most two drive-type and two disk-capacity queries, no scanning original directories, cloud API, credentials, Skogsstyrelsen call, raster or retry. Report sanitized JSON/exit or STOP only, no raw counters, paths or account identifiers. The worker's deadline does not bound all PowerShell staging, which requires separate command review. No live owner command provided yet. Owner may separately report personal storage display aggregate with unit and precision; no login or quota read by this PR. No target-volume identity/usable exact cloud remainder/rights corroboration yet; no live sample, source access, download, model/publication or storage writes authorized. Independent labels 0/0 and all previous gates and holds unchanged.


## 2026-12-19 – Fixed-root capacity candidate pins verified; command draft held

[#1900](https://github.com/dahlinrobert-lgtm/Skog/pull/1900) verified merged at `fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead`; [reference CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50545483327) success, Linux 793/793 (155962590837), Windows 447/447 (155962591101), UI and snapshot #1934 success. All previous consumed intents unchanged.

Four source files fetched from immutable merge and separately from main, exact byte equality and SHA-256 verified 4/4: owner launcher 17,984 bytes `34dbdb7fc973329cf1c3677649b33559a58cf9a03474dcfabfe049eb005b2dcd`; readonly rehearsal 5,128 bytes `4b9481594548dacd3ac457f952c194bd00210bdde530083631293d73472e9a4f`; private archive contract 7,898 bytes `3cc7d3f5c5f2ed80d2946e8055ec812fd27ab2ec6017c35dcdb2fad41752cd09`; FTPS inventory contract 5,155 bytes `f075563e07611905083d91623f195d459eb37d473cf71d6d15e6e1eb88c14e2e`. Isolated Python 3.12 inert CLI verified exit 2, confirmation_required, zero worker/query/network/cloud/source counters, no consumption, no floor and all authority flags false. Actual pinned parser accepted a fresh equivalent 15-minute synthetic approval record (1,012 bytes) in temporary custody without marker/dispatch; four individual scope mutations (query bounds, cloud, hydration) rejected.

Prepared [held command draft](SENTINEL_LASER_ROOT_CAPACITY_OWNER_DRAFT_2026-12-19.md) SHA-256 of LF PowerShell block `b279c7de71c553474e893632f812550dd932af8169ec5800d2042933843c4155`. It deliberately stops at scope before any staging/action, with false consent guard. Do not edit/run it. Static review verified exact four pins/sizes, fixed source commit, direct registry interpreter search and existing interpreter pin, lexical C: and safe ancestry (no extra disk query in wrapper), distinct create-only custody and expiry, four no-redirect downloads with per-fetch timeout, exact preflight/report keys and approval scope, single bounded candidate invocation, sanitized aggregate only, no extra disk API or old intent. PowerShell unavailable here; not parsed/executed in PowerShell, not actual Windows ABI or runtime evidence. Parent staging remains outside worker deadline. No approval file created on owner PC, no actual Windows/OneDrive measurement, provider access, raster or storage action.

**Consent held** for distinct intent `laser-local-root-capacity-owner-20261219-v1`: exactly one future local attempt on private Windows PC without employer VPN/proxy, verified direct pinned Python 3.12, four immutable GitHub code fetches, C: root only, at most two drive-type and two disk-capacity queries, one worker max 20 seconds plus cleanup, only code/custody staging and durable consumption writes. No source directory scan, credentials, cloud/OneDrive API, hydration, Skogsstyrelsen call, raster or repeat. After separate explicit consent and merge, publish reviewed authorized command replacing draft guard through a distinct documented authorization; return only bounded JSON/exit or STOP. Do not retry/remove custody. Root floor is not exact capacity or physical target identity. Manual personal Microsoft storage quota route separate; owner may report displayed total/used/remaining plus units and precision only, no credentials/screenshot/identifier; rounded figures cannot establish exact remainder. Rights, target paths/volume identity and usable exact cloud remainder remain held before any actual sample selection. No model evaluation/source/publication authorized; independent labels 0/0 and all previous holds unchanged.


## 2026-12-19 – Authorized fixed-root local capacity owner one-shot command

[#1903](https://github.com/dahlinrobert-lgtm/Skog/pull/1903) verified merged at `7231adc9047d73ad5316156c12cfd3d72355caf7`; [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50546318984) success. Owner explicitly approved in conversation precisely one write-protected local measurement from private Windows without employer VPN/proxy, verified Python 3.12, four pin-bound GitHub code fetches, at most two drive-type and two disk-capacity queries on C:, no original-data inventory, OneDrive API, Skogsstyrelsen call, raster or repeat. Supersedes only consent hold for `laser-local-root-capacity-owner-20261219-v1`; prior consumed intents unchanged. Code/custody staging and durable consumption writes remain as in proposed scope, not source/data writes.

Held draft re-read from immutable #1903 merge and main; exact SHA-256 `b279c7de71c553474e893632f812550dd932af8169ec5800d2042933843c4155` verified. Four exact candidate source files re-read from #1900 immutable merge `fcb0b069092ceeb7fb95a8eb6e2b9fe6631dcead` and main, all pins and byte sizes independently matched. Authorized [separate single owner command](SENTINEL_LASER_ROOT_CAPACITY_OWNER_AUTHORIZED_2026-12-19.md) is byte-identical to draft except consent guard/comment; exact LF block SHA-256 `2eecf51d7241b38eea2b86eda1a85ec09d19d9de61fd4395000fc421c0f49cbf` (13,642 bytes). Static checks repeated for exact pins/sizes, scope, preflight/report keys, fixed source commit, no extra disk API and one invocation, no old intent. Fresh equivalent 15-minute synthetic approval accepted by pinned parser in temporary custody without marker/dispatch. Inert CLI exit 2 confirmation_required and zero worker/query/network/cloud/source counters, no consumption/floor and all authority flags false. PowerShell unavailable in this environment; not parsed/executed in PowerShell, not actual Windows ABI or observation. No code download or local owner approval created here.

Next after merging this documentation PR: owner opens [authorized command](SENTINEL_LASER_ROOT_CAPACITY_OWNER_AUTHORIZED_2026-12-19.md) and copies complete single block into ordinary interactive PowerShell exactly once, no edits, no additional input. Return only sanitized JSON/exit or STOP stage; no paths, credentials, screenshots or raw counters. Exit 2 and blocked status expected even for successful floor observation. No retry/remove custody, even if preflight stops. Worker deadline 20 seconds plus cleanup; whole wrapper/staging not covered by worker deadline; each intended code fetch bounded timeout/no redirects. No actual local capacity or cloud quota yet, no physical target identity or reserved capacity. Manual personal Microsoft storage aggregate route separate; rights/product/directory and exact usable quota remain held before actual sample. No source/provider requests, credentials, raster, OneDrive/Azure data writes, model/publication authorized. Independent labels 0/0 and all other holds unchanged.


## 2026-12-19 – Consumed fixed-root owner receipt and offline capacity screening

PR #1905 merged (6728f2551a62c904d99dc92f164d8dd27957c129); its customer UI CI run 50547065927 succeeded. The owner supplied a bounded Windows result after pinned/inert preflight: exit 2, blocked, root_capacity_observed, approval_consumed=true, worker upper bound 1, each drive-type/disk-capacity query upper bound 2, network/cloud/source counters zero, downstream authority and actual-verification flags false. The full receipt matched the pinned candidate's positive report shape and types and the new offline classifier. This is owner-reported evidence, not independent host execution. The observed coarse GiB floor remains private; no raw transcript, private paths or account identifiers are published. The fixed-root capacity intent is consumed: do not retry, reset or remove custody files.

New pure offline module `scripts/sentinel_reference_laser_archive_owner_capacity_receipt.py` and corresponding tests classify the exact positive receipt and exit code and provide a hypothetical local-only, whole-GiB screening bound (floor minus explicit positive reserve, divided by three, rounded down). No independent host, freshness, target-volume or cloud-quota verification; no disk or cloud calls, no authority grant. A separate exact manual quota-report gate rejects rounded, missing or contradictory values and requires the intended personal account and normal quota state. CLI remains inert. All 23 focused tests passed locally in isolated Python 3.12; CI staged, pending (Linux minimum 816, Windows expected 470). No production data was tested.

Next: manually obtain the intended personal Microsoft storage quota display (total/used/remaining, units and rounding status; no identifier, screenshots or credentials). Rounded figures are planning hints only. Verify provider product/directory/rights and actual selected target volume, reserve and working-space requirements before any separately approved real sample. No source requests, download, raster, OneDrive/Azure writes, model evaluation or production activation authorized. Previous one-shot gates remain unchanged; reference labels remain 0/0.


## 2026-12-19 – Rounded personal quota observation and staged archive plan

[#1908](https://github.com/dahlinrobert-lgtm/Skog/pull/1908) verified merged at `8c117fd4533a69a72416bee837864734cc2b1d9c`; [synthetic CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50547741126) both Linux and laser-windows-synthetic succeeded; customer UI 50547741157 and snapshot storage 50547741109 succeeded. Owner supplied a personal OneDrive UI display of total and used storage in rounded GB, without an exact remaining-byte measurement. Approximate difference is useful for planning only; private values, account identifiers and screenshot are not published. No direct account/volume observation, quota reservation or authoritative rounding model. Existing exact-byte quota classifier must continue to reject this observation as exact evidence; no code or gate change. Previous local floor is owner-reported historical evidence only. Consumed owner intent remains closed.

Planning recommendation: separate bounded geographic sample(s) rather than national collection by default. Keep original downloads in a fixed local staging area outside sync, then hash and validate declared sizes/format/CRS and provenance; only separately authorized verified immutable originals and manifest may enter private cloud archive. Keep derived working copies local; do not assume compressed/extracted sizes or duplicate/previous-generation space. Local and cloud reserves must be independently selected; cloud quota is the preliminary tighter constraint, not a proof of feasibility. Preserve historical generations, no overwrite/delete to free space, no automatic hydration or upload. Exact fresh usable capacity, physical target identity, provider directory/product/rights, listing scope and size, generation overlap, approved sample limits, and safe authenticated transport remain prerequisites. Official FTPS documentation previously recorded is not evidence of an actual directory or historical raster coverage.

Next: resolve documentary product/directory/rights evidence and select a small geographic pilot proposal without live access; obtain fresh appropriate exact capacity evidence before any actual sample decision. If exact cloud quota is unavailable, keep cloud placement held and consider a separately approved local-only pilot; do not weaken the exact gate. No service request, login, listing, raster, original file, storage write, model evaluation or production activation authorized. Independent labels 0/0 and all previous holds unchanged.


## 2026-12-20 – Documentary laser product evidence and local-first pilot proposal

[#1914](https://github.com/dahlinrobert-lgtm/Skog/pull/1914) verified merged at `6768a846f83349bfebfb8d897914ac7a8568c023`; customer UI workflow 50553029508 succeeded. [Documentary evidence and pilot proposal](SENTINEL_LASER_PRODUCT_EVIDENCE_AND_LOCAL_PILOT_2026-12-20.md) records official product v4.0/technical specification, current FTPS information and open-data/REST pages. Newer laser tree-height explicitly described as open data (default CC0 absent exception); NH access separately conditioned; exact package terms and project authorization still held. Generation 2 MRF versus generation 3 COG, 1 m signed 16-bit decimeter raster, scan dates in 2.5 km index cells (may have multiple dates), possible broader Luleå generation-3 footprint. Neither index-cell size nor broad footprint establishes physical files, actual coverage, historical availability or pixel/date correspondence. Provider directory, packaging and actual byte count unresolved; no guessed path or credentials copied.

Proposed engineering-only first sample: one Luleå-area metadata cell and one corresponding self-contained COG if exact product/directory/coverage/size evidence supports it. Theoretical base pixels for one full 2.5 km square = 12,500,000 bytes, not a transfer estimate or authority. Exact cell/file selection unset. Next: resolve authoritative directory and package-specific terms; prepare/review separately bounded listing-only intent and get distinct explicit owner consent before activation; no RETR. Fresh exact target capacity, reserve, file/generation/date binding and separate sample approval before any download. Cloud quota remains rounded, placement held; no code or gate changes. No actual source/service request, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Synthetic initial-directory discovery and separate documentary review

[#1922](https://github.com/dahlinrobert-lgtm/Skog/pull/1922) verified merged at `e73d24eaae7b87c57c71d418ed349ef4028fc7d8`; customer UI workflow 50554632806 succeeded. Exact product directory still not established in public documentary evidence. A proposed initial-login-directory discovery is distinct from a resolved product directory or assumed "/" root. No guessed CWD, recursion, download or follow-up listing.

New `scripts/sentinel_reference_laser_ftps_directory_discovery.py` and tests rehearse only artificial scope and complete bounded MLSD transcript using unchanged existing inventory, transport and wire validators. Exact synthetic scope: initial login directory, one simulated MLSD, zero CWD/RETR/retry, 256 rows, 64 KiB wire and 10 seconds synthetic elapsed, existing chunk/line/declared-size limits. No real transport, actual host/path, credential, custody or file adapter. After synthetic completion and clean close, census plus SHA-256 of exact artificial wire bytes; no names emitted. Separate artificial documentary review requires exact wire digest, exact listed single directory name (not a file, case variant or guess), both product and terms fixture assertions; no automatic choice or second command. Digest is fixture correlation, not authenticity, authority or a real directory/rights observation. Failures suppress aggregates and digest. CLI inert exit 2, all actual/authority flags false. Local isolated Python 3.12: 17 new and 22 existing MLSD tests passed (39 total); CI Linux floor 833 and Windows +17 expected 487 staged, pending.

Next: review a distinct, inert initial-directory discovery owner candidate and explicit TLS/credential handling with bound control/data operation limits. Confirm that provider public account/scope and product-specific terms permit this discovery; if unable, resolve by documentary guidance, no guessed directory. Seek separate owner approval before any actual initial-directory listing. Any later product-directory listing requires independent review and fresh authorization. Exact file, fresh capacity, sample and cloud approval remain held, no source requests, login, listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Synthetic strict FTPS control/data sequencing candidate

[#1925](https://github.com/dahlinrobert-lgtm/Skog/pull/1925) verified merged at `c72022cd5ae950c09e41e6a0c57f506b2fa3e6dc`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50555716287), customer UI 50555716267 and snapshot storage 50555716361 succeeded. Public [FTP information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) rechecked via indexed documentation: newer tree-height product and FTPS access described, but no confirmed port, explicit/implicit TLS mode, EPSV support, initial directory or exact product directory; no credentials copied. Public access description is not observed entitlement or actual service evidence. Do not guess or probe alternate ports/modes.

New `scripts/sentinel_reference_laser_ftps_control_candidate.py` and tests model a finite artificial explicit-TLS/EPSV control/data sequence: nine command labels AUTH TLS, USER/PASS fixture-only, PBSZ 0, PROT P, TYPE I, EPSV, MLSD without argument, QUIT. Exact order/replies, certificate/hostname and TLS 1.2/1.3 fixture verdicts on both connections, same-peer fixture, integer EPSV port, bounded simulated elapsed time 10s, prior 64 KiB/256-row limits and clean closure required before projecting to existing initial-directory discovery. All input is artificial, no actual connection or socket/SSL/FTP library, actual port selection, credentials/secret entry, control parser, real certificate validation, execution/approval/custody or path accepted. No downgrade/PASV fallback, CWD, RETR, repeat or second listing. Fixture verdicts do not establish actual transport safety. Any invalid or partial result suppresses aggregates and digest, CLI remains inert exit 2, all actual/authority flags false. Local isolated Python 3.12: 20 new + 39 previous focused cases passed (59 total); Linux floor 853 and Windows +20 expected 507 staged, pending.

Next: resolve documentary explicit/implicit mode and port or obtain provider guidance, review public account and scope/terms before actual discovery. Then implement and independently review a separate bounded real adapter (control response lengths/counts, EPSV parsing, same-peer TLS/data connection, secret capture and cleanup, absolute deadlines, exclusive durable one-shot approval and all pins); get fresh owner approval before any activation. No live transport yet; no guessing or fallback. Product directory, exact file, fresh capacity, sample and cloud approval remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Bounded FTPS control and listing stream reader

[#1929](https://github.com/dahlinrobert-lgtm/Skog/pull/1929) verified merged at `ca06620a5e66516c548578dfdabbf235e687b559`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50556458139), customer UI 50556458122 and snapshot storage 50556458140 succeeded. Reviewed [RFC 959 reply framing](https://www.ietf.org/ietf-ftp/rfc/rfc959.txt.pdf#page=36) and [RFC 2428 EPSV](https://datatracker.ietf.org/doc/html/rfc2428.html) as protocol documentation, not provider capability evidence. Public provider port/mode and product-specific directory remain unresolved; no alternate port or mode probed.

New `scripts/sentinel_reference_laser_ftps_control_reader.py` implements bounded ASCII CRLF reply framing, numeric-only status plus canonical pipe-delimited EPSV port, multiline same-code termination, fixed local reasons, never emits raw control response. Conservative subset: 512 bytes/line, 32 lines, 8 KiB/reply, 64 KiB/session, 11 replies, 64 reads/reply, port 1024–65535; rejects nested/ambiguous replies, other EPSV delimiters, coalesced trailing replies and non-ASCII. Some valid FTP server variants may stop; no silent fallback. One data stream read after 125/150, max 64 KiB and 64 reads; no replay, shared absolute monotonic 10-second budget, per-read remaining timeout, fail-closed latch. Stream reader accepts supplied recv/settimeout objects only; it creates no socket, sends no commands, receives no credentials, does not verify TLS or addresses, close streams, attest EOF/226 or authenticate the provider. Data bytes remain private intermediate input pending completion/cleanup and existing MLSD parser. Timeouts rely on supplied stream; outer hard process deadline/cleanup remains a requirement. CLI always inert exit 2.

Local isolated Python 3.12: 32 new + 59 previous focused tests passed (91); only fake streams/clocks exercised, no socket or real runtime/TLS test. CI Linux floor 885 and Windows +32 expected 539 staged, pending. Next: resolve provider mode/port/scope and review fixed peer/TLS adapter with strict command send, credential handling and cleanup; integrate bounded reader, final 226/QUIT and exact MLSD census with separate owner approval/custody and hard supervisor deadline before any activation. No source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Staged TLS connected-stream peer boundary

[#1931](https://github.com/dahlinrobert-lgtm/Skog/pull/1931) verified merged at `121b079bed7fb44cec4967fd47634e7dbb94c610`; Sentinel synthetic contract, customer UI and snapshot storage workflows completed successfully. Indexed [provider FTP documentation](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) confirms the documented FTPS hostname, not a port, TLS mode, EPSV support, actual entitlement or product-directory name. No provider credentials reproduced. Reviewed [Python 3.12 SSL documentation](https://docs.python.org/3.12/library/ssl.html) for the connected-stream wrapper.

New `scripts/sentinel_reference_laser_ftps_tls_peer.py` stages an explicit-TLS boundary on supplied already-connected streams only: control upgrade after numeric 234, fixed documented hostname, client SSLContext with default CA verification, hostname verification (no common-name fallback), TLS 1.2/1.3, rejects SSL trust/key-log environment overrides, explicit handshake with remaining shared reader deadline, numeric peer consistency and one EPSV-bound data stream after 125/150. Rejects ragged TLS EOF rather than interpreting it as ordinary EOF; closes both data handles before returning private intermediate bytes. Failure latches and attempts cleanup of all owned handles; cleanup errors block. No socket creation, DNS, connect, command sending, credential handling, actual trust-store read, real TLS or provider contact in tests. No success/authentication or listing verdict, final 226/QUIT enforcement, session reuse validation or full sequencing yet; caller must not treat intermediate bytes as evidence. CLI inert exit 2. Local isolated Python 3.12: 24 new + 91 previous focused tests passed (115); fake contexts/streams/clocks only, no real handshake. CI Linux floor 909 and Windows +24 expected 563 staged, pending.

Next: implement fixed command-send and strict end-to-end control sequencing integrated with the bounded reader and TLS boundary, test final 226/221 and MLSD projection with cleanup and hard supervisor deadline; review native TLS runtime/trust policy and data-session reuse compatibility separately. Documentary mode/port/scope/terms unresolved: no guessing, fallback or probe. Secret capture, durable one-shot approval/pins and separate fresh owner authorization required before any actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Fixed-command connected-stream synthetic FTPS composition

[#1934](https://github.com/dahlinrobert-lgtm/Skog/pull/1934) verified merged at `16832e68ca74c40e9a88e56b7b7364e625458135`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50557935744), customer UI 50557935719 and snapshot storage 50557935723 succeeded. No new provider documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_connected_rehearsal.py` composes the prior bounded reader, TLS peer boundary and restricted MLSD parser using exact in-memory FixtureStream objects and an internal fake context only. A small context-factory seam in TLSBoundary preserves the existing native default; the fixture subclass overrides it, never reading trust roots. Exact nine-command sendall sequence (AUTH TLS, USER/PASS hardcoded artificial fixture strings, PBSZ 0, PROT P, TYPE I, EPSV, MLSD no argument, QUIT), one send invocation per command with remaining shared deadline and no resend after ambiguous failures. Require 220 greeting, exact phase replies, control TLS upgrade before artificial credentials, numeric EPSV matching data peer before MLSD, 125/150, protected data EOF and close, 226, 221, control cleanup and remaining deadline before aggregate/digest projection. Failure suppresses synthetic census/digest, emits fixed reason and attempt count only. Fixture input is already supplied; no data connect or timing of actual data connect proven, no native TLS/real certificate, no real credentials or paths accepted, no real network, no commands sent to service, no hard process supervisor, no actual listing verdict; CLI inert exit 2. Conservative exact reply subset; no fallback or second listing. Local isolated Python 3.12: 32 new + 115 previous focused tests passed (147); CI Linux floor 941 and Windows +32 expected 595 staged, pending.

Next: implement an isolated spawned synthetic supervisor with hard wall-clock timeout, bounded safe receipt, cleanup on child termination, and no authority/activation; review real TLS runtime/trust, actual data connection timing and session reuse separately. Provider mode/port/scope/terms unresolved; no guesses/probes. Real secret capture, durable one-shot custody/pins and fresh owner authorization required before an actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Spawned fixed-fixture FTPS supervisor

[#1936](https://github.com/dahlinrobert-lgtm/Skog/pull/1936) verified merged at `79a7f1c55f60c6d1a15873c5d7fb473f427a0a68`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50558580110), customer UI 50558580066 and snapshot storage 50558580242 succeeded. No new provider documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_supervisor_rehearsal.py` starts one spawn-context daemon worker with a fixed synthetic scenario only, no arbitrary target, secret, path or real stream. Calls the #1936 composition on a fixed artificial payload; parent monitors an independent monotonic wall-clock budget (max 10s), bounded join, terminate then kill escalation with 0.5s grace each, checks actual exit and releases process handle. Receipt is at most 4096 bytes in lock-free fixed shared memory, not child-output pickle/pipe/queue; parent reads only after normal child exit within deadline and compares exact canonical bytes to independently specified fixture totals/expected digest and false authority flags. No aggregate/digest if child hangs even after publishing a valid receipt, crashes, returns malformed/oversize/altered result or cleanup unverified. Only artificial hang markers after observed exit; no raw output. CLI inert exit 2. Reviewed [Python 3.12 multiprocessing](https://docs.python.org/3.12/library/multiprocessing.html). OS process creation/termination cannot be guaranteed to complete on an unhealthy OS; no hard real-world descendant-tree or OS resource containment claimed, forced kill does not prove child finally blocks ran. Worker has no descendants or actual connections by design. No native TLS, credentials, actual service calls or production/storage changes.

Local isolated Python 3.12 Linux: 18 new + 147 previous focused tests passed (165), including actual spawned timeout in send and after receipt with observed fixture markers, normal exit, crash before/after receipt, receipt corruption, mocked cleanup failure and kill escalation; no surviving worker observed in the checked cases. CI Linux floor 959 and Windows +18 expected 613 staged, pending; Windows behavior not locally verified. Next: review offline native TLS runtime/trust-store policy and test with locally generated certificates in a separate synthetic no-provider rehearsal (including data TLS session reuse feasibility and actual connection timing design); then review documentation for provider mode/port/scope/terms, no guesses/probes. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before any actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native TLS in-memory rehearsal and ephemeral test PKI

[#1937](https://github.com/dahlinrobert-lgtm/Skog/pull/1937) verified merged at `820d48ce37d215d6efbdc6e09770191a17065318`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50613378309), customer UI 50613378299 and snapshot storage 50613378255 succeeded. No new provider documentary or live observation.

Refactored `scripts/sentinel_reference_laser_ftps_tls_peer.py` to share native client policy setup independently of explicit system-trust loading; default live-candidate behavior still loads system trust when explicitly invoked, checks policy before/after, TLS 1.2/1.3, CERT_REQUIRED, hostname verification, no CN fallback, no key log and existing trust environment override rejection. New `tests/test_sentinel_reference_laser_ftps_native_tls_rehearsal.py` uses locally generated two-day artificial CA and leaf certificates for .invalid names in a temporary directory, local OpenSSL CLI with fixed arguments/no shell and per-call timeout, cleaned at test class exit; no keys/certs committed, no system trust installation. Native Python SSLObject/MemoryBIO bounded pump, no sockets/DNS, test guards reject socket creation/resolution; real TLS 1.2/1.3 encryption and verification, SAN mismatch with matching CN, CN-only, unknown CA, wrong EKU, tampered ciphertext, abrupt EOF, clean TLS close, control/data fixture payloads and shared-context session resumption for both versions (TLS 1.3 after processing ticket); cross-context reuse rejected and fresh context not resumed. Actual current TLSBoundary still creates separate contexts and does not implement session reuse; this demonstrates only same-context feasibility in memory, not provider requirements nor native SSLSocket/EPSV timing. Reviewed [Python 3.12 SSLObject/MemoryBIO](https://docs.python.org/3.12/library/ssl.html).

Initial local exact-empty-store assertion failed: managed Python runtime preloads one distrust CA record. Preserved that runtime safeguard, no trust-store bypass; changed test to verify policy factory does not call default trust loading, fixture CA not in baseline and exactly one artificial CA added, untrusted fixture rejected. Local isolated Python 3.12 Linux/OpenSSL: 18 new + 165 previous focused cases passed (183), including actual TLS 1.2 and 1.3 resumption. Runtime baseline is not an attestation of Windows/owner trust; CI Linux floor 977 and Windows +18 expected 631 staged, pending. OpenSSL CLI availability required, missing generator fails rather than silently skipping; Windows Git OpenSSL fallback staged, not locally tested. No actual provider TLS or socket calls, no credentials, original data or archive/storage changes, CLI still inert. Temporary fixture files and local OpenSSL subprocesses are test artifacts only.

Next: design and rehearse native connected control/data transport on isolated artificial local endpoints with verified EPSV connection timing, same-context session reuse policy (no provider assumptions), strict bounded closure and spawned supervisor; separately pin documentary provider explicit/implicit mode, port, scope and terms before any real connection. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before actual directory listing; no guesses/probes. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native TLS explicit-FTPS loopback fixture

[#1940](https://github.com/dahlinrobert-lgtm/Skog/pull/1940) verified merged at `d3ce2dccb2293e245bab16e2c9919cbe2a11ff8d`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615100094), customer UI 50615100101 and snapshot storage 50615100126 succeeded after conflict resolution. No new provider documentary or live observation.

New `tests/test_sentinel_reference_laser_ftps_loopback_rehearsal.py` is a test-only fixed artificial server/client with actual native SSLSocket control/data transport, using #1940 ephemeral .invalid PKI, prior native policy factory, bounded ControlReader, numeric peer helper, fixed nine-command sequence and restricted MLSD parser. Listeners exclusively bind ephemeral numeric 127.0.0.1, guards block non-loopback bind/connect and DNS; no arbitrary endpoint, external network, provider credentials or real files. Explicit AUTH TLS 234, fixture USER/PASS, PBSZ/PROT/TYPE, EPSV listener created after EPSV request, advertised port must equal fixture-owned listener, data TCP connect/accept before MLSD, 150 before protected data handshake; same client/server contexts and session verified reused on both sides for TLS 1.2 and 1.3. Require protected EOF and bilateral TLS unwrap/close on data, 226, QUIT/221 and bilateral TLS unwrap/close on control. One shared 5s monotonic socket deadline, bounded thread join with 0.5s cleanup grace, only project aggregate after both endpoints finish, no raw result/digest or authority on failure. Failure cases include rejected greeting/auth/MLSD/QUIT, invalid or different EPSV port (no data connection), absent resumption, ragged data/control EOF, oversized data, failed transfer, invalid listing and stalled greeting. Actual local sockets were used only in the test fixture; no real source calls. This is separate from the existing TLSBoundary and spawned synthetic supervisor: no change to production candidate, no integration into owner activation, no provider port/mode assumptions, no general network isolation or hard process-tree containment claimed.

Local isolated Python 3.12 Linux: 16 new + 183 previous focused tests passed (199), including actual loopback TLS 1.2/1.3, both-end resumption and observed server-thread exit; CI Linux floor 993 and Windows +16 expected 647 staged, pending. OpenSSL temporary certificate generation and Windows Git fallback inherited from #1940. Windows behavior not locally verified. Next: compose a fixed loopback worker with independent spawned supervisor, bounded receipt and hard timeout on artificial stalls, establish socket/handle cleanup evidence; review native real-candidate adapter design and documentary provider mode/port/scope/terms separately without guessing/probing. Real secret capture, durable one-shot custody/pins and separate fresh owner authorization required before actual directory listing; product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, archive/storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Spawned native FTPS loopback supervision

[#1944](https://github.com/dahlinrobert-lgtm/Skog/pull/1944) verified merged at `cd4e7026a77a65ae43febb691d79a5a8e0b2edcc`; [Sentinel CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50615997761), customer UI 50615997766 and snapshot storage 50615997736 succeeded. No new provider documentary or live observation.

New `tests/test_sentinel_reference_laser_ftps_supervised_loopback.py` composes #1944 native local SSLSocket fixture with #1937 fixed shared-memory receipt and terminate/kill escalation. Parent owns and generates only artificial temporary PKI before spawn (outside worker deadline, no child OpenSSL generation/descendants). Fixed scenario/version and bounded 10s maximum worker budget, local-only numeric 127.0.0.1 bind/connect and DNS guards inside worker. Parent observes actual native control TLS marker, resumed data TLS marker or valid-receipt marker before forced stall; 3s actual timeout tests for each, no acceptance after timeout/crash even with valid receipt. Child result is compared to exact independently specified canonical fixture receipt within 4096-byte shared buffer, only after normal worker exit; no unpickling/parsing child output. Parent checks process exit and handle release, then makes one bounded TCP-only refusal probe per observed ephemeral local listener (no data sent, no retry); valid completion requires two closed listener observations and matching TLS stage before census. Probe failure, malformed/oversize/missing/tampered receipt, negative transfer, wrong EPSV port or absent TLS reuse fail closed. Refusal and active-child census are bounded observations, not proof of all OS handles or general egress/descendant-tree containment; forced termination need not execute child finally. No arbitrary endpoint, credentials, real provider requests or production code/activation changes. Test-only worker, no hard guarantee against unhealthy OS startup/termination.

Local isolated Python 3.12 Linux: 17 new + 199 previous focused tests passed (216), including actual TLS 1.2/1.3 normal completion, established control/data stalls, valid-receipt stall/crash, loopback listener refusal and no surviving worker observed in checked cases. CI Linux floor 1010 and Windows +17 expected 664 staged, pending; Windows behavior not locally verified. Next: consolidate documentary provider mode/port/scope/terms and exact native candidate architecture; identify remaining owner Windows trust, session reuse/cleanup and credential capture requirements before a distinct inert owner candidate. No guesses/probes. Durable one-shot custody/pins and separate fresh owner authorization required for actual initial-directory listing. Product-directory listing, file sample, fresh local capacity and cloud archive remain held. No actual source requests, login/listing, original read, raster, archive/storage/installation/model/publication or provider contact. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


### 2026-12-20 – #1954 Windows CI correction (run 80)

[Sentinel run 80](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50627955017) Linux synthetic job succeeded, Windows job failed in the new supervised-loopback step: 12/17 cases had confirmed child exit and released process handle, correct fixture markers, but no accepted listener refusal. Old probe used a single 0.3s wait; actual Winsock return codes were not logged, so short wait is a plausible cause, not a confirmed error-code diagnosis. Correction: single bounded 3.0s wait per observed loopback listener (maximum two, no retry), explicit ECONNREFUSED/WSAECONNREFUSED (10061) only, status/errno diagnostic without endpoint or exception text. Timeout, would-block, successful connection, access error and exception still fail closed. Worker deadline, strict receipt, closure and handle checks unchanged; cleanup wait bounded separately and no late success allowed. Three regression tests cover POSIX and Winsock refusal, timeout/would-block/other codes, exception and one-attempt behavior; 20 new-module tests plus 199 prior focused tests passed locally (219). Linux floor 1013, Windows expected 667, rerun pending. [Python socket](https://docs.python.org/3.12/library/socket.html) and [Winsock error codes](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2) distinguish refusal from timeout. No actual provider requests, production changes, authority or safety relaxation.


## 2026-12-20 – FTPS documentary profile boundary and remaining activation prerequisites

[#1954](https://github.com/dahlinrobert-lgtm/Skog/pull/1954) verified merged at `0c72e1ee0d43d44438af43a8c701573be55edc78`. Corrected [Sentinel run 81](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50630098613), snapshot storage 50630098584 and customer UI 50630098653 all completed successfully. This confirms hosted synthetic Windows/Linux CI, not provider or owner-machine behavior.

Public documentary index reviewed 2026-12-20: [provider FTP page](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) (page updated 2026-11-10) identifies host ftpsks.skogsstyrelsen.se, FTPS address and download availability for newer tree-height raster from laserdata skog (2018 onward); legacy NH 2009–2016 has separate geodatasamverkan access. [Open data](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/oppna-data/) and [REST information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/rest/) support newer product open-data classification; exact package terms, account directory exposure and project use remain unverified. No explicit provider port or explicit-vs-implicit connection mode found in reviewed indexed pages. Scheme, client recommendation and customary ports do not independently establish a server configuration. No credentials copied, no provider service connection, port guess/probe or communication. A separately documented [Atom tree-height download catalogue](https://geodpags.skogsstyrelsen.se/geodataport/feeds/atom-visare.html?url=Tradhojd_omdrev2.xml) is an alternative documentary lead only, not a verified acquisition route or authority.

New `scripts/sentinel_reference_laser_ftps_documentary_gate.py` / `tests/test_sentinel_reference_laser_ftps_documentary_gate.py`: immutable-in-use offline report of documentary gaps, pure synthetic exact-field review and evidence-byte digest binding, fixed artificial .invalid host, explicit direct-fixture provenance per field; reject defaults/inference, unknown mode/port, legacy/broad scope, unreviewed terms, expanded operations, extra credential/approval fields and mismatched native candidate profile. Implicit TLS remains unsupported by the explicit-mode native rehearsal, even if a fixture documents it. One initial login directory MLSD only; zero CWD, RETR or retries. Even consistent artificial review remains blocked; digest binds supplied bytes, not truth/interpretation/authenticity of documents. No real endpoint dispatch or owner activation is implemented; CLI inert even with arguments. Local Python 3.12 isolated Linux: 17 new tests and 219 prior FTPS focused tests passed (236 total); Linux CI floor 1030 / Windows targeted +17 (684 expected) staged, not yet verified.

Next: (1) establish direct documentary mode and port, intended newer-product account scope and exact applicable terms; if unavailable keep HOLD and review existing public catalogue documentation (no live acquisition or automatic fallback). Do not use shared credentials until specifically approved. (2) In parallel stage inert native candidate architecture only: peer binding and bounded one control/data connection with fixed EPSV profile, production trust policy using verified TLS hostname/certificate and no fixture CA, same-context session reuse policy with no relaxation upon failure, supervised timeouts/cleanup, bounded receipts. Different provider mode would require separate rehearsal. Native test PKI is not production trust. (3) Resolve local Windows masked credential feasibility separately; no real secret input, storage or export, no environment/CLI secret fallback. Pin exact bundle and durable fresh one-shot custody only after review; no earlier consent/marker reused. (4) Fresh explicit owner approval for one initial-directory listing after all prerequisites, never download or automatically descend; separate directory evidence, small pilot selection, fresh exact local/cloud capacity and later separately approved transfer. No raster, original file, archive, OneDrive/Azure change, evaluation or publication. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert native connected-stream FTPS candidate

[#1964](https://github.com/dahlinrobert-lgtm/Skog/pull/1964) verified merged at `055e8323b144816242520988b977fa3e5729e1a1`; [Sentinel run 82](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486897), [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486782) and [snapshot storage](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50634486922) completed successfully. Provider mode/port, account scope, exact package terms and actual rights remain HOLD; no new external documentary or live observation.

New `scripts/sentinel_reference_laser_ftps_native_candidate.py` extracts a reusable native-client boundary from the prior test-only loopback sequence, without changing historical synthetic modules/fixtures or implementing a live adapter. Only exact already connected native IPv4 TCP loopback sockets, independently supplied artificial listener port, fixed fixture TLS hostname and fixed synthetic user/password command literals. No socket creation/connect/DNS, actual endpoint, selectable commands, real credential parameter, trust-root loading or owner activation. Context must use native client policy (certificate/hostname verification, no CN fallback/keylog/SSL override environment, TLS 1.2/1.3); supplied fixture CA context is not evidence of production trust source. First seven fixed commands deliver one bounded EPSV fixture port only; no data custody before that phase. Data must match independently known fixture port and control loopback peer, distinct from control port, same native context/control session and TLS version, resumed handshake mandatory with no downgrade or retry. Exactly one initial-directory MLSD, strict prior reader budgets, positive 226/221, native TLS close_notify exchange on both channels, observed adopted descriptor closure and terminal deadline before digest/aggregate only; failure latches closed and exposes no raw data or exception text. Invalid phase/type does not accept a new socket; caller retains custody. No hard process deadline or proof of general containment from this class; fixture server and test harness supply listener ownership and separate cleanup checks. Even successful artificial receipt is blocked, never authority.

New `tests/test_sentinel_reference_laser_ftps_native_candidate.py`: 24 tests on ephemeral artificial TLS PKI and numeric loopback only (TLS 1.2/1.3, both-end session reuse normal and missing reuse rejection, untrusted certificate, EPSV mismatch, independent port binding, incorrect control port, malformed/oversize listing, negative transfer/QUIT, ragged close, stall, context/timeout/phase rejection and inert CLI). Local Python 3.12 isolated Linux: 24 new +236 previous FTPS focused tests passed (260 total); Linux CI floor 1054 / Windows targeted +24 (708 expected) staged, not yet verified.

Next: compose this exact native connected candidate (not only the older test client) with the fixed spawned supervisor, bounded receipt and hard timeout; observe native control/data stall cleanup, client/server listener closure, late/forged receipt rejection and no surviving worker. Then review separate inert production connection/trust policy and documentary mode/port/account scope/package terms; if unavailable maintain HOLD, no guessed endpoint/port/mode, automatic fallback or production trust overrides. Resolve real Windows masked credential feasibility separately; no real secret input/storage/export or environment/CLI fallback. Fresh owner approval, pinned exact bundle and durable one-shot custody required before any actual initial-directory listing. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfer/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Native connected-stream candidate under spawned fixture supervisor

[#1967](https://github.com/dahlinrobert-lgtm/Skog/pull/1967) verified merged at `199ad3cff5a62dc6801c54f114d52b8e04f01c88`. Corrected [Sentinel run 85](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743509), [Snapshot run 2056](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743538), [Windows benchmark run 2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743633) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743514) all completed successfully. No new provider documentary or live observation.

Extended `tests/test_sentinel_reference_laser_ftps_supervised_loopback.py` in place. Exactly two fixed synthetic client variants (legacy test client and actual #1967 NativeFixtureSession), never arbitrary worker target, provider endpoint or real credentials. Parent-owned ephemeral PKI; worker numeric IPv4 loopback only, DNS guard, one independent control/data listener pair; independently observed ephemeral data port compared before connect. Native candidate owns already-connected raw sockets and returns its original complete blocked receipt (exact digest, census, nine attempts, resumed session, verified adopted handle closure and all authority fields false), not a lossy normalization. Separate expected canonical receipt includes fixture server completion/thread exit, both-end reuse, exact nine-command sequence and raw descriptor closure; parent checks exact bytes after normal child exit and deadline, no deserializing child object. Marker follows actual native _wrap return for verified control TLS or resumed data TLS; artificial stalls after those markers or complete receipt exercise external deadline/terminate/kill. Late/crash, failed transfer, wrong EPSV port, missing data reuse, authority tampering, oversize/missing receipt and failed listener refusal all held. Strengthened both clients' missing/oversize/tampered controls: require exact valid artificial receipt before injecting fault and separate marker 4; no vacuous failure. Parent observes worker exit, released process handle, bounded explicit refusal per recorded ephemeral listener; no surviving worker observed in tests, not general OS process-tree containment or proof of all handles. No native production code or existing transport rules relaxed; synthetic credentials and certificate fixtures only.

Local isolated Python 3.12 Linux: entire 260-test FTPS suite passed (47.983s); existing 20 named supervisor tests retained, 12 existing worker scenario tests and one cleanup-failure test each run both variants (13 additional native subcases, not 13 extra top-level identities). Existing invalid selector test additionally rejects non-fixture client before spawn. Ordinary Sentinel workflow bytes, benchmark pin/profile and 38 commands/708 reported Windows pass identities unchanged; new work intentionally extends existing cases without changing discovery counts or dropping legacy cases, preventing cross-PR workflow-pin drift. Historical benchmark advisory durations not measurements of this expanded workload and top-level identity parity does not measure new subcases. Hosted Linux/Windows regression and actual duration pending. No new workflow or triggers.

Next: review separate inert production connection/trust boundary with explicitly supplied documented mode/port, direct verified account scope/exact terms, strict fixed endpoint and no fixture CA, bounded resolution/peer binding and no fallback. If documentary gaps remain, keep HOLD and review existing public catalogue documentation only; no guessed port/mode, provider probes or automatic alternative. Work on masked Windows credential feasibility only with synthetic local test evidence; no real secret input/storage/export or environment/CLI fallback until separate explicit consent. Exact reviewed native bundle, durable one-shot custody and separate fresh owner authorization before any actual initial-directory listing. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfers/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert documentary-to-connection and trust-policy rehearsal

[#1974](https://github.com/dahlinrobert-lgtm/Skog/pull/1974) verified merged at `4818333ae8d872aebb6a3212ad8abce25268a403`. [Sentinel run 87](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700976), [Snapshot run 2060](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700986) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50640700968) all completed successfully. No new provider documentary or live observation; provider documentary mode, port, account scope, exact package terms and actual rights remain HOLD.

Extended existing pure offline `scripts/sentinel_reference_laser_ftps_documentary_gate.py` with separate `connection_policy_status` / `rehearse_connection_policy`. Prior documentary binding is prerequisite; artificial evidence digest/field/provenance checks unchanged. Read-only synthetic policy contract requires system-default-only trust source, verified certificate and hostname, no CN fallback, custom/fixture CA, certificate override, keylog, proxy or environment override, TLS 1.2/1.3, one proposed resolution/control/data attempt and no fallback. Exactly one canonical artificial IPv4 documentation-range A answer of fixed .invalid fixture host; no multiple/duplicate answers, real/public/private/loopback/IPv6 address, ambiguous or noncanonical address, selection/retry. These are fixture addresses only, not a production address allowlist. Control observation bound to exact documented fixture port/address, data to same address and independently supplied distinct numeric EPSV observation, same artificial context ID and TLS version, resumed data session required; exact field types, fixed certificate/hostname verdicts, no extra authority or credential fields. Conservative artificial timing budgets (2s resolution, 2s maximum resolution-to-control observation age, 10s total; ordered observations) are not measured provider limits or approved production settings. No resolver, socket creation, context factory, system trust loading, certificate reads, credential access, caller-provided executable or production activation. Observations supplied by tests attest no real DNS/peer/TLS/trust; symbolic context ID and certificate verdict are not cryptographic proof. Even positive synthetic policy remains blocked with all actual verification and authorization flags false, no endpoint output.

Extended 17 existing named documentary tests with synthetic policy subcases for exact documentary prerequisites, both TLS versions, IP/answer/peer/port/context/reuse and timing failures, each trust relaxation, malformed data and authority/credential additions. Positive offline tests guard socket creation, connection, DNS and TLS context construction; read-only policy mutation rejected. Local isolated Python 3.12 Linux full FTPS suite 260/260 passed (46.901s). Existing names/counts, ordinary Sentinel workflow and benchmark pins unchanged; no CI trigger or route change. Hosted regression pending. Test evidence is synthetic policy consistency, not a production connection/trust implementation. Previous runtime weights advisory only.

Next: make a separately inert production trust/bootstrap design for Windows with native system trust provenance, verify the intended certificate-loading and environment behavior locally only in a synthetic or explicitly authorized read-only rehearsal; no trust store modification or real trust loading from this module. Separately verify exact provider documentary mode/port, intended account scope and exact applicable terms; if not established HOLD, no guessed configuration, live DNS/port probe, automatic alternative or fallback. Then stage bounded fixed-endpoint resolver/connection candidate only after scope review, and independently resolve masked Windows credential feasibility, exact pins/durable one-shot custody and fresh owner authorization before any actual initial-directory listing. No real secret input/storage/export or CLI/environment fallback. Product-directory listing, sample selection, fresh exact local/cloud capacity, transfers/archive, original file, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert Windows trust/bootstrap boundary

[#1976](https://github.com/dahlinrobert-lgtm/Skog/pull/1976) verified merged at `43c9125993eb71a6ed03fe7109c338921684eff9`; [Sentinel run 90](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642001085) (including Windows parallel shards and combined result), [Snapshot run 2064](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642001138) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50642001016) all success. No provider documentary or live observation added.

Extended the existing inert documentary module with separate `windows_bootstrap_status` / `rehearse_windows_bootstrap`. Before any hypothetical connection, require exact documentary and existing fixture trust policy; fixed synthetic Windows platform, closed case-insensitive fixture environment-name set (no values, no duplicates or override names), isolated interpreter and executable/crypto configuration/module provenance assertions, environment fixed before crypto import. Exact symbolic empty client context requires CERT_REQUIRED, hostname verification, no CN fallback, TLS1.2–1.3, no keylog and zero x509/CA/CRL counts. Explicitly require fictional native Windows chain policy provenance for roots/intermediates, distrust, server-auth usage and revocation policy, complete enumeration, no warnings/errors, no custom CA/OpenSSL default paths or network retrieval/automatic root acquisition. Importing ROOT/CA alone is not proof of Windows chain trust. Order is environment → empty context → fictional chain policy review → close without connecting. Actual environment values, process isolation, store/chain provenance and configuration are not established by these symbolic observations. All actual flags and authorization remain false; no host API, real trust store, TLS context, secret, credential or endpoint input/output in the new module. The fixture name allowlist and context ID are not approved production policy.

Important exploratory local finding: a bare native Python 3.12.16 Linux SSLContext(PROTOCOL_TLS_CLIENT) had one x509/CA in its store counts even without explicit load calls (zero CRLs). Its zero-count assertion correctly failed. No certificate bytes, identities or store paths were enumerated; no explicit trust load, provider connection or store modification. The exploratory context probe is NOT in the retained test suite and does not establish Windows behavior or source of the preloaded CA. Do not treat constructor choice or absence of loading calls as proof of clean initialization. Retained pure negative tests now explicitly reject observed-style nonzero counts, independent of other policy fields, and require pre-import environment and crypto provenance. No real trust loading from the new gate; separately authorize and isolate a real Windows read-only investigation later if needed.

Local Linux Python 3.12.16: documentary 17/17 and broad FTPS discovery 293/293 (48.932s), 14 existing modules. Earlier 260 reported count used a different test scope; this is actual discovery count, not 33 newly added tests. Existing 17 documentary identities extended with positive and negative subcases (case aliases, missing/extra/conflicting environment names, trust/process/context mismatches, nonzero counts, stage order, documentary prerequisite, immutable contracts, forbidden call guards); no named identities, ordinary workflow or Windows benchmark pin changed. Hosted Linux/Windows regression pending. Scope: synthetic model only; actual Windows trust loader/native chain engine, revocation behavior, verified pre-import environment and system store provenance remain HOLD.

Next: design bounded, explicit Windows native chain trust provenance/read-only rehearsal (including preloaded-CA origin, disallowed store, usage, revocation and no automatic network acquisition); separate owner approval before any actual trust-store inventory or private Windows execution. In parallel establish provider documentary mode/port, exact account scope and terms; no inferred defaults, DNS or connection. Masked credential feasibility, reviewed exact bundle, durable one-shot custody and separate fresh approval remain required before any real initial-directory listing. Product-directory listing, sample selection, capacity, transfers/archive, original files, raster, evaluation and publication remain held. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert bounded Windows logical trust-store census

[#1981](https://github.com/dahlinrobert-lgtm/Skog/pull/1981) verified merged at `5dfacfd1248274a4bec4783320f712c67a422292`; conflict-resolved head `afc214719ade61f721608eb489b55e0e38d97ccf`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644255212), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644255292) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50644255199) all success. No new provider documentary or live observation.

New separate inert logical-store census plan and validator in the existing documentary module: fixed ordered six synthetic views (CURRENT_USER and LOCAL_MACHINE × ROOT, CA, Disallowed), exact symbolic system provider, existing/read-only opens, one attempt, certificate enumeration and checked close. Each fictional row requires count 0–4096, count+1 enumeration calls including terminal CRYPT_E_NOT_FOUND, count consumed contexts, exactly one successful open and checked close; reject partial/unknown/duplicate/reordered/extra rows, wrong types and out-of-budget times. Ordered nonoverlapping rows at most 1s each, overall 6s, separate fictional supervisor deadline/exit/handle release and network isolation, zero network/chain/write/export observations. Conservative fixture limits only; not observed Windows capability or approved runtime settings. No returned counts/identities/paths, Windows API binding, process execution, environment access, certificate DER, credential or authority. All actual verification, custody, execution and authorization flags false even for complete artificial observations. A logical collection may overlap physical sources; no sum, uniqueness or physical-origin inference. Trust/CTL, CRLs, archived certs, MY/private keys, physical store enumeration and actual chain building explicitly outside this probe. Synthetic census completion does not prove bootstrap, chain trust, revocation or source of the previously observed preloaded CA.

Documentary design basis reviewed 2026-12-20: [Microsoft CertOpenStore](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certopenstore) (require existing and read-only flags), [CertEnumCertificatesInStore](https://learn.microsoft.com/en-us/windows/desktop/api/Wincrypt/nf-wincrypt-certenumcertificatesinstore) (previous context consumed even on error; distinguish normal terminal from failure), [CertCloseStore](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certclosestore) (checked release), [system store locations](https://learn.microsoft.com/en-us/windows/win32/seccrypto/system-store-locations) and [physical enumeration](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certenumphysicalstore) (logical vs physical source). Later chain-engine design must independently check [CertGetCertificateChain](https://learn.microsoft.com/en-us/windows/desktop/api/wincrypt/nf-wincrypt-certgetcertificatechain) cache-only URL retrieval/revocation, disable root auto-update and treat missing cache/unknown revocation as HOLD; no chain call in this census. Read-only open does not prove absence of network side effects from collection providers; no actual native inventory until executable provenance and independent no-egress/isolation preflight and deadline/cleanup are confirmed on owner-approved host. Do not silently use external store types, fallback, root acquisition or trust loading.

Local Linux Python 3.12.16: documentary 17/17 and broad FTPS discovery 293/293 (50.075s). Existing names/counts preserved, new positive (empty/max counts), negative shape/order/terminal/cleanup/deadline/side-effect/range/provenance-scope subcases in existing documentary identities. Ordinary workflow and benchmark pins unchanged; hosted CI pending. No new native calls; logical store source and Windows behavior not verified.

Next: stage a bounded native-call interface and fake Windows API return/last-error/context-consumption/cleanup rehearsal with exact fixed arguments and external deadline; separately design physical provenance evidence (do not export private trust metadata) and establish actual Windows isolation/crypto pre-import provenance. Fresh owner approval for one narrow read-only census only after those checks, no actual trust-store reads or PowerShell now. Provider exact mode/port/scope/terms, private masked credential feasibility, reviewed pin/custody and fresh listing approval remain independent HOLD. No directory listing, download, raster, archive or publication. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Fixed fake Windows census API ownership and external stall rehearsal

[#1987](https://github.com/dahlinrobert-lgtm/Skog/pull/1987) verified merged at `dac6ef5428817a6b655b68006d6c77582cb8d2c3`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50645122877), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50645122859) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50645122876) all success. No provider documentary or live observation added.

Extended existing inert documentary module with fixed in-memory fake API and runner. Exact six ordered logical views, fixed symbolic system-provider/existing/read-only flags and checked close; fake handles and contexts are opaque object identities. Actual loop calls fake open/enumerate/free/close, with independent fake counters and #1987 receipt-shape validation. Previous context consumed by enum even when returning null/error (per previously retained Microsoft CertEnumCertificatesInStore documentation); non-null return ignores stale last-error, null accepts only CRYPT_E_NOT_FOUND. Exact cap requires terminal extra call, overflow/deadline releases still-owned context once, checked close attempted once even after failed free, stops on first error and never retries/continues remaining rows. Cleanup error overrides completion and remains unverified. Synthetic row clock is a fixture, not a measured native deadline. Public result exposes only artificial aggregate call counters, not handle/context/identity/store contents. No ctypes/DLL, executable/callback/backend injection, certificate bytes, system reads, trust loader, network, credential or authority. Real Windows API/physical provenance/chain trust/actual external deadline flags remain false. Fictional supervisor fields used only for the existing receipt-shape rehearsal, not proof of actual isolation.

Independently specified cases in existing documentary tests: normal six stores (6 opens/27 enum/21 consumed/0 free/6 close), empty, exact 4096 cap per selected store, stale-success error, open denial, enum denial, unexpected end, overflow, symbolic deadline while context owned, failed free and failed close (11 scenarios). Invalid scenario/relaxed plan stops before fake open; socket/TLS/subprocess guards for in-memory rehearsal. Independently exercised real spawned test child that enters a fixed stall after synthetic context allocation (marker), bounded startup 8s, independent 0.1s stall-phase join, existing terminate/kill escalation, observed child exit and process handle closure. No successful receipt or graceful native handle-release claim after forced termination; no new native API or actual Windows process isolation. This is a separate test, not authority to execute the real census. Prior #1987 Microsoft documentation links remain the documentary design basis.

Local Linux Python 3.12.16: documentary 17/17 (0.346s), broad FTPS discovery 293/293 (48.410s), unchanged named test identities and ordinary workflow/benchmark pins. Hosted Windows/Linux regression pending. All provider, actual Windows store/physical provenance and acquisition holds remain unchanged.

Next: prepare a reviewable inert native Windows acquisition candidate with exact pinned runtime/ABI, physical-vs-logical provenance scope, independent pre-import executable/crypto configuration integrity and separate no-egress/deadline/custody preflight; before any actual trust-store observation require explicit owner approval for one bounded logical census on private Windows, no real cert bytes/identities/paths exported. No automatic root or revocation acquisition, chain call, private keys or modification. Physical provenance and chain trust/revocation remain separate from logical census. Provider documented mode/port/scope/terms, private masked credential feasibility, reviewed pin/custody and fresh listing approval remain independent HOLD. No directory listing, download, raster, archive or publication. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Inert Windows native census ABI candidate and fixed callback rehearsal

[#1990](https://github.com/dahlinrobert-lgtm/Skog/pull/1990) verified merged at `a040a78e6a81a178119e39b77e253c7c62731c1b`; conflict-resolved head `8d7aaff54f46d2463aaaa4b43d8549776e7159a6`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50648490313), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50648490276) and [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50648490360) success. Earlier Snapshot failure was GeoPackage workflow/pin mismatch; current main compatible nine-case suite passed locally before merge resolution. No provider documentary or live observation added.

New immutable candidate ABI specification: Windows x64, CPython 3.12.10 proposed from previously observed owner runtime, actual owner executable/version/hash not established. 64-bit pointer/HCRYPTPROV_LEGACY, DWORD and BOOL 32-bit, UTF-16 code units 16-bit. Fixed system-provider 10; CURRENT_USER=0x10000/LOCAL_MACHINE=0x20000 combined only with existing/read-only 0x4000/0x8000, checked close=2, terminal unsigned 0x80092004. Values reviewed against Microsoft's [wincrypt.h](https://github.com/microsoft/win32metadata/blob/main/generation/WinSDK/RecompiledIdlHeaders/um/wincrypt.h) blob `18050da51fde13b591c4400f3848446283ae7ba2` and [CertOpenStore](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certopenstore), [CertEnumCertificatesInStore](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certenumcertificatesinstore), [CertFreeCertificateContext](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certfreecertificatecontext), [CertCloseStore](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certclosestore), [error codes](https://learn.microsoft.com/en-us/windows/win32/com/com-error-codes-4). SDK version/headers on actual machine not verified. Native free documentation specifies success; fictional failed-free case deliberately represents wrapper/cleanup failure, not a claimed observed native return.

Same #1990 fixed traversal now exercised through actual ctypes callback trampolines, WINAPI on Windows when available, C callback ABI locally; explicitly typed pointers/DWORD/BOOL/ULONG_PTR, exact fixed allocated UTF-16LE names and zero unused args, handle/context tokens above 32-bit range never dereferenced, nonzero signed BOOL -1 success, explicit artificial unsigned DWORD/error slot. No OS GetLastError or real native call. All 11 previously independently verified scenarios repeated through ABI callback boundary, same verdict/counters, plan mutations rejected before execution, guards against dynamic DLL loading/network/TLS/subprocess during callback rehearsal. No callable/backend/endpoint/owner authority input. No WinDLL/CDLL loader invocation for Crypt32, no real cert/store/context/keys, no native activation route. Future System32-only module provenance and use_last_error requirements are declarative, not yet implemented or observed. Existing CLI remains blocked. Candidate actual runtime pin/ABI/last-error/DLL/authorization flags always false.

Local Linux Python 3.12.16: documentary 17/17 (0.440s), broad FTPS discovery 293/293 (47.351s), names and ordinary workflow/benchmark pins unchanged; hosted CI pending. Actual Windows calling convention, System32 binary source, runtime identity and network containment still HOLD; a Linux callback is not Windows system validation.

Next: prepare bounded local owner preflight only (verify executable/version/architecture/hash and selected crypto-module file provenance, no trust-store access, no DLL activation or network probe; scope to be reviewed before any run); then exact pin and separately approved no-egress/deadline/custody design for a single logical Windows census. Runtime version is proposal not a requirement to install or change Python. Use signed review and fresh owner consent before actual certificate access; no data exported except explicitly reviewed minimal sanitized feasibility evidence. Physical provenance, native system trust/chain/usage/revocation remain distinct holds; no actual chain calls, automatic root acquisition, private keys or modifications. Provider documented mode/port/scope/terms, private masked credential feasibility, reviewed pin/custody and fresh listing approval remain independent HOLD. No directory listing, download, raster, archive or publication. Independent labels 0/0; 5+5, 2022–2025, 60/360 and previous holds unchanged.


## 2026-12-20 – Prepared bounded private Windows file preflight, owner execution held

[#1995](https://github.com/dahlinrobert-lgtm/Skog/pull/1995) verified merged at `8c4a1d6828fe0218f5d8fa69fe3162afc919116a`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50649521232), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50649521246), [customer UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50649521198) all success. No provider documentary or live observation added.

New candidate `scripts/sentinel_reference_laser_windows_owner_preflight.ps1` (10,357 bytes, SHA-256 `69878cee90a4a90035a325a206e70e5e64177981b53ed0041b8e6f83589c2bc1`, LF enforced under scripts/.gitattributes). Plan default has no owner file reads. Fixture constructs only in-memory PE prefixes and invalid path strings. OwnerPreflight mode remains operationally HOLD until separate explicit owner approval, pinned exact reviewed script/invocation, independent no-egress preflight and outer deadline; two explicit switches and supplied exact private Python installation root are assertions, not proof of approval or isolation. Do not execute it now. No automatic discovery, install, fallback, Python execution, external process or explicit DLL activation. No Authenticode/signer check (may invoke trust/network policy); no certificate store or credentials. Script itself uses PowerShell/.NET file and hashing APIs, not evidence that the PowerShell process has not loaded any system DLLs. No system configuration changes.

Fixed x64 file roles: python.exe, python312.dll, DLLs/_ssl.pyd, DLLs/_ctypes.pyd, DLLs/libcrypto-3.dll, DLLs/libssl-3.dll under explicit owner root; Crypt32.dll under platform SystemDirectory (64-bit Windows process required). Seven existing regular files only; missing/alternative layout HOLD, no auto-search. Require absolute local fixed drive, no UNC/device/ADS/ambiguous segments, no reparse/offline/recall attributes on file or ancestors; no rehydration. Read shared-read-only file stream, conservative first <=4096-byte PE prefix validation (AMD64/PE32+, executable/DLL role), 32MiB per-file/96MiB total, inner 10s checks during reads, exact byte count/EOF and length, SHA-256, optional sanitized numeric ProductVersion metadata and 3.12.10 match indicator for Python exe/DLL. No private paths or raw bytes output; on failure discard partial fingerprints, static reason. Complete file observation still HOLD; not provenance/signature, actual runtime version, binary compatibility, loaded module identity, atomic path/file identity or proof of isolation. Parent-directory races/hardlinks and native helper behavior require separate review. Inner clock cannot interrupt blocked OS calls; independent outer supervision required before owner run. SHA-256/size/version per-role output intended private owner review only, not public repo. No actual file observations executed.

Design reviewed against [Microsoft PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format/) and [FileVersionInfo](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.fileversioninfo.getversioninfo). Local Linux Python 3.12.16 documentary 17/17 (0.438s), broad FTPS 293/293 (46.289s); Linux verifies exact script SHA and static scope guards, not PowerShell syntax/runtime (pwsh unavailable). Windows hosted fixture staged inside existing documentary test identity: plan, two positive/seven negative in-memory PE cases, seven invalid path cases, two denied owner entry cases; no real owner file access, no policy bypass requested. Existing ordinary workflow/benchmark pins and test names unchanged; scripts/.gitattributes/test modifications trigger Sentinel CI; any change to the new script must also update its pinned test and trigger CI. Hosted CI pending. No new source or service calls.

Next after merge and Windows fixture evidence: review the explicit owner preflight command, independently establish local isolation/outer timeout/restoration and obtain fresh approval for one bounded file-only run (no trust store or Python execution). If file roles/version/architecture unavailable or inconsistent, stop, no guessed substitutes. Separate exact runtime provenance/pins, actual Windows logical census, physical provenance/chain trust/usage/revocation remain HOLD; no automatic root or revocation acquisition, chain call, private keys or modification. Provider exact mode/port/scope/terms, private masked credential feasibility, reviewed pin/custody and fresh listing approval remain independent. No directory listing, download, raster, archive or publication; independent labels 0/0 and earlier holds unchanged.


### 2026-12-20 — owner-approved bounded file preflight, supervised package staged (HOLD)

PR #2002 merged at `3a40484f1a560e572233b9ab97b587facc47e39c`; the pinned head `0f09d6b22afd910ee2d1f52f4d26c8cf6f04b66b` had successful Sentinel run [50651841413](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651841413), Snapshot run [50651841435](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651841435) and UI run [50651841445](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50651841445). Windows parallel and aggregate checks succeeded; serial route skipped. Owner explicitly approved a single local read-only file preflight on the private Windows host after package verification: at most seven fixed Python/Windows images, at most 96 MiB aggregate, no Python launch, trust-store access, credentials or provider requests; owner manually disconnects networking before execution and restores afterwards. Only sanitized report reviewed in private chat. No execution, evidence report or network isolation proof yet; no retries, substituted files, wider approval or automatic activation.

New fixed supervisor `scripts/sentinel_reference_laser_windows_owner_preflight_supervisor.ps1` (14605 bytes, SHA-256 `43605b12b5e49beb629ec487dd32845ec3ac5455b62064ac7c2931d2d8c78647`) pins the unchanged sibling preflight (10357 bytes, SHA-256 `69878cee90a4a90035a325a206e70e5e64177981b53ed0041b8e6f83589c2bc1`). LF enforced. Plan and denied owner entry are inert. Fixture runs the synthetic PE/path checks and fixed directly supervised sleep-command child, checks observed timeout, confirmed exit and released handle, and tests sanitized receipt acceptance plus four rejected mutations; this does not prove child reached sleep or actual owner runtime containment. Windows hosted fixture must pass before any owner use. Owner mode separately requires both affirmative switches and exact local Python installation root selected by owner, checks local path/pin, retains read-sharing lock, checks local adapter/IPv4+IPv6 default-route metadata before and after the single child (each census wait 10 s; no probe/config change), uses fixed SystemDirectory Windows PowerShell with profile disabled and no execution-policy override, waits at most 20 s for direct child exit then attempts kill plus bounded 2 s confirmation. Timing excludes potentially blocked startup, parent setup, output draining and teardown; output cap is post-read, not adversarial streaming containment. Local adapter snapshots and owner assertion are not independent no-egress proof, do not establish continuous isolation, nor verify restoration. Any missing/uncertain result is HOLD; discard partial private receipt. No OS trust, signature validation, native calls, provider calls, Python execution or credential use is authorized. File hashes/version metadata are observations, not publisher provenance. No durable replay mechanism; owner must run once only.

Linux Python 3.12.16: documentary 17/17 (0.400s), broad FTPS 293/293 (47.576s), existing test identities and workflow/benchmark pins unchanged. Linux verifies source pins/static guards, not PowerShell syntax or execution; hosted Windows fixture pending. Next: after green CI and merge, review exact immutable GitHub source URLs, size/hash of both local scripts and private invocation before manual offline run, with no policy bypass; if any prerequisite fails, stop and do not retry. Reconnect manually after confirmed end; privately review sanitized receipt only. Separate runtime provenance, Windows trust-store census, physical provenance/chain trust/usage/revocation, provider mode/port/scope/terms, private masked credential handling and fresh listing approval remain HOLD. No directory listing, download, raster, archive or publication; independent labels remain 0/0.

### 2026-12-21 — observed owner PowerShell policy HOLD; portable native file-contract rehearsal

PR #2006 merged at `a171d7c1ee1182a44e3cb2f07253621553b23ccd` (reviewed head `49089c659aa6ba7c87d73cb1501358e3a5457884`). [Sentinel Windows CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653370835), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653370850), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50653370790) succeeded; Windows parallel/aggregate passed, serial skipped. Owner reported exact downloaded scripts verified, registry location found (not version/provenance), manual OFFLINE assertion supplied, then Windows PowerShell refused to load the supervisor (`UnauthorizedAccess`, scripts disabled). Read-only policy inspection: all five scopes Undefined; effective Restricted. No supervisor body/target file census, private fingerprint receipt or provider request observed. Manual assertion is not isolation proof. Prior attempt stopped; no retry or execution-policy change, unblock, alternate script invocation or weakening is approved. See [Microsoft execution policies](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies). Do not publish private paths, raw transcript, or local fingerprints.

New portable C17 in-memory contract `scripts/sentinel_reference_laser_windows_file_contract.c` (5945 bytes, SHA-256 `85b3babed7e28fb2caa53a50cc24618c7f3477e315967ef5736183d833af586d`). Fixed PE32+ x64 prefix/cap/role/order checks; two positive PE variants and malformed/truncated/role/size/architecture/order/aggregate fixtures, exact 96 MiB aggregate boundary and one byte over. CLI accepts only plan and synthetic fixture; all other invocations return HOLD, no argv echo, no file reader, process launch, network, registry, cert-store, Python or owner entrypoint. All authority flags false. This is native source model, not an actual Windows executable/ABI or proven production parser. Linux GCC 14.2 C17 warnings-as-errors build and UBSan fixture PASS. Existing documentary test extended with source pin and Linux temporary build, six CLI cases with exact bounded receipt; non-Linux checks pin only. No workflow/benchmark pin/test identity changes. Windows compiler selection, build/publisher provenance, OS execution permissions, strict byte read/identity, external containment and no-egress proof remain HOLD. No artifact distributed, no local owner invocation, no policy override. Any later owner execution requires fresh explicit approval, unchanged host protections and verified exact reviewed package; stop if blocked by OS controls.

Next: verify hosted synthetic checks and stage a Windows-native fixture build under reviewed fixed compiler/SDK provenance, before any real reader API or binary distribution. Then independent bounded read and process supervision, exact receipt, separate owner consent. Actual Windows native trust census, chain/trust/usage/revocation, provider mode/port/scope/terms, private masked credentials and fresh listing approval remain independent. No listing, raster, archive or provider traffic; independent labels remain 0/0.

Local Python 3.12.16 documentary 17/17 (0.785 s), broad FTPS 293/293 (49.067 s). Candidate held locally pending merge of concurrent #2077 and fresh main/file-overlap preflight; no publication until then.

Reconciled after verified #2077 merge on `261e857ab3c24148fe165f427b0abe18a360f750`: fresh observed open PR file census 25, 11 older overlaps only central handover, no recent overlaps or missing observed lists (authoritative census may be partial). Prior candidate/test source unchanged; focused 17/17 rerun. Append to fresh main, no automatic merge or dispatch.


### 2026-12-21 — hosted Windows native file-contract build rehearsal (HOLD)

PR #2078 merged at `93990b51bea1e99908d314a08656a405d2245798`, head `ab003b2912239967bc169dbf50110c5bbd64bbfc`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50871172072), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50871172352) and [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50871172065) successful; Windows parallel and aggregate succeeded, serial skipped. The prior Windows job only checked the C source pin, not native compilation. Owner policy refusal and previous attempt HOLD unchanged.

Extend the existing documentary test identity with a hosted Windows-only native build of unchanged C17 source (5945 bytes, SHA-256 `85b3babed7e28fb2caa53a50cc24618c7f3477e315967ef5736183d833af586d`). Fixed preinstalled `C:\mingw64\bin\gcc.exe`, exact x86_64-w64-mingw32 target, numeric compiler version, minimal explicit environment, C17 warnings-as-errors and static link option; no compiler install, shell, alternate compiler, network probe, manual dispatch or executable upload. Path selection based on [runner image installer](https://github.com/actions/runner-images/blob/main/images/windows/scripts/build/Install-Mingw64.ps1) (reviewed blob `00164b45989e7934b3d551dea7f8b8f1bc3b15c3`) and [Windows 2025 software list](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md). Actual image/tool version, binary compiler/fixture SHA-256 observed, not pre-pinned or publisher/dependency provenance. Temporary output <=4 MiB checked after build, independent PE32+ x64 executable prefix check plus nine synthetic malformed/truncated prefix cases, six exact HOLD CLI receipts with owner entry always false, rehash and temp cleanup. Log marker emitted at test-process exit only after fixture and cleanup complete; no private paths or input. 30 s compiler wait, 5 s per fixed tool query/fixture, output cap post-read; not an adversarial streaming or OS process-tree deadline. No owner file reader or trust-store/provider access. Linux build unchanged; non-hosted Windows checks source and prefix fixtures only. Compiler/SDK dependencies, real Windows execution, immutable toolchain provenance, reproducibility, independent egress/containment, actual native file API and separate owner consent still held.

Local Python 3.12.16 broad FTPS 293/293 (50.033s), final focused 17/17 (0.484s), py_compile PASS. Windows toolchain/runtime unavailable locally; hosted compilation pending. Existing workflow/route commands, benchmark pins and test identities unchanged; new code uses the existing documentary test step in both routes. No binary distribution, no security setting changes, no actual owner invocation or authority. Next after green hosted CI: inspect exact x64 compilation/fixture log and toolchain observation, then separately stage a narrow Windows-native read-only handle fixture and independent process supervision with pinned reviewed toolchain. Any actual owner run requires fresh explicit approval. Actual Windows trust census, chain/trust/revocation, provider mode/port/scope/terms, private credentials and fresh listing approval remain independent. No listing/raster/archive; independent labels remain 0/0.

Fresh main `93990b51bea1e99908d314a08656a405d2245798`; observed 25 open PRs, 11 older central-only overlaps, no recent overlap or missing observed lists (authoritative census may be partial). Unique append; no auto-merge.

Reconciled after verified #2080 merge at `b7acd8af8baa8044793303a22d36d3a7208629b1`: 26 observed open PRs, 11 older overlaps only central handover, no recent target-file overlap or missing observed lists (authoritative census may be partial). #2079 only risk register. Prior fixture/test bytes unchanged; focused 17/17 rerun locally, C source SHA-256 unchanged. Fresh-main tree preserves #2080 and appends candidate documentation. No automatic merge or dispatch.

### 2026-12-21 — hosted Windows build evidence and native read-handle synthetic fixture (HOLD)

PR #2081 verified merged at `af68589f989ab3f35c7f9bd530cf97d2a24eccee`, head `663c3ee90e9e2f39074837481ad759e9cbcb1b2b`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50891611784), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50891611708), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50891611826) success. Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50891611784/job/157089159014) logs documentary identity `test_success_is_still_blocked ... ok` and `Native Windows fixture: target=x86_64-w64-mingw32 gcc=15.2.0 compiler_sha256=0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850 fixture_sha256=806a6e567b817b30de4d834dafe888832996ed1ee5240f9c0dea4e6dc65861a4 provenance=held`. Actual hosted Windows synthetic native build/CLI exercised, not owner runtime, independent compiler provenance, reproducibility or distribution approval.

New portable/Win32-only `scripts/sentinel_reference_laser_windows_reader_fixture.c` (7747 bytes, SHA-256 `ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45`) stages a fixed artificial 4096-byte file, only CREATE_NEW on fixed-drive disposable CI cwd, fixture producer write + attributes, flush and close, no overwrite. Separate reader uses GENERIC_READ / FILE_SHARE_READ / OPEN_EXISTING / OPEN_REPARSE_POINT / OPEN_NO_RECALL, file type and fixed size, single link, attribute mask, full FileIdInfo 128-bit identifier plus volume, before/after size/attributes/identity/last-write, exact one bounded ReadFile and exact synthetic byte comparison. Wrong expected identity rejected on an actual opened/closed handle before any ReadFile, then positive read; no retries of a failed read. Hosted parent additionally exercises CREATE_NEW collision and verifies unchanged artificial bytes and fixture binary hash, denied owner/extra arguments, cleanup and fixed HOLD receipts. Only fixture metadata cases on Linux; 13 malformed size/attribute/identity/time/link cases; no arbitrary path/owner entry. [CreateFileW docs](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew), [FILE_ID_INFO docs](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info). Not a production path validator: shallow fixed-drive cwd only, no ancestor/junction or independent physical-residency proof; no guarantees against concurrent adversarial file replacement or kernel/cached effects, no OS hard deadline, output cap post-read, process-tree isolation unproved. No actual installed file, Python start, trust-store access, provider calls, policy change or owner package distribution. All authority/provenance/isolation flags false. Parent uses existing hosted-only MinGW x64 source/compile harness; no workflow/benchmark/test identity change, no binary upload. Windows build/run for NEW fixture pending. Source pin checks on non-hosted Windows only.

Local GCC C17 warnings-as-errors and UBSan metadata fixture PASS; broad FTPS 293/293 (47.684s), final documentary 17/17 (0.666s). Final producer FILE_READ_ATTRIBUTES change is Windows-only and final focused Linux rerun passed. Keep HOLD; next verify new hosted Win32 fixture marker and add independently supervised child deadline/cleanup and full path/ancestor/residency fixture before any actual private file reader. Independent tool/runtime provenance, Windows trust/census, provider mode/port/scope/terms, private credentials, fresh owner consent and listing approval remain independent. No live listing, raster, archive; independent labels remain 0/0.

Owner requested wait for #2082 (new current AI_HANDOVER overlap); candidate saved locally, no publishing until fresh preflight after merge.

Verified #2082 merge and refreshed main `b3d9d8ff4706c99e3d1f288ef901a89ab8cedde3`: 26 observed open PRs, 11 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Existing test, attributes and runbook blobs unchanged; append to fresh main. No auto-merge.

### 2026-12-21 — observed native Windows reader and bounded Job Object fixture (HOLD)

PR #2083 verified merged at `487d3f081334a771c9d667cefa1a563c499b62fc`, head `0c6e89216a6dd7e89bcac98bbc3533d95ed175d7`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50893646759), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50893647036), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50893646735) success. Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50893646759/job/157096074432) logs documentary identity `test_success_is_still_blocked ... ok` and `Native Windows reader fixture: identity_reject_before_read=true bounded_read=4096 create_new_collision_rejected=true cleanup=true fixture_sha256=2a7e4dbcd9f9760e4e8f823065bf4141c8ecd063588b4528bc6cfe8bb9b008c7 provenance=held`. Same compiler SHA as #2081, GCC 15.2.0; contract fixture binary observed SHA `5ff6df26ab2c7d5edec0977e27f70d77adfca420caed5fc6f73378238b907bcb` differs from previous build, no reproducibility claim. This is actual hosted synthetic handle evidence only, not owner file access, physical residency or independent toolchain provenance.

New portable/Win32-only `scripts/sentinel_reference_laser_windows_job_fixture.c` (10417 bytes, SHA-256 `4099ef57ce1e1a817e580565c43365763e758fcd00197131a7ce93b889167875`) tests fixed self-child modes only (success 0, nonzero 7, ready then artificial stall). Metadata reducer requires created/assigned/resumed/ready/exit/empty/closed and exact mode-specific code/termination, 3 cross-mode + 10 mutated rejections. Windows path uses one unnamed inheritable readiness event via explicit STARTUPINFOEX handle allowlist, fixed own module path and generated fixed command, CREATE_SUSPENDED then AssignProcessToJobObject before ResumeThread; active process limit 1, kill-on-close. 5 s readiness wait, 2 s normal-exit wait, after ready stall 250 ms observed wait then TerminateJobObject(73), 2 s confirmation, bounded empty-job accounting poll, checked handle release; error-path direct child cleanup when not assigned and no successful receipt on error. Readiness signal precedes child Sleep, proves signal was received but not that Sleep was entered. Startup/API/cleanup may block, process creation to assignment has a parent-crash gap, nested runner job constraints fail closed; not a hard OS deadline, full adversarial process-tree or egress attestation. [Inherited handle allowlist](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute), [Job objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects). No arbitrary executable/owner path or owner entry, no Python start on owner host, actual input/reader composition not yet wired. Hosted parent checks exact HOLD JSON, deny owner/extra arguments, bounded output acceptance after capture, compiled x64 prefix and observed binary hash, disposable cleanup; new Windows tests pending. No new workflow/benchmark/test identity, no manual dispatch, no executable upload, no policy change, no actual file/trust/provider access. All actual authority, runtime provenance, isolation, hard deadline flags false.

Next after verified hosted Windows job marker: synthetic composition with fixed reader, full path/ancestor/attribute/no-recall and identity fixture, separately review bounded receipt/byte budget and independent runtime/package provenance. No real owner preflight without fresh explicit approval. Actual cert-store inventory, chain/usage/revocation, provider mode/port/scope/terms, private credentials and fresh listing approval remain independent. No live listing, raster, archive; independent labels remain 0/0.

Linux Python 3.12.16 documentary 17/17 (0.711s), broad FTPS 293/293 (48.980s), local GCC C17 warnings-as-errors and UBSan metadata fixture PASS. Actual Windows Job Object branch not compiled or run locally. Publication held for current #2084 overlap; recheck fresh main before publication.

Verified #2084 merge and refreshed main `d6410373696b286ea5a57f2dd628914a88f48177`: 23 observed open PRs, 9 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Previous code unchanged; focused 17/17 and UBSan rerun. Append to fresh main, preserve all concurrent changes; no auto-merge.


### 2026-12-21 — observed native Windows Job Object evidence and reader/job composition (HOLD)

PR #2086 verified merged at `f823c4a4bb074495782c6563dac27f5e1552f3ff`, head `b07e59e9322c5902c8a7170c24817993b22113cd`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895598907), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895598900), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895598885) success. Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50895598907/job/157102753120) logs documentary identity `test_success_is_still_blocked ... ok` and `Native Windows job fixture: ready_success=true ready_nonzero=true ready_stall_killed=true confirmed_empty_jobs=true handles_closed=true fixture_sha256=b4c8844935c5013abbbad094b5f31f73f5450dd6e679d3d43d3718122138a055 hard_os_deadline=held provenance=held`. Reader also succeeded, observed fixture hash `1bc97b33c714afad0f6d4262b6b8fa0cccbf544d6cd7a11884c3e35a012f6546`. Actual hosted fixture evidence, not owner runtime, hard OS deadline or independent provenance.

New separate portable/Win32-only `scripts/sentinel_reference_laser_windows_reader_job_composition.c` (613 bytes, SHA-256 `775fbf8b9a5192d97456ea8d0f59dcdbe4919cf0848f4a3c8ea5295a4d6669b5`) compiles the unchanged reader fixture (source SHA `ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45`) and job supervisor (updated 12550 bytes, SHA-256 `278b32ff5e855020e30fef7846294268e01dcb03b9d27d8c0e7eecee801a0f83`) in one translation unit with scoped helper names and opt-in compile-time fixed reader child mode. Standalone job CLI still denies composition. Composition parent requires two distinct fixed self-child jobs: exact success after synthetic 4096-byte reader, then nonzero refusal on same CREATE_NEW fixture, both readiness/exit/empty-job/handle cleanup accepted with exact mode code. Readiness is before reader execution, success is only after reader return. Parent separately checks one exact synthetic file, 4096 bytes and unchanged content after refusal, rehashes compiled binary, cleans disposable directory. Refusal code does not independently diagnose collision cause. Six extra mode/receipt rejection cases in metadata reducer; owner and extra args denied. No arbitrary path/command, no actual owner file/cert-store/Python/provider/network calls, no install, no binary upload or policy changes. Scope is synthetic and fixed; receipt remains HOLD. Existing job creation/assignment parent-crash gap, API timeouts, path/ancestor/residency, dependency/runner provenance and independent no-egress limitations unchanged. No general IPC/streaming byte cap or hard OS deadline proof. Hosted Windows compilation and actual composition runtime pending; existing workflow/route pins and test identities unchanged.

Next after green hosted marker: native path/ancestor/attribute/no-recall and identity fixture, hard deadline/receipt/provenance review before any real private reader. Separate fresh owner consent required, no automatic retry. Actual trust-store inventory, chain/usage/revocation, provider mode/port/scope/terms, private credentials and fresh listing approval remain independent. No live listing, raster, archive; independent labels remain 0/0.

Local verification: GCC C17 warnings-as-errors and UBSan composition passed; focused documentary suite 17/17 (0.833 s), broad FTPS discovery 293/293 (47.729 s). Hosted Windows composition pending.

Verified #2087, #2085 and #2088 merges; refreshed main `6c64a269a26c34af67c94541ed33144399321976`: 23 observed open PRs, 9 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). All existing candidate inputs and runbook unchanged since #2086, append to fresh main preserving concurrent work. No auto-merge.


### 2026-12-21 — observed reader/job composition and native path/identity boundary (HOLD)

PR #2089 verified merged at `3373c39ff67a2e80dc60088b06850e2c9b8ddad4`, head `62e4598dd360881bbb299589cbb3408129230ab6`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900460558), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900460652), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900460520) success; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50900460558/job/157119442628) observed documentary identity `test_success_is_still_blocked ... ok` and `Native Windows reader/job composition: read_job_exit_zero=true second_job_refused=true fixed_fixture_bytes=4096 jobs_empty=true handles_closed=true cleanup=true fixture_sha256=562d7fd2a4004fce2b78df5a4f4e1edd9fc0ea3e6d345b5487f2b349d0fafae8 hard_os_deadline=held provenance=held`. Hosted synthetic evidence only.

New separate `scripts/sentinel_reference_laser_windows_path_fixture.c` (8572 bytes, source SHA-256 `58e8dfd466389dbf4ccbee02c6aea2f2fbdab59c97dbb1e71e6742e186bb0488`), existing documentary identity and workflow unchanged. Portable grammar rejects 14 malformed/ambiguous path examples (UNC/device/relative, ADS, empty/dot or trailing-space components, separators, wildcard and excess depth); metadata reducer rejects reparse/offline/recall attributes on file and directory, nonzero tag, hard-linked file, zero ID and identity/volume mismatch. No caller path. Win32 fixture only: fixed drive CWD grammar, max 260 wchar and 16 components; opens root and then complete prefix metadata handles with FILE_READ_ATTRIBUTES, directory backup semantics, open-reparse-point/no-recall and no delete sharing, retains until checked cleanup; reject attributes and tag, non-disk, inconsistent attributes and cross-volume. Re-observe retained directory identities. Two fixed empty CREATE_NEW files; metadata reopen identity continuity, independent file differs; create one fixed hard link, observe both names with exactly two links and refuse both before any payload read. Independently assert exactly three empty files, Python stat/link and samefile checks on synthetic paths only, second run fails CREATE_NEW, no extra file and transient binary digest unchanged. Existing caller-controlled fixture working directory required; not an owner runtime or general path resolver.

[CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew), [FILE_ID_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info). Not a handle-relative traversal, stable pathname/ancestor custody guarantee against a concurrent adversary, full NT path/device/reserved-name/8.3 normalization, no-recall attestation or physical residency proof. No actual junction, symlink, cloud placeholder or private file touched; reparse/recall scenarios are simulated metadata, not filter-driver evidence. No payload reads even synthetic, no service call, no Python owner start, no real trust-store access, no binary upload or policy change. Hard deadline, provenance and isolation remain HOLD. Hosted Windows compilation/runtime pending. Next integrate verified path metadata into fixed reader supervision; separately assess independent runtime provenance, no-egress, hard deadline and byte/receipt budgets before fresh owner consent. Actual cert-store inventory, chain/usage/revocation, provider mode/port/scope/terms, private credentials and fresh listing approval remain independent. No live listing, raster, archive; independent labels remain 0/0.

Preflight from `361ec97bda688f61d748ba4a2c3a4665029fb297`, 24 observed open PRs, 9 historical handover-only overlaps plus active #2091 touching AI_HANDOVER; no other target overlap or missing observed lists. HOLD publication until #2091 merged, then fresh preflight preserving current content. No auto-merge.

Local verification: C17 GCC warnings-as-errors and UBSan portable metadata fixture passed; documentary 17/17 (0.933 s), broad FTPS 293/293 (47.514 s). Test SHA-256 2df80b8bd4cc410f9ea5ef5a4af2aaf91a74559dc97b44f343ddcb39d8be0f63. No local Windows compile/runtime; hosted pending.

Verified #2091 merge and refreshed main `7abfb1bec4d82b077b2b313876579634be91e069`: 23 observed open PRs, 9 older handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Existing candidate inputs and runbook unchanged; exact prior local work retained. Preserve latest central handover. No auto-merge.


### 2026-12-21 — observed path boundary and guarded native reader/job composition (HOLD)

PR #2092 verified merged at `d515cc4b737d71bf176edb9bb3984107ff5cfc91`, head `6b109ccfd8197ca33672c612026ecb696c272be3`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50906117456), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50906117448), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50906117528) passed; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50906117456/job/157138857583) observed documentary identity `test_success_is_still_blocked ... ok` and `Native Windows path fixture: ancestor_metadata=true identity_reopen=true hardlink_rejected=true fixed_empty_files=true fixture_bytes_read=0 cleanup=true fixture_sha256=9231b26821b7e852bc4e0ffa6abb4ba933c1324f0fc2666c26b7535802047842 physical_residency=held provenance=held`. Hosted synthetic evidence only.

Refactor existing path fixture into reusable `ancestor_guard` acquire/validate/close, retain exact fixed drive/prefix count, per-prefix metadata and bounded depth, cleanup even partially acquired chain. Re-observe retained identities and attributes. Standalone path scenario preserved. Path source 9228 bytes SHA-256 `514887165775766035a3ab5410688aeae6196ba92194bc0e583ae93df3c1098c`. New separate translation unit `scripts/sentinel_reference_laser_windows_guarded_reader_job_composition.c` 5076 bytes SHA-256 `568d984b424a227e39e31fb196e10d61a228e64f51465ecd56bd6c299c185625`; includes unchanged reader and Job Object fixture with scoped helpers, combines existing portable metadata fixtures. Guard remains held across synthetic CREATE_NEW producer, wrong-ID refusal, actual two-link refusal, alias cleanup and one successful fixed 4096-byte read; both reader and path metadata selectors observe the same handle and must agree on ID, volume, attributes and links, parent volume bound. Wrong ID and hard link explicitly observed and rejected before ReadFile; link case verifies link count exactly 2 and that changing only the synthetic observations' link count would restore eligibility. Delete only fixed alias created by this fixture. Successful reader checks bytes, stable metadata and guard after read. Existing fixed self-child jobs, readiness, bounded waits, exit codes, empty job and checked closure; second child refuses on existing CREATE_NEW, no independent diagnosis of second refusal. Parent verifies one exact 4096-byte fixture with one link, bytes, executable prefix/hash and disposable cleanup. Existing test identities and workflow/benchmark pins unchanged. New hosted marker pending; no owner entry or arbitrary path. No code change to previously merged reader/job composition or job source.

Limitations retained: path prefix opens not handle-relative; repeated observations are not proof against concurrent adversarial namespace change. Metadata flags and no-recall open intent do not independently prove physical residency, filter-driver behavior or no egress. Actual symlink/junction/cloud tests remain absent; no hard OS deadline, no general bounded IPC or provenance proof. No private file, real Python owner start, trust-store access, service/network request, install, policy change, binary upload or raster. No actual authority. All prior provider profile/terms, private credentials, certificate-chain and fresh owner consent holds independent. Next review package/runtime dependency provenance, independent receipt and byte/process budgets, no-egress/hard deadline evidence; no release or owner execution without explicit fresh approval. Independent labels 0/0.

Preflight from `d515cc4b737d71bf176edb9bb3984107ff5cfc91`: 24 observed open PRs, 9 historical handover-only and fresh #2093 touching handover, no other target overlap or missing observed lists. HOLD publication until #2093 merged; refresh main before publishing. No auto-merge.

Local verification: C17 warnings-as-errors and UBSan portable path/guarded composition passed; documentary 17/17 (1.222 s), broad FTPS 293/293 (48.376 s), test SHA-256 ee66117e45012a05cbd770f5e2280a4efbff69d6a2c6d0e570f6616f5c150c66. No local Windows compilation/runtime; hosted pending.

Verified #2093 merge; refreshed main `3f59619c9222d1d3e523ec73fb0380b6c629d2a8` on 2026-12-22: 23 observed open PRs, 9 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Existing candidate inputs and runbook unchanged; exact prior local work retained. Preserve current central handover. No auto-merge.


### Shared guarded inventory metadata-before-content candidate (2026-12-22)

Work-ID `PROPERTY-INVENTORY-GUARDED-READ-PREFLIGHT`. Following merged #2102 ([successful PR synthetic contract run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51099168477)), extend that single guarded fixture rather than merging the older parallel candidate. [Readiness and verification details](WINDOWS_OWNER_EXECUTION_READINESS.md#shared-guarded-inventory-metadata-before-content-candidate-2026-12-22). Metadata-only preflight before content request, both hardlink names and actual one-byte refusal, retained handle/identity rechecks, positive 4096-byte synthetic read and collision refusal; portable contract/UBSan PASS, inventory 30 PASS / five Windows-only SKIP, hosted Windows CI pending. No owner entry point, private report, provider, OneDrive, Azure, policy, workflow or schedule change. JSON seam next after hosted review; all owner, transport, P0a/P0b and rotation gates remain HOLD.


### 2026-12-22 — observed guarded composition and independent synthetic receipt/byte boundary (HOLD)

PR #2102 verified merged `c6abcc7c7838ffd82769db4479484cebe044981d`, head `1e81a26b5e21297c0562578a8ee525d205331b40`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51099168477), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51099168575), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51099168519) success; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51099168477/job/157789516068) observed `test_success_is_still_blocked ... ok` and `Native Windows guarded reader/job composition: ancestor_handles_held=true same_handle_metadata=true wrong_id_refused=true hardlink_refused=true bounded_read=4096 second_job_refused=true jobs_empty=true handles_closed=true cleanup=true fixture_sha256=918f8ab1bebcab2e292792a72b0a90510b0905610f23918302e2051287658960 hard_os_deadline=held physical_residency=held provenance=held`. Hosted synthetic evidence only.

New inert `scripts/sentinel_reference_laser_windows_evidence_contract.py` 5207 bytes SHA-256 `6489f214054524e54833bb15f37673c9d220562ad1b7d2949008d1f58f29c3eb` verifies a single <=1024-byte ASCII JSON line, rejects duplicate keys, unexpected types/fields/authorities, stderr, wrong result, over-budget elapsed, mismatched capture length, source hashes against four reviewed source pins, observed binary digest before/after, bounded declared binary size, fixed fixture count/bytes/links/digest. Always HOLD, no launch, I/O, network, authorization. Linux portable vs Windows observed fixture distinguished; observer is outside child but not independent trusted authority. Test helper uses bounded retained stdout 1025 byte (limit+sentinel), stderr 1 (zero+sentinel), concurrent pipe drain with timed direct-child polling and checked thread closure; no unbounded communicate for guarded positive run. Explicit fixed local Python synthetic child tests for stdout and stderr flooding and deadline rejection. Child launch timing starts before creation, normal result must finish within 30 s; cleanup has separate bounded waits, failure never produces accepted receipt. No arbitrary user input/owner path. Existing test identities and workflows unchanged; other fixture calls remain unchanged. Actual hard OS deadline remains unproven: process creation/individual OS calls may block, descendants can retain pipes, direct-child kill is not an independent whole-tree containment guarantee. Bounded *retained parent capture*, not total child output/OS buffers or all file I/O. See [Python subprocess documentation](https://docs.python.org/3/library/subprocess.html) and [Win32 Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects). No verified independent package/runtime provenance, physical residency, egress denial, owner-specific trust store or approval. No private file, real Python owner run, provider call, install, policy change, binary upload or raster. No actual authority.

Preflight from `c6abcc7c7838ffd82769db4479484cebe044981d`: 24 observed open PRs, 9 historical handover-only and active #2103 touching same guarded native source, documentary test and both handovers. #2103 work PROPERTY-INVENTORY-GUARDED-READ-PREFLIGHT improves same reader (metadata-only then content). Must wait, reconcile latest merged reader and tests (preserve its prior changes; refresh source pins and witness contract as necessary), rerun local tests and fresh preflight before publication. No auto-merge. Next independent dependency/package provenance and bounded isolation/receipt review, then only fresh owner consent/actual trust review. Provider mode/scope/terms, credentials, listing approval unchanged; independent labels 0/0.

Local Linux verification: documentary 17/17 (1.424 s), broad FTPS 293/293 (48.142 s), actual captured direct child synthetic overflow and deadline negative cases passed; Python compilation passed. Test SHA-256 4debafb7fa1ec3e78af945d804322ce2b17d3a727fe5a66ff4d35a805c90c69b. Hosted Windows for new capture pending; these results apply to #2102 baseline, rerun after #2103 reconciliation.

Reconciliation 2026-12-22, work-ID `SENTINEL-FTPS-NATIVE-EVIDENCE`: verified #2103 merge `1622d8f952515eda348971080be05f8d32ff6438`, head `f90ce9261cb5ccf90b33b3ff4653b6424157f150`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51100806037), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51100806065), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51100805972) success; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51100806037/job/157795310412) documentary test OK, marker `Native Windows guarded reader/job composition: ancestor_handles_held=true same_handle_metadata=true metadata_before_content=true wrong_id_refused=true hardlink_both_names_refused=true short_size_refused=true collision_refused=true bounded_read=4096 second_job_refused=true jobs_empty=true handles_closed=true cleanup=true fixture_sha256=eb15b0ec1350154772963744c1e6ee531489c95e5906400841f2637081d7a667 hard_os_deadline=held physical_residency=held provenance=held`. Three-way reconciled documentary test, preserving #2103's expanded native marker and independent collision/file check. New merged guarded source SHA-256 `a21c91fc3da4635516281b0d4481c32b7a82646cacc45836a8f3f5698f6bfd91` updated in evidence pins; no native source changes in this candidate. Evidence contract (superseding prior staged hash) SHA-256 `13a4b410c69a0aaa151b1bac4632fdac75dbbc7728769b51fc5084db01f38e09`; reconciled test SHA-256 `29c97927deb3e656b276868f41df5c8c9d8117fb061ebb5c984b59ceb62abba5`. Local Python compilation and GCC C17 warnings-as-errors/UBSan metadata PASS. Hosted new bounded-capture and receipt verification pending. Fresh main 23 observed open PRs, 9 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Operational HOLD, no auto-merge.

Reconciled local Linux verification: documentary 17/17 (1.670 s), broad FTPS 293/293 (47.864 s); bounded direct child stdout/stderr overflow and deadline negative cases passed. No local Windows compilation/runtime.


### Shared native inventory JSON byte seam candidate (2026-12-22)

Work-ID `PROPERTY-INVENTORY-NATIVE-JSON-SEAM`. Following #2104 merge and [successful hosted synthetic contract](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51102481781), same guarded reader and bounded independent evidence, two exact 4096-byte fixed UTF-8/BOM raw report variants. [Readiness and verification details](WINDOWS_OWNER_EXECUTION_READINESS.md#shared-native-inventory-json-byte-seam-candidate-2026-12-22). Mixed synthetic report, existing strict scanner and sanitized receipt/consumer/phase oracle, all HOLD. Local portable contract/UBSan PASS, inventory 30 PASS / five Windows-only SKIP, hosted Windows CI pending. No direct owner-buffer binding, real report, owner entrypoint, provider, OneDrive, Azure, policy, workflow or schedule change. Review evidence and remaining owner-readiness gates after hosted qualification.


### 2026-12-22 — bounded receipt evidence observed and static dependency census staged (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-DEPENDENCY`. PR #2104 verified merged `b5a989fc2f06ed665926dde5197acfc92e2ba73b`, head `137234d5f3aefea37b53f6bae7bfc97a9bb01454`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51102481781), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51102481997), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51102481568) success; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51102481781/job/157801158684) documentary identity `test_success_is_still_blocked ... ok` and `Native Windows independent parent receipt: strict_binding=true bounded_retained_stdout=1025 bounded_retained_stderr=1 overflow_refused=true direct_deadline_refused=true fixture_binding=true cleanup=true hard_os_deadline=held provenance=held isolation=held`. Hosted synthetic evidence, not actual owner runtime.

New inert `scripts/sentinel_reference_laser_windows_pe_dependency_contract.py` 6074 bytes SHA-256 `1971db0396c8be89c55e5ed3fa110dde4c2023894aa091c38f90be23c3f89666`: conservative PE32+ x64 exe ordinary-import census over <=4 MiB supplied bytes, no I/O. Checks DOS/PE header, selected optional-header fields, bounded section count, non-overlap of file and mapped extents, checked single-section raw RVA translation, bounded descriptors with zero terminator, named and ordinal thunk entries with matching unbound IAT values, bounded names/counts, normalized unique DLL names and unsupported bound/delay/managed-directory refusal. Returns sorted ordinary module names/counts + binary digest only on successful parse; always HOLD; no raw function names or paths. Synthetic named/ordinal fixture and negative mutations exercise header/extent/RVA/descriptor/duplicate/name/thunk/size/delay/bound/CLR refusals. [Microsoft PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format/). Not a full PE validator or loader: does not prove correct execution, egress denial, import authorization, signatures, transitive/forwarded/API-set/dynamic dependencies or resolved module paths. No owner DLLs queried or loaded; no new native executable or workflow/benchmark/test identity. Existing hosted guarded synthetic executable is read with <=4 MiB+1 cap and inspected before executing it; independently compare digest with its ordinary census, verify expected kernel32 entry, emit sanitized normal DLL module/count census after cleanup; no module allowlist or positive provenance inference. Hosted Windows real census pending. Source pins for existing reader/evidence unchanged.

Next after actual static hosted census: compare toolchain/source/package fingerprints with independently reviewed reference, scope static dependency review including forwarders/API-set and actual loaded module custody separately (no automatic owner invocation). No actual independent provenance/isolated execution/hard OS deadline/physical residency proof. All operational flags HOLD. No private file, real Python owner start, trust-store access, Skogsstyrelsen call, policy change, install, binary upload or raster. Actual provider mode/scope/terms, private credentials and fresh owner consent independent. No live listing, raster, archive; independent labels remain 0/0.

Preflight from `b5a989fc2f06ed665926dde5197acfc92e2ba73b`: 23 observed open PRs, 9 older handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Preserve current central handover. No auto-merge.

Local Linux verification: documentary 17/17 (1.439 s), broad FTPS 293/293 (49.094 s), Python compilation PASS; actual Windows compiled PE census pending. Documentary test SHA-256 a2d3993a3be5134fbae704a88f875f6a8da9854536f59719e3f977fdac820062.

Publication HOLD: during exact five-file readback for prepared commit 4802663c3c6db217147b7e7f4bd5514ad8274281, new #2105 overlaps guarded native source, documentary test and both handover docs. Branch remains at initial base; no update/PR. Preserve local tests and reconcile latest #2105 source pins, test and docs after merge, repeat verification.

Reconciliation 2026-12-22, same work-ID `SENTINEL-FTPS-NATIVE-DEPENDENCY`: verified #2105 merge `c4f5cee5c7063f92601ac3c2b4408dcbeee95238`, head `20d2079af41dd3b7692e9091094a031e8d044158`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51104374674), [Inventory](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51104373832), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51104373902), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51104373886) passed. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51104374674/job/157807849998) documentary identity OK, `Native inventory JSON seam: two_4096_byte_reports=true plain_bom_receipt_parity=true strict_scanner_refusal=true independent_digest_and_boden_oracle=true bounded_native_evidence=true cleanup=true owner_binding=held`. Three-way merged test, preserve both hosted markers and current source/evidence SHA-256 pins (`86c69314afc934a3734ba538124bc6df741d6284821afb43c00ba4659aad4e0b`, `aeef55b842211779284f50ca1a2267b5a9e246658595112111055b92d7b5bdb8`). No native source or existing evidence module change in candidate. Pre-execution bounded PE census extended to both newly merged fixed inventory variants, independently bind each to observed binary digest, preserve exact native JSON parity and collision checks, emit separate normalized import census and digest for pattern, UTF-8 and BOM modes on hosted Windows after cleanup. No forced equality of import sets; no origin or runtime approval. Documentary test SHA-256 `31d302cbd1b37382656aeb910f69cbb14b15c656a2832f6338a2e52d5011e2dd`; existing dependency parser unchanged. Python compile and all three local C17 warnings-as-errors/UBSan portable builds passed; local hosted Windows not available. Fresh main: 23 observed open PRs, 9 historical handover-only overlaps, no current target overlap or missing observed lists (authoritative census may be partial). Preserve current handover. No automatic merge.

Roadmap after the dependency and isolation gates: owner-approved private prerequisite/certification check, provider terms and scope, separately approved one-shot catalog, Lulea metadata/pilot acquisition, verified private staged archive, independent Sentinel/quality validation with explicit provenance and coverage criteria, then scoped product integration and monitored release review. No automatic progression across private/operational approval gates.

Reconciled local Linux verification: documentary 17/17 (2.294 s), broad FTPS 293/293 (49.974 s), inventory handoff 14 passed / 2 Windows-only skipped (0.128 s). Actual native PE module census on Windows still pending.


### 2026-12-22 — three PE dependency observations and repeated-build origin witness (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ORIGIN`. PR #2106 verified merged `667fee4d985ba24349ce6bcfc93e51a915b4bdd4`, head `98ebfb0a5231e50cf0e400a44a4c6caae8a80e23`. [Sentinel PR CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51106130562), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51106130326), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51106130174) success. Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51106130562/job/157814032079) documentary identity `test_success_is_still_blocked ... ok` and three static census lines: `api-ms-win-crt-environment-l1-1-0.dll:1,api-ms-win-crt-heap-l1-1-0.dll:4,api-ms-win-crt-locale-l1-1-0.dll:1,api-ms-win-crt-math-l1-1-0.dll:1,api-ms-win-crt-private-l1-1-0.dll:4,api-ms-win-crt-runtime-l1-1-0.dll:14,api-ms-win-crt-stdio-l1-1-0.dll:5,api-ms-win-crt-string-l1-1-0.dll:5,kernel32.dll:42` on all three (9 names, 77 thunks each). Pattern binary SHA-256 `9c95a701ac1fa0210fdce6311df8960ed87c629f7a7751af2cc262054ccf48b4`, UTF-8 `e97b74043c95ac3a0aed5120801551fe7119731cbba4b926ac32e6cda749243d`, BOM `36c56de8c059a35af72763dc9924b47b88b39a4ee90fc198b0e4a25fb933d8fc`. Observed GCC target x86_64-w64-mingw32, version 15.2.0, compiler SHA-256 `0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850`. Historical hosted observation only; API-set names are contracts, not actual resolved DLL paths or authenticated publisher evidence.

New inert `scripts/sentinel_reference_laser_windows_build_origin_contract.py` 5439 bytes SHA-256 `7f01dbe294bf24a3f896e314545bc69813fc5b250acf6381841a3617d1372680`: compare two bounded <=4 MiB binary buffers with exact fixed recipe and four reviewed source SHA-256 before/after, observed compiler SHA-256 continuity, distinct output slots, exact byte equality, and Windows parsed ordinary imports/zero PE COFF timestamp. Historical compiler target/version/hash and import tuple separately classified match/drift (not authorization or publisher trust). Linux portable ELF witness does not claim Windows baseline; synthetic PE exercises historical drift, malformed PE, nonzero timestamp and changed inputs. Two separate fresh build dirs with same fixed source and filename, GCC fixed random seed and on Windows linker no-insert-timestamp; both outputs remain unexecuted and deleted, normal existing synthetic runtime tests unchanged. Bounded compiler read <=32 MiB+1, output <=4 MiB+1. [GCC options](https://gcc.gnu.org/onlinedocs/gcc/Developer-Options.html), [GNU linker options](https://sourceware.org/binutils/docs/ld/Options.html). No new CI route, workflow or test identity. Same compiler, headers/libraries and host: byte equality is not independent reproducibility, signed package provenance, toolchain dependency custody, loaded-module identity or proof of isolation. Actual all such flags HOLD. No owner files, real Python owner run, DLL loading in new module, service calls, policy changes, install, upload or raster. No provider authority. Next independently establish publisher/package/toolchain reference and compare across independent reviewed environments or document unmet provenance; then isolation/deadline proof, owner prerequisites and later catalog/Lulea/OneDrive/Sentinel gates. No automatic progression across private or production approval gates.

Preflight from `667fee4d985ba24349ce6bcfc93e51a915b4bdd4`: 23 observed open PRs, 9 historical handover-only overlaps, no current target-file overlap or missing observed lists (authoritative census may be partial). Preserve current handover. No auto-merge.

Local Linux verification: documentary 17/17 (2.911 s), broad FTPS 293/293 (53.601 s), Python compilation PASS, two fresh same-toolchain compiled ELF buffers byte-identical. Test SHA-256 cb6e040f6af84b888b909857565e96ffe09820e3021804dc0020c1a7b9980103. Actual Windows repeat build pending.

### 2026-12-22 — static egress indicators, not isolation evidence (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2107 verified merged `877159bbbb7e93b86fbdb88d4bac7bde10a72a7b`, head `843fbdf92b89a9d51970982348c27d106e2caa73`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51121664996), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51121664904), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51121664953) all success. Windows parallel and aggregate success; serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51121664996/job/157868740695) documentary identity passed and emitted same_toolchain_bytes_equal=true, timestamp_zero=true, compiler_reference_match=true, import_reference_match=true, repeat SHA-256 `9715650558fe0fdf4f49e9ce6c883e93a29fa6a3060354ba76fc21a582bec7a9`. Actual provenance/isolation held.

Extend existing bounded offline ordinary PE import parser (SHA-256 `84220d3200f346a3e085a3f3f7213eaf661529a7d1b8d8f50cac7db21e8eeafc`) to retain only aggregate observations of finite network module and named thunk indicators, dynamic loader named thunks, ordinal thunks, API-set module names. Exact case-sensitive symbol matching and normalized case-insensitive module matching; no claim that the finite lists cover all egress or loading routes. Synthetic mutations cover known network module/name, dynamic loader, API-set, network name in unrelated module, case distinction, zero indicators, and late malformed layout discarding all partial counts. Malformed/unsupported inputs have no indicator result, not a misleading zero. All results including zero remain HOLD; explicit static_indicators_prove_no_egress=false. Existing ordinary module/count and origin references retained. Three actual transient Windows fixture variants emit aggregate counters after existing synthetic test/cleanup; no raw symbol logs, binary execution added, network call, owner run, DLL loading, signatures, policy change, or provider contact. Neither positive nor absent indicators substitute for external isolation or trusted publisher/package/toolchain/loaded dependency custody. Existing CI routes, test identities and benchmark pins unchanged.

Next require independently sourced toolchain/package provenance and externally enforced isolation with independently observed deadline and cleanup. Do not equate static imports, nested jobs or same-host builds with those prerequisites. Prefer a separately reviewed disposable environment capable of enforcing network denial and containing the full process tree; establish feasibility and explicit authority before attempting such a run. Owner Windows execution policy remains Restricted; no bypass or change, no fresh owner approval. Provider profile, credentials, actual TLS/certificate checks, catalog, Lulea raster pilot, private OneDrive and Sentinel validation remain gated. No automatic progression across private or production gates.

Preflight from `877159bbbb7e93b86fbdb88d4bac7bde10a72a7b`: 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing file lists in the observed set. Preserve current handover; no auto-merge.

Local Linux verification: documentary 17/17 (2.966 s), broad FTPS 293/293 (53.816 s), Python compilation PASS. Test SHA-256 29335b91929d9820a89fddb2001567f6849346502f3900c60c1ad89f9e158ed4. Actual hosted Windows indicator counts pending.

### 2026-12-22 — real disposable Linux namespace and outer deadline rehearsal (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2108 verified merged `916a9ff97497bbfab8e4985cb488e9658f48813b`, head `dfbcecfb11f47ca5a2b88ba3df8ddad8319aa2a1`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51157802841), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51157802839), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51157802906) success; Windows parallel and aggregate success, serial skipped. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51157802841/job/157994976762) documentary identity passed and variants 0/1/2 each emitted API-set modules 8, dynamic-loader named thunks 0, listed network modules 0, listed network named thunks 0, ordinal thunks 0, no_egress_proof=false, isolation=held.

New fixed `scripts/sentinel_reference_laser_linux_namespace_fixture.py` SHA-256 `7d18469b3c64a9882222ab03988de4a9cee919840e83510c9221f76125fb3971`: nonpersistent util-linux unshare user/network/PID namespaces with --fork and --kill-child=SIGKILL; no sudo, mounts, interface changes, provider, credentials, DNS, sockets, packet probes, or owner data. Harmless PID 1 and one descendant stall; a bounded fixed readiness token conveys transient process IDs only to the outer parent. Parent independently checks /proc ancestry, distinct network/PID namespace identities, matching descendant identities, loopback-only kernel view and no visible IPv4 route rows (empty or header-only accepted). The fixed launcher receives an outer monotonic 100 ms stall deadline after readiness and observation; kill launcher, observe both original process exits using pidfds, bounded EOF and wait, confirm unchanged parent namespace identities. No raw proc data or process IDs in logs. Source/launcher/executable provenance not independently authenticated. No new route, workflow or test identity. Facility absence/recognized permission refusal is explicit HOLD and never simulated success, no privilege escalation or retry; unexpected receipt/cleanup errors fail tests. [Linux network namespaces](https://man7.org/linux/man-pages/man7/network_namespaces.7.html), [PID namespaces](https://man7.org/linux/man-pages/man7/pid_namespaces.7.html), [unshare](https://man7.org/linux/man-pages/man1/unshare.1.html).

Actual local Linux synthetic observation: distinct namespaces, only lo visible, two live original pidfds before the deadline and both signaled exit afterward; unchanged parent namespace, EOF and launcher wait observed. Three standalone repetitions plus documentary test succeeded. Early exploratory attempts exposed unavailable /proc task children view and empty route-table view in this environment; fixed evidence uses independently checked status ancestry instead and explicitly does not equate empty route observation with policy completeness. No hard kernel deadline (creation, scheduling and proc calls can delay supervision), Windows isolation, complete no-egress proof, filesystem sandbox, or trusted package/loaded-module custody claimed. User namespace root is scoped, not a hostile-code containment guarantee. Absolute provider/owner authorization flags remain false. Hosted Linux capability/result pending; Windows tests exercise inert refusal only. Next establish comparable disposable Windows OS-enforced egress denial and process-tree cleanup/deadline evidence, independent package/toolchain reference, then owner readiness under fresh approval. Windows Restricted execution policy unchanged. No provider profile, login, FTPS catalog, raster, OneDrive or Sentinel authority granted. No automatic progression across private or production gates.

Preflight from `916a9ff97497bbfab8e4985cb488e9658f48813b`: 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing observed lists. Preserve main handover; no auto-merge.

Local Linux verification: documentary 17/17 (2.879 s), broad FTPS 293/293 (52.328 s), Python compilation PASS. Both suites emitted namespace_deadline_cleanup_observed. Test SHA-256 c6ab873dae0209a87d5fbf45c716557c7fe6743b6f8ac30b47c5fbdbef9d3819. Hosted Linux capability pending.

### 2026-12-22 — PR #2109 hosted optional namespace capability refusal correction (HOLD)

Original PR head `2d6f6c31ce8bf5c85b4084363c3e358041fe1cf2` had Windows and UI success, but [Sentinel Linux synthetic job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51159869995/job/158002008541) and [Snapshot worker 1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51159870064/job/158002190203) failed the same documentary identity at the pre-dispatch optional namespace capability probe: unexpected namespace capability probe result. [Snapshot aggregate](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51159870064/job/158004105422) then refused the failed worker route as intended. Actual launcher return code/diagnostic was not logged; do not infer a specific AppArmor, uid_map or runner policy cause.

Correction: keep the strict recognized refusal class, and separately classify an ordinary exit 1 from the fixed capability probe with no stdout and stderr length <=4096 as `namespace_facility_probe_unconfirmed` if the exact diagnostic is not recognized. This is explicitly HOLD with both synthetic observation flags false, not a Linux isolation pass; no second probe, fallback, privilege escalation, or fixture dispatch. No raw diagnostic is logged. Unexpected exit code/signal, stdout, excessive diagnostic or output on success still fail. Successful capability probe still requires the complete actual independent namespace/ancestry/pidfd/deadline/cleanup witness; this path is unchanged. Expanded existing documentary tests cover known refusal, variant uid_map diagnostic (synthetic only), unknown text and silent refusal, unexpected output, oversized output, unexpected exit code, signal, and success with output. All refusal/error cases assert no fixture dispatch and one probe. Existing CI routes, test identities and Windows/owner/provider gates unchanged.

Updated source SHA-256 `c609e1f3e77dff03912d2ed39e0aeff48ad5aa23354df4e3408067647ccceb19`; documentary test SHA-256 `75be9c23506f53cfdaf82c15e82cd2cf2bf2517d276b2ea5999396662ec81d89`. No merge until fresh CI; a hosted unconfirmed result cannot substantiate actual Windows isolation, hard OS deadline or production readiness.

Local verification after correction: documentary 17/17 (2.876 s), broad FTPS 293/293 (50.118 s), Python compilation PASS. Both suites still emitted namespace_deadline_cleanup_observed. Hosted retry pending.

### 2026-12-22 — Windows suspended AppContainer token candidate (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2109 verified merged `5fdc0860f0d4c7ca46801483d7d705e07c13cc2b`, corrected head `75ec7bfc75cd97fc5be3069a1bf33dbca9abf8aa`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51161336849), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51161336696), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51161336676) success; Windows parallel and aggregate success, serial skipped. [Linux synthetic job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51161336849/job/158007116820) documentary identity passed and emitted namespace_facility_probe_unconfirmed, actual_windows_isolation=held, hard_os_deadline=held. Hosted Linux capability remains unconfirmed; local Linux real synthetic namespace result retained, not extrapolated to Windows.

New `scripts/sentinel_reference_laser_windows_appcontainer_fixture.c` SHA-256 `3c3ea8951f7a431707e76fb627012ba1bd3e83cd98b0d187713fa7b99b02d199`. Fixed plan and owner refusal on all platforms; actual candidate only with GITHUB_ACTIONS=true, RUNNER_OS=Windows and RUNNER_ENVIRONMENT=github-hosted from existing runner environment. These are execution-route guards, not independent runner trust attestations. No self-hosted or owner run. Create a GUID-named synthetic AppContainer profile with zero requested capabilities, and attempt a fixed SystemDirectory whoami.exe process with CREATE_SUSPENDED, no command arguments, no inherited handles and an empty environment. The child is NEVER resumed. Parent independently verifies TokenIsAppContainer, matching actual TokenAppContainerSid and zero TokenCapabilities count, and job-object membership. Process termination via private kill-on-close job (or direct owned-process handle when assignment was refused), bounded wait, expected termination code, bounded job active count zero, checked handle release and DeleteAppContainerProfile of only the profile explicitly created by this invocation. Positive receipt only after checked cleanup. No deletion of a pre-existing or unconfirmed profile. Known facility refusals remain HOLD with false observation; unexpected API/cleanup errors fail tests. Outer capture deadline is observational, not hard OS guarantee; abrupt runner termination could prevent profile cleanup. This candidate intentionally modifies only its transient per-app profile on the disposable hosted Windows runner, not network/ACL/loopback/host policy, owner files, Python, certificate stores, credentials or provider traffic. No socket or connectivity probes. Test retains existing identities and routes; Linux compiles inert plan/refusal path only. [AppContainer launch](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer), [security capabilities](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-security_capabilities), [token information](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ne-winnt-token_information_class), [profile deletion](https://learn.microsoft.com/en-us/windows/win32/api/userenv/nf-userenv-deleteappcontainerprofile), [runner variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables).

Actual Windows compiler, profile operations, token check and cleanup pending hosted CI. A zero-capability token is not complete no-egress proof, loopback exemption/WFP policy census, running process-tree containment, package provenance, or independent hard deadline. Next establish actual Windows facility result and, if successful, separately review bounded execution of a fixed harmless contained child and independent egress-denial evidence (no provider request). Independent package/toolchain reference and owner readiness remain gates. Windows Restricted execution policy unchanged; no fresh owner approval, provider profile, login, FTPS catalog, raster, OneDrive or Sentinel authority. No automatic progression across private or production gates.

Preflight from `5fdc0860f0d4c7ca46801483d7d705e07c13cc2b`: 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing observed lists. Preserve main handover; no auto-merge.

Local Linux verification: documentary 17/17 (2.920 s), broad FTPS 293/293 (53.044 s), strict GCC Linux plan/refusal and Python compilation PASS. Test SHA-256 c183f2fcaacd069ac2414cf411e6b91cf5821e062f5dab772bf1fa403840598c. Actual Windows candidate pending.

### 2026-12-22 — PR #2111 hosted AppContainer refusal and diagnostics correction (HOLD)

Original head `2c226c1a53363fc65124e7672bac32d6abab8798`: UI and Snapshot success; [Sentinel Windows shard 0](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51163462963/job/158014765901) compiled the candidate and then failed the documentary identity because the actual hosted invocation returned fixture_error/exit 1, all authority and observation flags false, child_resumed=false. The fixture did not report the failed stage/status. [Windows aggregate](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51163462963/job/158016699896) correctly refused the unsuccessful route. Linux synthetic and Windows shard 1 succeeded. No basis to infer a specific Windows API error or that a profile/process was successfully created.

Correction: retain fixed stage and numeric Win32/HRESULT diagnostics only. A failed optional profile creation with FAILED(hr) and no returned SID is profile_unconfirmed (no ownership assumed and no deletion attempted). A failed capability-attribute update, suspended launch, job assignment/membership query or token query with a nonzero Windows error is a specific unconfirmed outcome, not a proof of containment. A successful query showing a non-AppContainer token, mismatching SID or nonzero capabilities is a distinct token_contract_rejected HOLD, not a successful witness; child never resumed and any owned process/profile must still pass cleanup. This changes negative capability outcomes from hard CI failures to explicit non-authorizing feasibility results, not an isolation test pass. Contradictory/malformed query results, invalid profile SID, zero-error API refusal, internal setup failures, bad cleanup and other unexpected errors remain hard failures. No retry, bypass, relaxed capability or unsuspended launch. Token buffers now validate minimum returned length and checked failure cleanup. Actual positive witness remains contingent on matching token, zero capabilities, job membership, process termination and owned-profile deletion. Hosted token outcome, stage and numeric status logged only, without raw SID, profile name, path or diagnostic strings. Actual original failure stage remains unknown; fresh Windows CI required.

Updated C source SHA-256 `ee19c1d858317fb8ba13e0764e73ae5af8eaaa093cf9c0407531f6a8201e623d`; test SHA-256 `400c82f57d3e333531ae1dc928c0aa6838377f35c4597623e5e28b714b483db3`. Existing test identity/route and safety gates unchanged. No policy changes, owner execution, network probes or provider authority. All actual isolation/deadline/production flags remain false.

Parallel main merge #2110 `2c5d3afc85cb334a9e1e9516b81e17bb09da51a2` updated shared handover and three property documents. Both handover variants verified exact append-only relative to prior main `5fdc0860f0d4c7ca46801483d7d705e07c13cc2b`; preserve entire latest main followed by FTPS append and this correction. Main test, attributes and FTPS runbook unchanged relative to prior base. No removal of property changes; merge main into existing PR branch without force-push.

Local verification: documentary 17/17 (3.290 s), broad FTPS 293/293 (51.955 s), GCC Linux plan/refusal and Python compilation PASS. Actual Windows retry pending.

### 2026-12-22 — suspended Windows AppContainer parent environment hypothesis (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2111 verified merged `4b2eb276d40a5255d45939c803b68aefeb562492`, corrected head `8e559c32504088c5b4bbd2b79081f3a37ac7e174`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51165377333), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51165377253), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51165377088) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51165377333/job/158021272629) documentary identity passed and emitted launch_unconfirmed stage=process_create status=203 child_resumed=false actual_isolation=held hard_os_deadline=held. Thus profile creation and startup attribute/job setup were reached before CreateProcessW refused; no positive token observation. Code 203 is ERROR_ENVVAR_NOT_FOUND ([Microsoft system error codes](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-)). Microsoft associates LOCALAPPDATA with AppContainer profile storage ([AppContainer launch](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer)); an independent public GitHub-hosted [reported bisection](https://github.com/Convira/convira-sandbox/issues/1) of a similar launch error supports a caller LOCALAPPDATA hypothesis. Neither proves which variable this runner needs.

Test-only single-variable comparison against prior hosted witness: after strict existing GitHub-hosted gate, add only a syntactically bounded absolute drive-form LOCALAPPDATA from that runner's environment to the previous fixed parent fixture environment. No inherited whole environment, no USERPROFILE/APPDATA/token/secret forwarding, no new filesystem reads or path resolution, no path values logged; reject missing/invalid/ambiguous path forms or unexpected base keys, emit explicit localappdata_unconfirmed without dispatch. This is syntax validation, not drive/provenance attestation. Artificial positive exact allowlist check, invalid path/flag/extra-key refusals and original base nonmutation checks execute in existing documentary identity. The previous native source stays byte-identical (SHA-256 `ee19c1d858317fb8ba13e0764e73ae5af8eaaa093cf9c0407531f6a8201e623d`), child still receives explicit empty Unicode environment and never resumes; same profile/attribute/job/token/cleanup checks, same bounded capture, no second attempt or fallback. New log marks localappdata_only_extension=true without value. Existing unconfirmed/negative/positive distinction remains. Future hosted outcome determines whether this hypothesis is supported; if status 203 persists, review explicit child environment separately before any new candidate. No workflow/identity changes, ACL/network/loopback changes, owner execution, credentials, actual provider request or authorization.

Parallel #2112 verified merged `898ca7d034be1a7a78c87b08af9e9815d1a9a0d0` before publication. Fresh preflight from that main: FTPS test/source/runbook unchanged, shared handover preserved, 23 observed open PRs with 9 historical handover-only overlaps and no other target overlap or missing observed lists. No auto-merge. Windows Restricted execution policy unchanged. All production and actual isolation/deadline flags remain false. Next actual suspended token observation and cleanup before separately reviewed contained execution; independent toolchain provenance and owner prerequisites remain gates.

Local Linux verification: documentary 17/17 (2.877 s), broad FTPS 293/293 (52.394 s), Python compilation PASS; actual Windows hypothesis pending. Updated test SHA-256 4b8d0c043bfb63766c539086f5e9f64b5b44c40eb06e6f2833097b057b9e8c9e.

### 2026-12-22 — suspended Windows AppContainer owned-profile child environment hypothesis (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2113 verified merged `6c3f926f4e0a591eb4ae5e235e01fb178e61203a`, head `10fda546c3d808985b0de843a7447930825eb46f`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51167153275), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51167153309), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51167153461) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51167153275/job/158027423688) documentary identity passed and emitted localappdata_only_extension=true child_environment=empty, launch_unconfirmed stage=process_create status=203 child_resumed=false actual_isolation=held hard_os_deadline=held. Parent LOCALAPPDATA extension alone did not resolve ERROR_ENVVAR_NOT_FOUND. No positive token observation or running child.

Next single-variable hypothesis: retain prior fixed hosted parent environment and use a separate explicit Unicode child block with only LOCALAPPDATA obtained through GetAppContainerFolderPath for the SID of the uniquely created, owned disposable profile (ConvertSidToStringSidW). No synthesis from arbitrary caller path, no full inherited environment, no USERPROFILE/APPDATA/TEMP/TMP addition, no raw SID or folder log. Profile path retrieval and SID conversion are bounded output-use and checked refusal; API strings released via CoTaskMemFree/LocalFree. Syntactic absolute drive-path validation, 512 character bound, no UNC/device/relative/ambiguous path, controls or expansion; zeroed 528-wide-character buffer, exactly one name/value entry and double NUL. Syntax is not physical-path provenance. New fixed portable --environment-fixture compares exact artificial block, zero tail, 13 negative cases and maximum/oversize boundaries without Windows calls. Linux compiles plan/refusal/layout only. Known API refusal and rejected profile environment stay HOLD without launch; unexpected result or cleanup error fails. Existing same-host parent allowlist, fixed system child, CREATE_SUSPENDED, no ResumeThread, no handle inheritance, zero capabilities, token/job checks, checked termination and owned-profile deletion unchanged. No retry, arbitrary command, ACL/firewall/loopback changes, socket, owner execution, credentials, actual provider requests or authority. See [Microsoft profile local folder API](https://learn.microsoft.com/windows/win32/api/userenv/nf-userenv-getappcontainerfolderpath) and [AppContainer profile environment](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer). These support the hypothesis, not proof this fixes status 203. If still refused, distinguish folder API vs launch status and review documented remaining profile variables instead of inheriting all host variables.

Updated C source SHA-256 `7657ebe6753612c415728827685a72e1324dd1bf5113f27507f4bde46edc84d0`; documentary test SHA-256 `e0a9b30a9d0d91abc390a5e24d1ccd3ae0689807eeda09d867977e87ff55cc75`. All authorization and actual isolation/deadline flags false. Actual Windows compile/API/cleanup pending. No new test identities or CI routes. Next positive suspended token witness prerequisite for separately reviewed contained execution; independent toolchain provenance and owner prerequisites remain gates. Windows Restricted policy unchanged. No automatic progression across private/production gates.

Local Linux verification: documentary 17/17 (3.751 s), broad FTPS 293/293 (53.840 s), GCC strict C17 portable environment layout and Python compilation PASS. Actual Windows candidate pending; publication held for #2114 shared handover overlap until new preflight or explicit alternate documentation approval.

Publication preflight after #2114 merged: main `84adb454524b4d7dcf8ccb33a3c2aea224031cb0`. Native fixture, documentary test and FTPS runbook unchanged relative to prior main; latest shared handover preserved. 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing observed lists. Local candidate source and prior test results rechecked unchanged. No auto-merge.

### 2026-12-22 — suspended Windows AppContainer success and bounded fixed self-child exit candidate (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2115 verified merged `1bd4dee4296048cfa4e89202452cc8e371548a5a`, head `b3a2b252d69fd2869dd77d735bee00ef6e8516a8`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51170806525), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51170806434), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51170806756) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51170806525/job/158039957707) documentary identity passed and emitted localappdata_only_extension=true child_environment=owned_profile_localappdata_only, suspended_zero_capability_token_observed stage=observed status=0 child_resumed=false actual_isolation=held hard_os_deadline=held. This is first actual hosted suspended token witness: matching owned AppContainer SID, zero capability groups, job membership, process termination and checked owned-profile cleanup per fixture. Earlier status 203 no longer occurs in that observation; single observation not a general Windows guarantee.

New separate hosted-only --execute-fixture route, gated in documentary test on fresh positive suspended witness. New owned GUID profile each invocation, same bounded profile-only environment and no inherited handles; fixed current fixture image from GetModuleFileNameW with literal --contained-child, never user-supplied path or commands. Inert child main branch only returns 61 without reads, writes, probes or output; local portable child exit verified. Child starts CREATE_SUSPENDED, job assignment/membership and actual AppContainer token SID/zero capabilities verified again in its own invocation. Only then ResumeThread once with prior count required 1, bounded WaitForSingleObject 2000 ms; natural expected exit 61, zero active job processes, checked handle release/profile deletion required before positive bounded_zero_capability_child_exit_observed. On deadline, terminate owned job, wait and verify exit 73; rejected result stays HOLD, unexpected or cleanup failures fail. Separate suspended system whoami witness remains NEVER resumed. No ACL modifications to permit fixture image execution; access denied/refusal remains unconfirmed and no fallback. Source image SHA-256 before/after observed by test, not independent provenance. [ResumeThread semantics](https://learn.microsoft.com/en-us/windows/desktop/api/processthreadsapi/nf-processthreadsapi-resumethread), [WaitForSingleObject](https://learn.microsoft.com/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject). Process creation and scheduling are not a hard OS deadline; no actual egress probe or WFP/loopback observation, no comprehensive containment proof. Child/runtime execution only hosted, no user/owner data, no credentials, no provider connection, no firewall/ACL/certificate/policy changes. All actual isolation/deadline and authorization flags false. No new test identities or CI routes. A positive bounded exit witness would support next separately reviewed independent egress-denial check, not production readiness.

Updated C SHA-256 `fa6c83fbf52069739c75dd6b812e8fd596da19b935fa03632b563d05379cf179`; test SHA-256 `26da987067b1c1256620d29494a2dfd0e7afbf1b481906f41f0497600fbde509`. Actual hosted Windows compile/execution pending. Independent toolchain/package provenance, Windows hard deadline and owner readiness remain gates. Restricted execution policy unchanged. No automatic progression across private/production gates.

Local Linux verification: documentary 17/17 (3.267 s), broad FTPS 293/293 (52.835 s), strict GCC C17 build and inert child exit 61/no output, Python compilation PASS. Actual Windows candidate pending. Publication held for #2116 until verified merged and fresh preflight, per owner choice.

Publication preflight after #2116 merged: main `d9f9e737cc4aaf29f8cc6c703e6d4c4f2c74ab4b`. Native fixture, documentary test and FTPS runbook unchanged relative to prior main; latest shared handover preserved. 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing observed lists. Local candidate source and prior test results rechecked unchanged. No auto-merge.

### 2026-12-22 — bounded AppContainer child exit verified and independent loopback-denial candidate (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2117 verified merged `3f29425b82c74c0c9203fb2fd2aaea32aea6b147`, head `7345d0b962a3c838738e967da30837e6e0353a22`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51173093409), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51173093398), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51173093379) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51173093409/job/158047897258) documentary identity passed and emitted suspended_zero_capability_token_observed stage=observed status=0 child_resumed=false, then bounded_zero_capability_child_exit_observed stage=execution_observed status=0 child_resumed=true; actual_isolation=held hard_os_deadline=held. This is first actual hosted bounded inert child execution, expected exit 61, checked job/profile cleanup. No actual network-denial proof yet.

Next distinct hosted-only --loopback-fixture route gated by both fresh suspended and bounded-exit witnesses. Independent Python observer binds exclusively to literal 127.0.0.1 and port 0, verifies listener reachability from normal host token before and after the child with bounded TCP connections that exchange zero application bytes (no DNS), verifies each accepted control peer against its original socket, closes all sockets. Native parent passes only the validated decimal ephemeral port to the same fixed image, creates new owned profile, zero-capability token and private one-process job, no inherited handles, verifies actual owned SID and capabilities before one resume. Child additionally checks its own AppContainer and zero capabilities before a single AF_INET TCP connect to literal INADDR_LOOPBACK with nonblocking select/SO_ERROR <=500 ms, no send/read/data. Only connect permission denial WSAEACCES maps to fixed exit 64; successful connect maps 65, other socket errors/timeouts 66 and cleanup/token errors 67. Parent retains existing 2 s wait + checked kill/cleanup, positive or negative loopback result only after cleanup. Independent listener must not accept a child connection for permission-denied witness; a reported success must correspond to an accepted connection; contradictions fail. No external address, DNS, raw port logs, credentials, private paths, provider connection, policy/firewall/ACL/exemption change, or fallback. New portable port parser exact bounds/invalid fixtures; owner and malformed routes refuse. [Winsock WSAEACCES](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2), [AppContainer loopback exemption API](https://learn.microsoft.com/en-us/windows/win32/api/networkisolation/nf-networkisolation-networkisolationsetappcontainerconfig) (not invoked).

A successful denial would evidence only this specific IPv4 loopback path on this runner, not external IPv4/IPv6 egress, WFP policy, all network routes, production isolation, hard OS deadline or toolchain provenance. Unconfirmed or allowed outcomes remain HOLD; no automatic progression. No provider actions, owner execution or changes to Restricted execution policy. New C SHA-256 `7fec2655563a3411e1d9ab01b56a3138746cbec2a21feba87c439e5da5a0f821`; test SHA-256 `0124d03802c9cd82316f90b83b168e66b5bc3004335e950665626657ec08e69a`. Existing test identity/CI routes unchanged, actual Windows compile and loopback outcome pending. Independent toolchain/package provenance, actual Windows isolation/deadline and owner readiness remain gates.

Local Linux verification: documentary 17/17 (2.922 s), broad FTPS 293/293 (49.530 s), strict GCC C17 portable port fixture and Python compilation PASS. Actual Windows compile/API/loopback pending. Preflight from `3f29425b82c74c0c9203fb2fd2aaea32aea6b147`: 23 observed open PRs, 9 historical handover-only overlaps, no other target overlap or missing observed lists. Preserve latest handover; no auto-merge.

Renewed preflight after #2118 merged: main `6b4d6a7a8a026e1b774870792406104a6ca6a9de`; original C, test and runbook inputs unchanged; latest parallel handover retained in full. No new or changed open PR heads since prior census. No auto-merge.

### 2026-12-22 — AppContainer loopback outcome qualified; fixed diagnostic stage vocabulary (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2119 merged `6a4913eaede9eecb694c98df955bbd809672b7cf`, head `777c7ec5de5bebe58859f009b3cfd2c410e7528e`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51175780179), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51175780216), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51175780682) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51175780179/job/158057181688) documentary identity emitted suspended and bounded fixed-child witnesses, then `loopback_probe_unconfirmed stage=loopback_result status=66 listener_prepost_verified=true accepted=false actual_isolation=held hard_os_deadline=held`. No connection observed, but explicit connect permission denial NOT established. Same job retained same-toolchain repeat-build witness, static dependency and egress indicators (provenance/no-egress held). [Hosted Linux job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51175780179/job/158057052758) emitted `namespace_facility_probe_unconfirmed`; distinct local Linux namespace witness remains qualified, not transferable.

Before composing isolation evidence, localize the ambiguous 66 without enlarging the probe: exactly the same hosted-only, owned zero-capability token/job, one literal IPv4 loopback connect, independent listener pre/post controls, unchanged 500 ms select and parent deadline, checked disposal. Fixed child results now distinguish Winsock startup/version (68/69), socket creation/nonblocking setup (70/71), wait timeout/error (72/73), SO_ERROR query/readiness inconsistency (74/75), refused/timed-out connect (76/77), other immediate/deferred connect errors (66/78). Only explicit connection WSAEACCES retains denial 64; successful connect 65 requires independent acceptance. Cleanup/token failure 67 and all unrecognized exit codes remain fixture errors. No raw socket errors, port, paths, external hosts, DNS, policy changes, exemption or fallback. New portable exhaustive exit-code mapping 0–80 and maximum 32-bit unknown; independent Python receipt expects exact status for each closed stage. All statuses other than observed connect denial/success are not positive network evidence. [Winsock startup](https://learn.microsoft.com/en-us/windows/win32/api/winsock2/nf-winsock2-wsastartup), [select and SO_ERROR](https://learn.microsoft.com/en-us/windows/desktop/api/winsock2/nf-winsock2-select) reviewed.

Local Linux verification: documentary 17/17 (3.313 s), broad FTPS 293/293 (52.614 s); strict portable C17 result fixture and Python compile passed. C SHA-256 `b0cbe2b472972f64ad705cefb44119522a73afe6705c589c20a371c2ea108817`; documentary test SHA-256 `7c9ca35b7a2f20ce6ade4d0e048b62696daaddcd0d6019ef54966d2143e6b9da`. Existing test identity/CI routes unchanged; actual Windows compile and diagnostic result pending. No owner action or change to Restricted execution policy; actual full network isolation, hard OS deadline, independent provenance, provider profile/credentials/authority and fresh owner consent remain HOLD. No directory listing or raster acquisition.

Renewed preflight after #2120 and #2121 merged: main `88264bfe868368c3d74a79b83834d6ce388c5db4`, source, test and FTPS runbook inputs unchanged from #2119; candidate hashes rechecked; latest shared handover preserved in full (including parallel changes); 23 observed open PRs, no new or changed heads since last preflight. No auto-merge.

### 2026-12-22 — socket creation outcome localized; closed socket-error categories (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2122 verified merged `ea8e4655ea094881530f3a818bf4a69f78dbf38e`, head `4a78f1dd1745f55deebb2452cb25bc0ac9ba0c7f`; [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51178527238), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51178527302), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51178527425) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51178527238/job/158066715418) documentary identity emitted `loopback_probe_unconfirmed stage=socket_create status=70 listener_prepost_verified=true accepted=false actual_isolation=held hard_os_deadline=held`; suspended and fixed-exit witnesses positive, same-toolchain repeat-build positive qualifier, static egress indicators remain non-proof. Socket creation failed, so the fixed connect call was not reached. [Hosted Linux job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51178527238/job/158066616879) `namespace_facility_probe_unconfirmed`; local namespace witness remains independent and qualified.

Preserve the exact hosted-only one-attempt route, owned zero-capability token, closed environment, original socket triple, same literal IPv4 loopback, independent host listener controls and checked job/profile/socket cleanup; no modification to AppContainer policy, environment or dependencies. On INVALID_SOCKET read WSAGetLastError immediately and map only to fixed exit classes: 79 access denied, 80 subsystem network down, 81 unsupported address family/type/protocol, 82 resource unavailable, 83 not initialized, 84 operation in progress, 85 invalid argument, 86 provider unavailable; 70 any other error. Raw codes never emitted. Numeric Winsock constants checked against Windows headers; portable table exercises named categories plus unknown/connection-error cases and parent exit mapping across 0–88 and maximum DWORD. Independent Python receipt enforces exact stage/code and no accepted connection for all pre-connect failure stages. A socket access denial is not a connect permission-denial witness or proof of policy source; all eight categories and unknown remain HOLD. Only previous explicit connect denial 64 or successful connect 65 retain their original semantics. [socket](https://learn.microsoft.com/en-us/windows/win32/api/winsock2/nf-winsock2-socket) and [Winsock errors](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2) reviewed. No external traffic, DNS, application bytes, private paths, raw port, policy/exemption change, or fallback.

Local Linux verification: documentary 17/17 (3.018 s), broad FTPS 293/293 (52.320 s); strict portable C17 result fixture and Python compile passed. C SHA-256 `6ec057f8794fde1f6972da14f0bfa74c1e745f1b11a4ffc987a2cd0527275f84`; documentary test SHA-256 `557933f881d88647f6c75514565db1fd4d9014813f71f3cdda4ec25a562b370f`. Existing test identity/CI routes unchanged; hosted Windows compile and diagnostic result pending. Next consolidate the qualified evidence and gaps: no automatic claim of full egress isolation or hard OS deadline, independent toolchain provenance still HOLD. Any further change of isolation design must be separately reviewed; no owner execution, execution-policy change, provider service profile guess, credentials, listing, or raster acquisition. Preflight main at merged #2122, 23 observed open PRs, no changed/new heads since initial census; latest handover preserved, no auto-merge.

### 2026-12-22 — qualified isolation evidence checkpoint and next readiness decisions (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. PR #2123 merged `77e9578be63c01dba333937520b5cc15c77c4a6b`, head `7b2ec48705e47b1626a6466d50578cffdc244da5`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51180130411), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51180130291), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51180130279) success. Parallel Windows and aggregate success; serial skipped. [Exact Windows documentary job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51180130411/job/158072278855) all 17 documentary identities passed and emitted `loopback_probe_unconfirmed stage=socket_provider_unavailable status=86 listener_prepost_verified=true accepted=false actual_isolation=held hard_os_deadline=held`. Code 86 groups fixed Winsock-provider initialization/version/procedure-table errors; cannot identify which one, underlying cause, or a network policy. The socket creation failed before connect; no child connection accepted. Earlier #2119 (66 unspecified), #2122 (70 socket_create) and #2123 (86 provider class) are consistent diagnostic narrowing, not three independent denial witnesses. Do not retry with broadened environment, different socket API, capability, exemption, policy or token. Close the diagnostic **work item** as qualified, not the network-isolation gate. No further micro-diagnostics without a separately justified design decision.

| Evidence seam | Observation and scope | Remaining readiness gate |
| --- | --- | --- |
| Native bounded file identity/read and process jobs | Same Windows job: guarded composition ancestor handles held, same-handle metadata before content, wrong ID/hardlink/short-size/collision refused, fixed 4096 bytes, second job refused, jobs empty and handles closed; independent receipt strict binding, stdout/stderr overflow and direct deadline refused, cleanup. | Synthetic files only; actual physical residency, complete dependency custody and independent hard OS deadline HOLD. |
| Windows token and fixed process execution | Same job: suspended zero-capability token observed; separately bounded fixed child exit observed, resumed=true, status=0. | No full isolation, policy provenance or egress proof; no transfer to private owner environment. |
| Windows IPv4 loopback | Host controls succeeded before/after; socket provider unavailable, accepted=false. No connect reached. | No explicit connect permission-denial proof; no IPv6, DNS, external addresses or all-route proof. |
| Linux disposable namespace | Earlier local distinct namespace/PID identities, loopback-only kernel view and original pidfd cleanup observed. [Latest hosted Linux job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51180130411/job/158072172784) namespace_facility_probe_unconfirmed. | No transferable hosted/Linux/Windows or hard OS deadline proof; no full filesystem isolation. |
| Build and dependency provenance | Same Windows job: same-toolchain bytes equal, timestamp zero, compiler/reference imports match; repeat digest `9715650558fe0fdf4f49e9ce6c883e93a29fa6a3060354ba76fc21a582bec7a9`; ordinary PE imports parsed, zero named network/dynamic-loader indicators in three guarded-reader variants. | Static ordinary-import census and reproducibility on same toolchain do not establish independently authenticated distribution/loaded-module provenance, complete egress restriction, or owner binary trust. |
| Private Windows and trust runtime | Prior owner preflight stopped at Restricted execution policy; downloaded package checked, no private census result. Previous one-shot not reusable; no approved new run. | Exact local runtime/package/certificate prerequisites and new scope-specific consent HOLD. No policy bypass/change. |
| Service and data authority | No FTPS provider contact, credentials, directory listing or raster acquisition in these native fixtures. Prior metadata intents separate. | Independently verified service mode, host/port, TLS/trust policy, permitted catalog/account scope, terms, secret custody, separately reviewed live intent and fresh owner approval HOLD. |

Decision: all operational flags remain false. Stage 7.7b.3c is **documentary checkpoint only**; isolation/provenance readiness is not passed. Preferred next design evaluation: a separately reviewed disposable execution boundary with independently enforced no-egress and bounded full-tree cleanup, trusted reference inputs and actual evidence collection outside the target process; establish platform feasibility and evidence retention before any dispatch. Existing Linux local and hosted Windows results guide design but do not qualify an alternative automatically. If that boundary is unavailable, record HOLD rather than weakening checks or reverting to the owner machine. A synthetic rehearsal must use only harmless fixed inputs, no provider or owner files, no credentials and no policy relaxation. Independent provenance requires a separately sourced/reviewed versioned distribution reference, verified package/signature or authenticated digest, fixed recipe/source pins and bounded runtime dependency custody; self-comparison and historical same-host hashes are not proof. Independent reviewer and approved environment remain unassigned.

Next development order:
1. Prepare a documentary-only feasibility and acceptance checklist for independent runtime provenance and disposable enforcement (7.7b.3c follow-up). No execution, installs, policy changes, procurement or transfer of authority. Separate positive control, negative-control rejection, bounded full-tree exit and cleanup, observable enforcement, unconfirmed outcome handling and exact commit-bound evidence must be specified before any trial.
2. In parallel, prepare 7.8 **offline documentary design only** for certificate/trust and private readiness: list required authorities/identifiers, review fixed file roles/limits and prior stop, define evidence and refusal conditions; do not touch the private PC, trust stores, credentials or execute Python. Do not reuse the consumed approval or alter Restricted. Actual private checks remain HOLD until the environment/provenance gates and fresh narrowly scoped approval are met.
3. Stage 8 service-profile documentary requirements may be clarified from independently authenticated provider documentation without live service requests, credential entry or speculation; actual credentials and approved live operations are separate gates.
4. Only after those gates and separate approval: 9 catalog inventory, 10 bounded Luleå pilot, 11 verified private archive, 12 independent Sentinel quality/coverage validation (reference labels remain unestablished), then 13–17 model, integration, coverage, updates and release. No automatic progression.

This is a documentation-only reconciliation; no code, workflows or tests changed, no new local/hosted test claim. Last local tests from #2123 were documentary 17/17 and broad FTPS 293/293. Main `77e9578be63c01dba333937520b5cc15c77c4a6b`, 23 observed open PRs, no new/changed heads in renewed preflight. Existing handover and runbook contents retained in full, append only; no auto-merge.

### 2026-12-22 — synthetic disposable readiness review packet and documentary parallel tracks (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. #2124 merged `1b27cb22e94eb89a6576a9d6b3887c258df7a067`, head `95ed7879d476ce793b2b129d0e984b6675b3c6f4`, applicable [UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51181561960) success; documentation-only route, no Sentinel CI for this PR claimed. #2123 actual socket_provider_unavailable remains qualified, no full isolation or provenance.

New inert [review packet](../scripts/sentinel_reference_laser_disposable_review_contract.py) models a candidate disposable guest without any real VM, execution or trust operation. The fixed synthetic manifest/package/artifact bytes are bounded and exact; distinct reference-reviewer, executor and external-observer roles, exact review/run IDs and matching digests, reference review before execution, no attached guest network/shared paths/owner data/credentials/provider contact, external controls before and after, negative control, normal/stall whole tree empty, outer deadline action, outside evidence retention and disposal required. Bounded synthetic readiness/action/empty/disposal ordering, 1000 ms fixture action-window and 10 s total fixture bound only; not a hard OS guarantee. Reject missing/extra/type-changed/mixed-run/self-observer records, wrong bytes and late/reversed/ambiguous times. Source SHA-256 `c30c2acc8a1efc3fcc7f0a43fd311021c7de333597cf66745268416d1cb3b94c` pinned and LF attribute added. Existing [documentary identity](../tests/test_sentinel_reference_laser_ftps_documentary_gate.py) extends offline assertions (test SHA-256 `e355a85425bb74b18109443beb1523ae8361892c6449b64dae98fd28e3005ce3`); socket/context/process/open calls guarded; CLI refuses owner route. Local 17/17 (2.985 s), broad FTPS 293/293 (53.249 s), Python compilation PASS. No CI identity/route change. Hosted verification pending. Exact synthetic completeness is not an authenticated reviewer, signature verification, environment feasibility or runtime provenance. All actual/operational flags false.

#### A — disposable enforcement and independently reviewed provenance (7.7b.3c)

| Before any trial | Required review and evidence | Refuse if |
| --- | --- | --- |
| Venue and authority | Identify actual host/environment, accountable operator and independent reviewer, permitted disposable workload, cost/access constraints, outer management boundary and destruction method. Select only after review; no procurement or install implied. | Unknown authority, employer/private data boundary, unreviewed host or unavailable outside controls. |
| Reference and build | Versioned publisher distribution and independently sourced authenticated digest/signature evidence; identify trust root/reference reviewer, explicit source revision and fixed toolchain/recipe; pin artifacts and required runtime dependency inventory before dispatch; compare after run. | Self-asserted or same-host historical hashes alone, unverified package/loaded modules, ambiguous recipe or drift. |
| Enforcement | Prefer guest with externally verified absence of guest network attachment and shared host paths, no credentials/data; capture authoritative configuration readback and independent outside observation. Design negative and positive controls on harmless synthetic input in an isolated test harness only; no external endpoint. | Cannot establish network/host boundary independently; no fallback to looser AppContainer or owner execution. |
| Deadline and cleanup | Outside supervisor not controlled by target; independent observation of normal exit and forced stop of fixed harmless stalled full tree, bounded evidence and verified disposal. Record monotonic times, failures and cleanup; no in-guest self-report alone. | Missing/contradictory time, unobserved descendants/disposal, unavailable supervisor or retention. |
| Review and handoff | Separate reviewer validates actual evidence, exact revision, limits and custody; explicit approval for each real trial. | Synthetic fixture labels, green CI, self-attestation or incomplete packet treated as authorization. |

Feasibility comparison (not a platform claim): hosted AppContainer remains qualified only; local Linux namespace rehearsal is qualified for the specific local setup only; an independently controlled disposable guest is the next design candidate, not an available or authorized execution environment. Actual platform choice, controls, budget and external reviewer remain unresolved. No automatic provisioning, network reconfiguration, policy relaxation or owner-machine probe. If feasibility fails, HOLD and reconsider design with owner rather than weaken controls.

#### B — 7.8 documentary certificate and private runtime readiness

Use existing trust/bootstrap policy and prior stopped #2006/#2078 record; do not start a new private run. Required future evidence: fixed local file roles, sizes/identity/residency and independently authenticated Python/Windows/crypto provenance; exact execution host and non-inherited environment; Windows native trust chain policy including distrust, intended usage and revocation semantics, hostname validation with no common-name fallback, same verified context and no test/custom CA or certificate override. Separate certificate inventory (if ever approved) from actual provider handshake; no production server certificate claim from fixtures. Any future private check requires independently reviewed exact intent/limits, verified package, fresh owner consent and non-bypassed execution policy. Previous attempt remains stopped, not reusable. No trust-store access, certificate import, Python start, secret read or provider request authorized.

#### C — 8 documentary service-profile readiness

Existing [product evidence](SENTINEL_LASER_PRODUCT_EVIDENCE_AND_LOCAL_PILOT_2026-12-20.md) and documentary gate record the earlier public-host/product observation, not current live confirmation or authorization. Still require independently authenticated direct provider statement for each of mode (explicit or implicit), exact port, relevant account scope and access mechanism, initial directory/MLSD and EPSV support, product-specific package terms and permitted use. Do not copy credentials into repository/chat, guess a port or mode, probe endpoints, reuse a historical approval, or mix legacy NH with newer tree-height access. Record documentary source/version and scope; actual login/listing must be a distinct consent-bound operation. Stage 9 catalog inventory, 10 Luleå pilot, 11 private immutable archive, 12 independent quality/Sentinel validation and 13–17 remain blocked for live operations; documentary design may progress without bypassing the gates.

Preflight at #2124 merged main `1b27cb22e94eb89a6576a9d6b3887c258df7a067`; 23 observed open PRs, no new/changed heads in renewed census. Existing documentary source input unchanged, new module path absent; latest shared handover and runbook retained. No auto-merge.

### 2026-12-22 — venue feasibility, offline Windows chain-policy receipt and provider questions (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. #2125 merged `82a34bed0fd01b3d14c0f1d556a9861b1fec03db`, head `db4d7de0c923455db914672fa8b482e9204a9b74`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51182664952), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51182664860), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51182664871) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51182664952/job/158081020438) extended documentary identity succeeded; residual loopback witness `socket_provider_unavailable status=86 listener_prepost_verified=true accepted=false actual_isolation=held hard_os_deadline=held` unchanged. The fixed disposable review packet is synthetic consistency only.

#### A — concrete venue shortlist (documentary comparison, no execution)

| Option | Documentary feasibility | Decision |
| --- | --- | --- |
| Hosted AppContainer and local Linux namespaces | Existing results qualified; not full external enforcement, independently authenticated runtime provenance or hard deadline. | Retain evidence; no repeated micro-diagnostic series. |
| Windows Sandbox | [Overview](https://learn.microsoft.com/en-us/windows/security/threat-protection/windows-sandbox/windows-sandbox-overview) excludes Home edition; [configuration](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file) documents networking and clipboard enabled by default, configurable. Reported owner PC is Home. | Not a candidate on reported owner PC. On a separately authorized supported host still requires independent external supervision, host integration and artifact custody review. No OS upgrade or policy change. |
| Separately controlled virtual Windows guest, e.g. VirtualBox | [Supported hosts/guests](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Introduction.html), [networking](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html) document a not-attached virtual adapter mode. | Preferred **design shortlist** because detached virtual networking and outside guest supervision align with current packet. Require actual authorized host/operator/reviewer, trusted hypervisor/OS/installation-media provenance, license/availability, disabled host integrations/shared data, all-adapter readback and independent cleanup/custody before any test. Not-attached is not by itself proof of all-route isolation. No install or use on owner PC authorized. |
| Azure VM | [Network overview](https://learn.microsoft.com/en-us/azure/virtual-machines/windows/network-overview) requires at least one NIC; [NSG filtering](https://learn.microsoft.com/azure/virtual-network/network-security-group-how-it-works) documents inbound/outbound filtering and default rules. | Does not satisfy current no-attached-network design. A separately reviewed policy-enforced alternative could be considered only with appropriate subscription/roles, explicit budget and independent effective-policy/control-plane evidence; no cloud provisioning or costs authorized. |

No platform selected, no VM or policy changes, no procurement. Next obtain availability/authority of an independent test host and reviewer; if unavailable, record HOLD rather than weakening the contract. The private Windows host is not substituted for an externally supervised disposable guest.

#### B — 7.8 offline chain-policy decision rehearsal

Official Microsoft [CertGetCertificateChain](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certgetcertificatechain), [CertVerifyCertificateChainPolicy](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/nf-wincrypt-certverifycertificatechainpolicy) and [CERT_TRUST_STATUS](https://learn.microsoft.com/en-us/windows/win32/api/wincrypt/ns-wincrypt-cert_trust_status) reviewed. Policy API TRUE means it could evaluate policy, not that it passed; require zero policy error and zero chain/element trust errors. Chain building and revocation are separate from SSL policy status. Offline candidate flags include cache-only URL retrieval, cached-only revocation, disable automatic root update and chain revocation excluding root (fixed numeric mask 0xC0000104). Cache-only does not imply fresh or complete revocation: unknown, stale, offline or revoked outcomes HOLD. No fallback or automatic network retrieval; flags are a design choice, not complete egress/OS proof.

New inert [fixed receipt rehearsal](../scripts/sentinel_reference_laser_windows_chain_policy_contract.py) uses a non-certificate synthetic leaf identifier, fixed fixture hostname, three artificial chain elements, strict server usage, explicit distrust observation, SSL flags zero, separate SAN DNS match/no CN fallback, same-peer leaf binding and cleanup, zero network/store modification. API success plus nonzero status, unknown/future nonzero trust bits, stale/missing revocation, wrong name/leaf, broadened flags, incorrect types and incomplete records rejected. No ctypes/native API, TLS context, store, socket, network or owner operation. Exact synthetic result always HOLD; real variable-length chain validation, revocation freshness semantics, SAN parsing and context/peer binding require separate reviewed design and actual consent. Code SHA-256 `afe64f574705b49ffbbd367f78867a62de66c5cb9b2c161ff5a6173c1b8a726b`; fixture source LF pin. Documentary test SHA-256 `d79d07e5409a533c2e73d8fd6a0c2aa0a21211d783e293f704d1943f81aa30fd`; local documentary 17/17 (3.406 s), broad FTPS 293/293 (52.379 s), Python compile passed. Existing CI identities/routes unchanged, hosted verification pending. Actual private PC check, certificate retrieval and provider handshake remain separately held; prior approval/policy stop unchanged.

#### C — stage 8 provider information recheck and unsent inquiry

Public [Skogsstyrelsen FTP information](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) rechecked as website documentation only on 2026-12-22. Newer tree-height raster and FTPS host described; legacy NH membership access separately described. Specific explicit/implicit TLS mode, exact control port, EPSV support, required data-channel session reuse, initial/product directory and precise terms/account scope for this limited project were not established by that page. Do not retain or repeat the publicly displayed access credentials, guess ports, derive service behavior from URL scheme, or request the FTPS endpoint. No contact sent.

Proposed nonsecret clarification to provider (draft only; send only under separate owner direction): For newer tree-height raster from laserdata skog, which FTPS TLS mode and control port are documented? Is EPSV supported, and is TLS data-session reuse required? What permitted initial/product directory and machine-readable listing method apply to the intended newer-tree-height-only access? Which product/package terms, rate limits and acquisition restrictions apply to a small Luleå pilot and private original archive? Is there an official versioned technical specification or contact guidance? Please do not send credentials in any response; agree a separate authorized credential channel if needed. No directory guess, login/listing, raster, or private PC operation. Distinct catalog approval and later pilot/archive/quality gates remain unchanged.

Preflight at #2125 merged main `82a34bed0fd01b3d14c0f1d556a9861b1fec03db`; 23 observed open PRs, no new/changed heads in renewed census. New module path absent; latest shared handover and runbook retained. No auto-merge.

### 2026-12-22 — OneDrive and Azure private archive target envelope (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. #2126 verified merged `1509fe01bc7d5404705606136d2e525dd7827b70`, head `1e3415ea97a276c00be785d83bb6ac978bba1826`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51184321992), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51184322166), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51184322096) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51184321992/job/158086798138) documentary identity passed; loopback still socket_provider_unavailable, not verification of policy denial or full isolation. No actual certificate chain or private trust-store validation, #2126 is synthetic.

Owner asked whether newer tree-height underlay can be downloaded to OneDrive or Azure (not a specific authorization to perform transfer). Official [Skogsstyrelsen FTP information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) confirms newer raster download description; [product description](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-tradhojd-laserdata-skog---produktbeskrivning.pdf#page=3) records generation 2 MRF/3 COG, 1 m pixels and signed 16-bit. No actual package dimensions or byte sizes inferred, no credential retained, exact service mode/port/scope/terms unresolved. Historical local root capacity floor owner-reported and consumed #1905; #1908 rounded personal cloud display planning-only, no fresh exact quota or identified target volume. Existing Lantmäteriet Azure container/identity/permissions are distinct and may not be reused for this product. No current Azure subscription, new container permission, storage budget or actual usable capacity asserted.

#### Recommended staged destination

| Route | Selection and acceptance |
| --- | --- |
| Local staging + private OneDrive | Preferred pilot if fresh exact capacity, private personal target identity and permitted scope confirmed. Keep transfer outside synchronization until complete, hash and validate, then separate approved create-only placement with independent complete sync/readback; no automatic hydration or overwrite. [Microsoft OneDrive limits](https://support.microsoft.com/sv-se/onedrive/restrictions-and-limitations-in-onedrive-and-sharepoint) document 250 GB per-file limit, not total available storage. Use conservative decimal 250,000,000,000 byte ceiling. |
| Local staging + dedicated private Azure Blob | Scale candidate only. Explicit separate resource/account/roles, private access, create-only generation and independent readback/hash, explicit allocated byte ceiling and reserve, budget including storage, transactions, reads/egress, retention/versions and applicable tier charges. [Azure standard storage scalability](https://learn.microsoft.com/en-gb/azure/storage/common/scalability-targets-standard-account) and [access tiers](https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview) describe scale and cost dimensions, not project quota/quote. Do not equate theoretical Azure limit with approved allocation or use another source's container. No direct cloud transfer, provisioning, spending or tier selection currently authorized. |
| Local-only fallback design | Only if separately selected and approved as a distinct intent; never automatic substitution upon quota/cost failure. Staging and immutable original plus working copy, no cloud writes. |

Preserve conservative capacity envelope for all alternatives: 3 x total declared original bytes local coexistence plus positive reserve, cloud route 1 x originals plus positive cloud reserve, independent transfer cap. No deduplication, decompression or temporary/raster working-set savings assumed. Azure cap is a hypothetical project allocation, not measured free bytes or price. Per-object manifest, verified complete source transfer, source checksum where provided, SHA-256, format/CRS/nodata/resolution, acquisition-date provenance, independent readback and separate analysis copy required before acceptance. No direct-to-sync partial files. A later cloud-to-cloud architecture needs separate review and approval, not automatic progression.

New inert [archive target envelope](../scripts/sentinel_reference_laser_archive_target_contract.py), source SHA-256 `f8d1fbb25746c6a80a5eb1df64a84528fc02bf423853bbdb991eff6b998fc34f`; fixed synthetic generation and canonical declared-size manifest/digest binding, explicit target route and no fallback, closed private fixture target shapes, 3x local and positive reserves, OneDrive exact quota/decimal per-file ceiling, Azure hypothetical allocation and cost ceiling with complete scope marker/currency, local-only alternative. No actual file, endpoint, path, account, quote or credential input. Synthetic status always HOLD, no authority. Negative cases include missing/substituted fields, size/manifest drift, zero/insufficient capacity, OneDrive cap +1 byte, Azure missing cost scope/over-budget; offline calls guarded and CLI owner route refuses. Existing documentary identity extended, test SHA-256 `cb192c5655628a24e986df7f59bb2738fc448455c51f1cb7c278b7fa9bde8afa`; LF source pin, no workflow/identity changes. Local documentary 17/17 (4.484 s), broad FTPS 293/293 (53.287 s), Python compilation PASS. Hosted verification pending.

Next: service-profile written clarification from provider (previous unsent questions; no secrets), choose exact one-shot listing scope and obtain separate owner approval after transport/security gates. Then settle one named Luleå original and actual declared size, exact fresh local and chosen private cloud capacity and separate destination-specific approval; first download to fixed verified local staging, then approved private archive and independent Sentinel evaluation. Documentary Azure/OneDrive planning may proceed in parallel, not live operations. Etapp 7.7c, 7.8, 8 operational HOLD; stage 9 catalog, 10 sample download and 11 archive require individually approved scope; stage 12 QA and 13–17 unchanged. Owner may choose to report coarse OneDrive aggregate quota separately; rounded displays not exact evidence. No re-run of consumed approvals, actual service calls, private PC operations, upload, download, account/role/container changes or spend.

Preflight main at #2126 merged `1509fe01bc7d5404705606136d2e525dd7827b70`, 23 observed open PRs, no changed/new heads in renewed census. New module absent, latest shared handover and runbook preserved. No auto-merge.

### 2026-12-22 — exact initial catalog evidence composition and provider clarification (HOLD)

Work-ID `SENTINEL-FTPS-NATIVE-ISOLATION`. #2127 merged `8bf39c50efb88f3668415856f29addc8b7385ac0`, head `09752726529b4e4934c6cf259998d2d708f58b5b`. [Sentinel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51187051448), [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51187051426), [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51187051431) success. [Exact Windows job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51187051448/job/158096425934) extended documentary identity passed; residual loopback socket_provider_unavailable status 86, listener pre/post verified, accepted false. Archive target envelope is synthetic, no actual storage/quota or independent isolation/provenance approval.

Step toward stage 9 without live activation: new [inert catalog review composition](../scripts/sentinel_reference_laser_catalog_review_contract.py) reuses the existing exact synthetic documentary-to-resolution/peer/TLS policy and bounded initial-directory discovery (one MLSD, 0 CWD, RETR or retries, 256 rows/64 KiB, 10 s fixture maximum; not approved live limits). The common artificial timeline requires resolution before greeting, control TLS observation between explicit TLS and peer-verified phases before authentication, data TLS observation between listing start and data-peer verified before payload. Separate fixed synthetic intent/receipt binds canonical SHA-256 of exact reviewed profile, candidate, policy, peer observations, scope, complete transcript including chunk boundaries/order, and listing digest after clean close. Reject extra authority, different digest, changed listing/chunking, out-of-order/misaligned peer timelines, failed TLS/cleanup, extra listing or changed read-only scope; suppress aggregates on failure. Only fixture aggregate on success; no raw names/host/port or listing digest emitted. All actual/approval/listing/download/storage flags false. This checks corpus/observation consistency only, not authentic identity, native certificate validation, authorization to use an endpoint, or an activation candidate. Code SHA-256 `b1eb86bd08e35800ca5436942ed6f846164f5d310d593f6fd38c725f27863bef`, LF pin; existing documentary test SHA-256 `f9247bd0bd9eedbe639947f4a0b9686dbab572363dcc5d4ae760c4839ff108a3`; local 17/17 (3.142 s), broad FTPS 293/293 (51.101 s), Python compilation PASS. Existing test identities/workflows unchanged; hosted verification pending.

Stage 8 public-document recheck only: [FTP information](https://skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/), [geodata overview/terms](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) describe newer tree-height download and general CC0 default unless otherwise specified; overview also discusses accounts for rasterdata access. These statements do not resolve exact package/account entitlement, directory, port/TLS mode, EPSV/data TLS reuse, listing or bounded pilot transfer conditions. Legacy NH access separately described; not part of this intent. Official [contact page](https://www.skogsstyrelsen.se/kontakt/) gives a general contact address for routing technical questions. Provider inquiry is a separate documentary communication, no credential request or actual FTPS command. Suggested scope (unsent): newer Laserdata skog tree-height only; confirm mode/port, initial directory and MLSD/EPSV/reuse, permitted catalog and small Luleå pilot rate/terms and private original storage; request official versioned documentation or referral. No secrets, no account details, no service call. Record actual response as separate externally sourced evidence before interpreting it; direct provider statements preferred, no inferred defaults; disagreement/unknown HOLD. Any actual sending requires separate owner direction; no email sent by this change.

Next operational critical path: written provider profile response, independently reviewed disposable/native provenance and certificate-policy design, then exact separate catalog run consent and fixed limits. No live catalog before these hold points; no credentials in chat/repository, no reusing past one-shots. Stage 10 exact Luleå file/size and separate transfer approval, stage 11 actual quota/cost/permission/readback prerequisites for OneDrive or dedicated Azure; stage 12 independent quality and later gates remain planned. Parallel documentary work may progress, none of this is permission for service access, storage changes or spending. Preflight #2127 merged main `8bf39c50efb88f3668415856f29addc8b7385ac0`; 23 observed open PRs, no new/changed heads in renewed census. New path absent; latest shared handover and runbook preserved; no auto-merge.


### 2026-12-22 – FTPS source/product separation and offline scope witness

**Work:** Sentinel independent reference / FTPS stages 8–12. #2128 merged at `a21ae289133d4caf67ff5a79e9d7e5c4c9b544cd`. PR-head Actions runs 51188772154, 51188772106 and 51188772171 all succeeded. The latter Windows job 158102213176 logged the documentary test passing and the AppContainer loopback outcome `socket_provider_unavailable` (86); actual isolation and hard OS deadline remain HOLD, not a confirmed network-denial proof. No provider/owner operation in this change.

**Public documentary review (read 2026-12-22; only web documentation, no raster bytes or FTP session):**

| Source | Distinct purpose and evidence | Scope decision |
| --- | --- | --- |
| [Skogsstyrelsen tree-height Laserdata skog, product description v4.0, 2026-05-13](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/raster-tradhojd-laserdata-skog---produktbeskrivning.pdf) and [FTP information](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ftp/) | Newer laser coverage from 2018; first-return height in dm, 1 m pixels, signed int16; MRF for earlier generation, COG for gen 3. Scan index cells span 2.5 km, potentially multiple dates; this is not a tile geometry or pixel-level date guarantee. Zero can represent no return, and sub-0.5 m heights are unreliable. | Sole proposed FTPS initial catalog product. No assumptions about actual paths, files or dates from descriptions. |
| [NH and Laserdata skog technical specification, 2026-05-20](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/teknisk-beskrivning/raster-tradhojd-laserdata-nh---teknisk-beskrivning.pdf) and FTP information above | Older NH 2009–2016 download is described separately for geodatasamverkan; technical spec describes a combined image service, not proof of initial FTPS directory or permitted NH download. Height raster is not recommended as a stand-level mean-height estimator. | Separate documentary context; no NH acquisition, no entitlement inference, no fallback. |
| FTP information above | Bark-beetle risk index belongs to a distinct product. Predicted risk is not a confirmed damage observation. | Context only; no risk product acquisition or account switching. |
| [SLU forest map download index](https://gis.slu.se/data/slu_forest_map/) and [SLU product catalogue](https://www.slu.se/miljoanalys/statistik-och-miljodata/miljodatakatalogen/slu-skogskarta/) | GeoTIFF model-based estimates using field inventory and imagery; species volumes, basal area, basal-area-weighted mean height/diameter, biomass. Catalogue describes 2000, 2005, 2010 (25 m grids), 2015 (12.5 m); index additionally has a 2018 directory whose contents, product interpretation, terms and resolution have not been verified. | Separate historical/auxiliary documentary context only; not equivalent to first-return height, and not an independent Sentinel truth label (shared imagery or modelling could introduce dependence). No directory traversal or file download. |

Provider endpoint notation and product access descriptions alone do not prove exact service mode, port, account-to-product entitlement, initial working directory, permitted MLSD/EPSV/data TLS reuse, volume/rate limits or terms for retention/reuse. The product PDF uses a different legacy endpoint notation than the FTP information; do not reconcile by guessing or try both. Owner-provided account context is unresolved, not evidence of aliasing/rights; no supplied secret or account string retained here, in fixtures or in PR. No correspondence requested or sent. Do not copy credentials into repository, reports, CLI or logs; a potentially non-public shared secret should be rotated by its owner if appropriate. Future credential acquisition must be separately reviewed and owner-mediated. Public availability is not blanket permission for every product or archive use.

New inert module `scripts/sentinel_reference_laser_source_scope_contract.py` accepts only four fixed artificial product identities with explicit roles, bounded row count, unique products and exact schema/types; newer tree height is the single required catalog target, other products optional documentary context; refuses cross-role substitution, format-family mismatch, extra fields, fallback, false authority, and asserted independent validation. No real product manifest, network, files, subprocess, credentials or authorization interface; direct CLI exits 2 HOLD even with extra arguments. Retains only fixed status and booleans. Existing documentary test identity extended with independent expectations, all optional subsets/orderings, adversarial mutations and observed zero I/O guard calls. This is a fixture contract, not production routing. All actual flags remain false. LF pin SHA-256 `abec2631aac4e85094bed0760c380b56edd2d917d4fe16bebd3c3e94458d56f8`; documentary test SHA-256 `deb9dcaa9ce019c668634605c53b60fab4a7fb5c531ba39dde693442e382325a`. Existing workflow/benchmark/test identities unchanged.

Next: stage 8 documentation-only reconciliation and explicit unknown register (no email and no connection); stage 9 initial one-catalog evidence remains synthetic HOLD; stage 10 exact authorized Luleå file/size, generation/layout, scan-date evidence and local pilot; stage 11 actual private archive target capacity, rights, cost and readback approval; stage 12 QA checks for CRS, dimensions, data type, scale, zero/missingness, dates, coverage and independent Sentinel evaluation with separate provenance and spatiotemporal overlap. Prepare offline QA fixture while waiting; no acquisition or cloud operations. Stages 7.7c and 7.8 provenance/isolation and actual chain review remain held; staged tests and public reading cannot satisfy them. No owner PC, service calls, DNS, authentication, raster download, credential tests, storage operations or spending. Preflight same main and 23 open PRs with no newly observed/changed heads; full shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (2.924s), broad FTPS 293/293 (52.998s); hosted CI for this change pending. Linux disposable namespace witness observed, Windows hold unchanged.


### 2026-12-22 – Stage 12a normalized laser-raster QA fixture (no acquisition)

**Work:** Sentinel independent reference / FTPS stages 8–12. #2129 merged at `83384f3ee15c3a33ed68886e6c2506223ab4aa6f`; PR-head Actions 51190504594, 51190504586 and 51190504582 succeeded. Windows job 158108331003 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. No real provider or owner operation.

The prior product evidence [local pilot](SENTINEL_LASER_PRODUCT_EVIDENCE_AND_LOCAL_PILOT_2026-12-20.md) describes the newer Laserdata skog generation-3 COG: EPSG:3006, nominal 1 m pixels, signed 16-bit heights in dm; zero may reflect no return, and heights below 0.5 m are uncertain. This stage uses those **documentary** characteristics without reading any actual raster or assuming actual COG byte order, mask/nodata policy, file resolution, layout or date linkage. The proposed first Luleå object remains unnamed and unapproved.

New `scripts/sentinel_reference_laser_raster_qa_contract.py` rehearses a normalized, hypothetical generation-3 header, bounded to 64 by 64 pixels (4096) with exact closed fields, integer north-up 1 m grid, six-term affine and matching west/south/east/north extent. Coordinates are arbitrary artificial test coordinates; no claimed geographical coverage. An independent caller receipt binds canonical header, little-endian fixture sample bytes and separate one-byte-per-pixel artificial mask with three SHA-256 digests. The normalized fixture byte convention and 0/1 mask are not actual TIFF decoder or provider mask semantics. Enforces exact signed int16 sample length and mask length/values; rejects negative unmasked values rather than guessing real nodata semantics. Masked cells, unresolved zero, 1–4 dm uncertain height, and >=5 dm structurally eligible height are separately counted. No coercion of zero to clearing, no stand mean, no change detection, no actual pixel coverage or independent labels. Even an all-invalid/zero raster can have a structurally consistent receipt, not a usability pass; all actual flags stay false. CLI exits 2 HOLD even with extra arguments. No file/parser/transport/activation interface.

Independent literal test oracle: 4x2 sample contains 2 masked, 1 ambiguous zero, 2 low uncertain, 3 eligible under fixture policy; all-zero, all-masked, maximum-size 4096 sample and exact 5 dm cases. Mutation checks cover wrong product, format/CRS/type/units/band, malformed/oversize dimensions, transform rotation/orientation/extent, truncation/trailing bytes, malformed mask, altered header/sample/mask receipts, negative unmasked, added fields and direct CLI. Patched network, TLS, file and process entry points see zero calls during rehearsal. Existing documentary identity extended, no new workflow command, no benchmark or workflow changes. Existing source scope and catalog checks retained. LF SHA-256 module `1186516683212604da256559235b681c6b6ecc957b9e27f7c3f11fe48b374d60`, test `6ebd366ce1d6be2a0f08ddda19b7a79f88f1b3aa0b4fbe300667dc63c2884f60`.

**Next order:** 12b separately exercise bounded scan-date provenance: index cell may contain multiple scan dates; no single-date inference, no assumption of 2.5 km index cell as delivery extent; missing/ambiguous dates hold. 12c then rehearse geometric overlap and temporal pairing against artificial Sentinel observations, explicit resampling/aggregation and validity masks; 12d independently sourced reference eligibility, temporal intervals, leakage controls and metric reporting; no actual label or performance claim. Stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile/terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all remain held. Actual file decoding/COG conformance and real grid, mask, byte and date observations only after appropriate acquisition approval. Stage 13+ modelling, integration, coverage, updates and release remain dependent on actual QA/reference outcomes. Documentation/tests only per owner direction. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; preflight main unchanged, 23 open PRs and no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.244s), broad FTPS 293/293 (51.599s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 12b bounded synthetic laser scan-date association (no acquisition)

**Work:** Sentinel independent reference / FTPS stages 8–12. #2130 merged at `8e6260b405755a3f640b60a21b22480647a748e3`; PR-head Actions 51191868113, 51191868075 and 51191868190 all succeeded. Windows job 158112817280 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. No real provider or owner operation.

The prior [documentary local pilot](SENTINEL_LASER_PRODUCT_EVIDENCE_AND_LOCAL_PILOT_2026-12-20.md) records that scan dates are associated with 2.5 km index cells and some cells have several dates. That description is not proof of actual raster file extent, actual pixel-date mapping or an independently sourced label. The exact Luleå object is still unnamed and unapproved.

New `scripts/sentinel_reference_laser_scan_date_contract.py` composes prior normalized raster QA with closed artificial index identifiers (at most four cells, eight sorted unique candidate days each) and a bounded row-major association slot per fixture sample. Strict ASCII calendar days within the fixed artificial 2025-01-01–2026-12-22 comparison period (not actual coverage or a service constraint). A usable fixture pixel requires its own explicit cell/day association even if that cell has only one date. Zero, low, or masked pixels must have no association. Missing links, multiple possible dates without a link, wrong cell/day, conflicting date, invalid calendar/format, unused index row, incorrect count, invalid prior raster QA or no usable height cause HOLD without a census. No selection of first/latest/dominant date, year/publication inference, interpolation, or index-to-delivery extent inference. A separate exact receipt binds the previous raster receipt and normalized index/association inputs, including ordering. The fixture association is supplied artificial evidence and the digest is consistency only, not a real observation, signature or proof. No source dates or coordinates in report, only bounded aggregate counts; all actual temporal/geometry/authority flags stay false. CLI exits 2 HOLD even with extra arguments; no file/transport/activation interface.

Independent oracle: 4x2 raster, 3 linked eligible pixels, 5 excluded, 2 artificial index cells, 3 distinct dates; 2 pixels in the same multi-date cell explicitly linked to different dates. Negative and adversarial tests include stale valid receipts for altered prior grid/date sets/links, a newly bound valid alternate association (proving consistency rather than truth), invalid dates, future/earlier days, timestamps, duplicates, Unicode, missing/extra records, false inference from one/multiple candidate dates, excluded pixel links, no usable samples, unchanged prior QA and zero patched network/TLS/file/process calls. Existing documentary identity extended; all original tests/workflow commands/benchmark pins retained. LF SHA-256 module `a27763823caddfad25caa0d80b92ab829f02d79f40867ffa6e119e26b14a92ab`; test `d1597cb13ae99a271ff3ddbb84881c40930cdb9db0c9318f1ef5c021a1e56a3f`.

**Next order:** 12c prepare bounded synthetic common-grid overlap and temporal pairing against artificial Sentinel observations, explicit pixel footprint/aggregation/resampling and eligible denominator with interval rather than exact inferred event day; 12d independently sourced reference eligibility, temporal intervals, leakage controls and metric reporting. No actual reference or accuracy claims. Stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Actual file decoding/COG conformance and real date associations await authorized independently verified acquisition. Stage 13+ modelling, integration, coverage, updates and release dependent on actual QA/reference outcomes. Documentation/tests only per owner direction. No provider communication, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; preflight main unchanged, 23 open PRs and no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.195s), broad FTPS 293/293 (52.993s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 12c bounded synthetic common-grid overlap and temporal support

**Work:** Sentinel independent reference / FTPS stages 8–12. #2131 merged at `caea4e67d00f20302e77acd54eee397dfba511cd`; PR-head Actions 51193858972, 51193859145 and 51193859004 all succeeded. Windows job 158119608115 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. No real provider or owner operation.

New `scripts/sentinel_reference_laser_sentinel_overlap_contract.py` composes prior normalized raster/date QA with an invented common grid: integer-edge north-up EPSG:3006 fine 1 m and coarse 10 m cells, bounded to 8x8 coarse cells and prior maximum 4096 fine pixels, exact extents and strict artificial before/after acquisition-day bracket. Same common CRS/normalization is an assumption of the fixture, not evidence that real imagery shares it. No actual Sentinel asset, reflectance, CRS transformation, reprojection, interpolation, resampling, band/sensor quality or estimator. Individual fine footprint wholly inside one coarse cell (integer-edged fixture only) or outside; count geometry before applying both coarse observation masks, then exclude masked/low/zero fine pixel and scan day on/outside strict bracket. These categories are disjoint, denominators reconcile, fine grid outside common grid counted separately. No assumption that a date bracket identifies a change or reference label. A full-support coarse cell requires 100 eligible fine cells by *artificial* strict policy, not a production threshold; area-weighted means and other aggregation methods remain separate design work. An empty overlap can have a structurally consistent census, not validated coverage. No actual date, change or other authority flags true; CLI HOLD exit 2 with or without arguments.

Independent literal fixture oracle: 25x20 fine grid and 4x2 coarse grid: 4 full footprint, 2 partial, 2 absent; of 500 overlapping fine pixels, 200 excluded by coarse pair masks, 1 by the fine mask, 1 by date equality, 298 supported; 1 coarse cell has full support. Separate no-overlap exact edge contact and horizontal/vertical 5 m offsets exercise axis/boundary arithmetic, fine area outside grid, incomplete coverage and strict date equality on both boundaries. Receipt independently binds exact prior scan receipt, normalized coarse header and both mask bytes with SHA-256; stale geometry/masks/receipt, invalid prior data, wrong product/CRS/type/extent/rotation/dimensions/date/masks, invalid calendar/extra fields/false authority all denied. All reports contain only aggregate counts, no coordinates or dates. No I/O guard calls in fixture; input-derived receipt is consistency, not actual source proof. LF SHA-256 module `9e2b8306fc0ab83ce127bc33f23c351e65b6f766359a6b141a777e475f3a1946`; documentary test `89cc47564a1d8e4bbe646ad16de15db9e94d6b23b99a71f99854db32e6efc701`. Existing documentary identity extended; workflow commands and benchmark pins unchanged.

**Next order:** 12d compare the existing independent-reference eligibility contract and prepare a bounded fixture linking spatial/temporal support with independent source evidence, blind labels, cohort leakage checks and denominator reporting (no actual accuracy or label claim). Real CRS/grid alignment, resampling/aggregation choices, transfer rights, independent observations and model metrics remain separate future verification. Stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Stage 13+ modelling, integration, coverage, updates and release dependent on actual QA/reference outcomes. Documentation/tests only per owner direction. No provider communication, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; preflight main unchanged, 23 open PRs and no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.703s), broad FTPS 293/293 (53.876s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 12d1 synthetic support-to-independent-reference bridge

**Work:** Sentinel independent reference / FTPS stages 8–12. #2132 merged at `332a2304e1589f0ff2869dcd6c8d67f25c166c69`; PR-head Actions 51195477970, 51195477862 and 51195477912 all succeeded. Windows job 158125098543 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. No real provider or owner operation.

New `scripts/sentinel_reference_laser_reference_support_contract.py` composes prior artificial common-grid overlap/date QA with the existing `sentinel_reference_blind_review.reconcile_synthetic_reviews` and its pre-existing `sentinel_reference_eligibility.review_synthetic` contract, not a second label authority. Requires every coarse cell to have the artificial full-support category (100 eligible fine cells apiece; conservative fixture policy, not production coverage criterion). Explicitly binds the exact review packet area digest (domain-separated invented grid bounds and CRS) and evaluation window to the same synthetic supported area and observation bracket. Independent source descriptors, exact-packet two assigned reviewers, observations and agreement, rights/provenance, adequate dates/coverage, blinded selection/review, positive change interval containment and negative stability/bracketing rules remain those of the established eligibility contract. Source-neutral packet contains no requested class/model prediction. Rejects exact reuse of raster/scan/overlap receipt hashes or any of their pinned content digests as independent observation evidence; unequal hashes alone never prove independence. Final exact receipt binds overlap receipt, existing blind-review receipt and artificial area. No execution/custody authority, no actual source/identity/blinding/leakage/performance assertion. Direct CLI exits 2 HOLD even with extra arguments.

Independent fixture oracle: wholly supported 10x10 fine area / one normalized coarse cell, invented aerial positive and independent field negative reviews, separate other-change class (not binary), no promotion of Sentinel-derived, completed-harvest, notification, absence-only, modelled or unknown sources. All seven existing custodian gates individually denied, missing/disagreeing/duplicate reviews, changed packet bytes, mismatched area/windows, exact support digest reused as source, pair-masked or partial geometry, invalid prior receipt, valid alternate review with stale bridge receipt, and unrecognized authority fields denied. No actual reference labels produced; only fixed fixture class/status/booleans on valid bridge. I/O guard calls zero in rehearsal. Local dependency files `sentinel_reference_eligibility.py` and `sentinel_reference_blind_review.py` were read from pinned main and matched byte-for-byte; neither modified in this PR. Existing documentary identity extended; workflow commands and benchmark pins unchanged. LF SHA-256 module `ca9ee8ccb5b4cbe9d9ed6704d2edf7e9dad39a86792a34606b07a44fc5d1fd76`; documentary test `4c400d37066d93c0abe57813ec2009e590881f29a0d0c7153af398c2a71cd0c5`.

**Next order:** 12d2 reconcile prior frozen independent-reference evaluation intent and opaque scoped-result contracts with bounded synthetic group-level denominator and metric accounting: hold on split leakage, equal/duplicate groups, missing predictions, abstentions, other-change and unsupported references explicitly accounted, no inferred accuracy or model tuning on test. Keep actual statistical independence, reference data and model validation unverified. Stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Stage 13+ modelling, integration, coverage, updates and release dependent on actual QA/reference outcomes. Documentation/tests only per owner direction. No provider communication, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; preflight main unchanged, 23 open PRs and no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.408s), broad FTPS 293/293 (51.034s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 12d2 synthetic clearcut metrics and competing forest-change classes

**Work:** Sentinel independent reference / FTPS stages 8–12. #2133 merged at `c2979f37e55018635f7ec000326e349f95908724`; PR-head Actions 51197441205, 51197441335 and 51197441201 succeeded. Windows job 158131790396 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD.

**Owner's new priority: thinning/selective logging and storm damage versus clearcut. Public documentary review 2026-12-23; no geodata acquisition.**
- [Skogsstyrelsen, indications of thinning tracks, v1, 2026-12-10](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/dataproduktspecifikation-indikation-pa-gallringsspar-i-ortofoto-och-tradhojdsraster-version-1.pdf): national laser-height-derived tracks and orthophoto-derived tracks excluding mountain forest; approximate retrospective windows up to 7 and 2 years respectively. AI-derived vector indications, not a census or precise treatment dates; product spec describes omissions and false positives. Its stated 90% correctness requirement is not an independently observed score. Add both to planned auxiliary source review, exact version/rights/service scope and latency/coverage unresolved. No inference of thinning absence, selective logging detection, actual entitlement or independent truth.
- [Skogsstyrelsen drift information, updated 2026-12-14](https://skogsstyrelsen.se/om-webbplatsen/driftinformation/): after Johannes and Dave, some major windthrow was mapped as completed harvest even before material was processed. This is documented cause confusion, not a new local measurement. [Damage maps](https://www.skogsstyrelsen.se/skadorpaskog) describe a separate Johannes storm indication from comparing snow-covered imagery, masking known harvest as far as feasible. Storm products and completed-harvest indications themselves may share imagery/model provenance with Sentinel; never use as independent truth without separate evidence. Add storm map and thinning data as candidate context only. Source availability/conditions and exact event date still unresolved.
- Proposed future two-axis design: physical change (extent, remaining canopy/height pattern, gap/track structure, intensity and time interval) separated from possible cause/treatment (clearcut, thinning, selective logging, windthrow, other damage/change, unknown, mixed/sequential e.g. windthrow then salvage logging). Do not equate any loss of height or spectral change with clearcut, or absence of detection with stability. Repeated height data, independent dated orthophotos/field observations, Sentinel temporal features/cloud masks, storm context and reported treatment evidence can help distinguish; shared-source indicators are candidate features/context only. No fixed empirical threshold or supported classification accuracy selected. Stage 13 should stage class-specific synthetic morphology/features, later independent per-class reference coverage including difficult small/thin/partial and storm cases; unresolved/mixed must remain explicitly uncertain. No class inferred from a single height difference.

New `scripts/sentinel_reference_laser_change_metric_contract.py`: separate closed artificial group-level metric projection (not a replacement for existing private reference intent/scoped-result custody). Existing broad positive-harvest label is insufficient to identify clearcut; require an explicit hypothetical reference subtype for binary clearcut-vs-stable scoring. Partial harvest (thinning/selective harvest grouped provisionally), storm damage and other change are three separate challenge categories, track clearcut alerts/no-alert/abstention separately; never count as stable negatives or silently omit challenge alerts from reporting. Unknown/unspecified and unsupported test groups excluded with explicit counts, training/validation excluded separately. One group and one family per fixture unit, across-split family leakage/repeated family/group rejected; this is not proof of actual spatial/statistical independence. Exact pre-specified roster and result receipts, no timing/custody proof, only exact eligible test prediction set, no missing/duplicate/extra predictions. Explicit abstentions not true negatives; report decision coverage and decided-only binary precision, recall, specificity and F1 as exact fractions, null undefined; full binary metrics suppressed on abstention. Binary-only precision is NOT all-change operational precision; challenge alerts separately reported. No actual model execution, classification or performance claim. Existing eligibility/intent/scoped-result workflow remains unmodified; later bind actual decisions through frozen review/scope and custody chain, no bypass. CLI HOLD 2 even with additional args.

Synthetic independent oracle 12 groups: 4 binary test (one TP, FP, TN, FN), 3 challenge test (partial and storm alert, other no alert), 2 uncertain/unspecified, 1 unsupported, 2 non-test; complete exact denominator. Partial and all-abstention cases; leakage, duplicate IDs, wrong subtype, altered pins, missing/extra/unsupported/non-test predictions, authority mutations denied; no observed I/O guard calls. All flags actual false. LF SHA-256 module `89ff9840cbe45c48e32fbcc331435faf2ed0d57cb5b72d1550b896dccb8e99a6`; documentary test `0892ac02f17a70ed55e481f8feae23faa3e04f63d36bdeed10af4c01e065e876`. Existing identities/workflow commands/benchmark pins unchanged.

**Next order:** preliminary stage 13a synthetic physical-change feature extraction and ambiguity policy, separately preserve planned independent reference linkage/metric custody and actual evaluation gates. Stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Actual raster decoding, repeat dates and independent reference coverage remain essential for stage 12/13; no real ranking/classification performance claimed. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; preflight unchanged main, 23 open PRs, no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.407s), broad FTPS 293/293 (51.601s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13a paired-height morphology rehearsal and owner v1 class priority

**Work:** Sentinel independent reference / FTPS stages 8–13. #2134 merged at `bf8b8e0c0c2af726f7ea600c93321e9355f4c243`; PR-head Actions 51199003603, 51199003596 and 51199003585 succeeded. Windows job 158137205184 logged `DocumentaryGateTests.test_success_is_still_blocked ... ok` and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. No real provider or owner operation.

Owner's v1 priority: clearcut and thinning as the two specific classification goals, other specific cause/treatment classes in subsequent versions, with unclassified/uncertain change and challenge cases retained internally from v1. Explicitly document in [v1 specification](SKOGSSIKT_V1_SPECIFICATION.md) as a conditional target, not achieved capability or automatic release authorization. Prior product/customer journey scope unchanged; exact reported source label separate from own inference with source, date/interval, uncertainty; no forced label. Storm, selective harvest, other damage and mixed/sequential cases remain confounders even if not customer-visible named classes. Independent per-class validation/rights/completeness and existing release gates remain. If unmet, separate explicit reduced-scope decision. Prior publicly reviewed thinning-track products remain candidate auxiliary sources; no new provider call.

New `scripts/sentinel_reference_laser_change_features_contract.py` rehearses physical paired-height descriptors independently of cause. Rebuild both existing synthetic normalized raster/date receipts, exact same header/grid (no reprojection), separately bind before/after scan receipts. Per pixel disjoint counters: masked/low/zero excluded, non-increasing scan days excluded from support, negative/equal/positive height difference. Totals reconcile, no eligible pair HOLD. Sum positive height differences as fixture dm arithmetic, not area/volume/stand mean. An invented diagnostic large-loss bin >=50 dm is explicitly NOT a calibrated forest threshold; four-edge connected components, largest patch count, no diagonal/row wrapping. Counts only; no raw geometry/dates/height values, no class, no actual inference. Dense/dispersed loss with the same pixel count and sum remains different geometry but cannot independently establish cause; a windthrow can mimic clearcut. CLI HOLD 2 even with additional args.

Independent literal fixture oracle: 4x4 grid, four 80 dm losses =320 dm summed difference; contiguous 2x2 yields one component of four, four separated/diagonal losses yield four components; row-edge wrapping denied. Mixed case masked/zero/low exclusion and same-day exclusion, 49/50 dm threshold boundary, gains/equal, reversed/all-same dates, different grid, invalid source/receipt and added fields. Zero observed network/file/TLS/process guard calls. Existing workflow commands, benchmark pins and test identities unchanged. LF SHA-256 module `48b20681f4a4a0bcc35f17cd80aa6ed8ebbbae3a988051700dbede182c05ce60`; documentary test `24945ef2ff5ec19470623cf247c98c44f0434e3781f7d69ca0c7072d5dd642b0`.

**Next order:** preliminary 13b synthetic clearcut-candidate/abstention policy using physical descriptors without treating height loss as proof; 13c thinning-candidate and competing patterns, separate source-reported indication; 13d common validation and source-independent per-class evidence/metrics, guarded map/feed projection. Later named classes (selective logging, storm, insects, other/mixed) postponed per owner but maintained as challenge cases. Actual acquisition and independent evaluation remain blocked: stage 7.7c/7.8 provenance/isolation and actual chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover, runbook and v1 spec preserved; preflight unchanged main, 23 open PRs, no new/changed heads observed. No auto-merge.

Local Linux: py_compile passed; documentary 17/17 (3.391s), broad FTPS 293/293 (53.631s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13b synthetic clearcut-candidate and abstention policy

**Work:** Sentinel independent reference / FTPS stages 8–13. #2136 merged at `ea15e9c72bdac605d06c5bb911a3582e20e61fb0` after conflict resolution preserving both handover appendices. PR-head Actions 51287513034, 51287513092 and 51287513031 succeeded. Windows job 158430224699 logged the documentary test passing and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. During development #2138 merged; renewed preflight on `77c3a2835f3cdaece1a1afaef3fc6c5ab46ef357` found only three unrelated AI-message-reader changes; all target source, documentation and tests byte-identical to initial main. No new changed open heads in renewed census (23 open). No provider/owner operation.

New `scripts/sentinel_reference_laser_clearcut_candidate_contract.py` composes prior paired normalized raster-and-date feature QA with an explicitly artificial context descriptor (exact grid bounds/CRS and two observation days, optical signal, reported treatment indication, possible competing cause). Separate receipt binds the exact feature receipt and context; no actual observations, provider rights, identity/timing or independence proved by supplied digests. Conservative fixture-only rule requires at least 16 paired samples, complete usable and strictly ordered pixel coverage, homogeneous scan days matching context, at least 3/4 of area in >=50 dm loss bin, at least 3/4 of large-loss pixels connected, and >=3/4 of area with large loss and post-height 5..20 dm. All numerical cutoffs are invented diagnostic fixture rules NOT empirically calibrated forestry criteria, are not deployment defaults and do not guarantee clearcut (zero is excluded). Even when morphology passes, missing/unknown/competing storm or other context, missing optical corroboration or missing explicit clearcut indication triggers abstention. Report at most a synthetic candidate, never verified cause, classification, customer publication or model performance. No-conflict-observed does not prove absence of storm. The treatment context remains a hypothetical source indication, not independently verified truth. CLI exits 2 HOLD even with extra arguments.

Independent fixture oracle: 4x4 grid with 12 contiguous 80 dm losses from 100 to 20 dm forms a candidate only with matching invented context; same height loss with storm/other/unknown conflict withheld. Equal loss count but disconnected 8+4 components withheld; insufficient/shallower loss, higher residual height, no change, missing/zero or masked coverage, mismatched/multiple acquisition days, wrong/extra context fields and stale receipt denied. Exact candidate booleans and all actual flags false; patched I/O guards see zero calls. Existing workflow commands, benchmark pins and test identities unchanged. LF SHA-256 module `4761bec0aaf570799b316bcad42348c10d1f903338b41475597b031f0bc1bdd3`; documentary test `bd8e1cd714fe5e1a8d911536555b143f885864b1bf56b17c4b847a94f7fd904d`.

Next order: 13c synthetic thinning-candidate / abstention policy emphasizing retained height, dispersed loss and distinct source-reported thinning-track indication, no inference from absence; competing storm/selective harvest and ambiguous/mixed cases remain challenges. 13d common two-class arbitration and independently sourced per-class denominators/metrics (incl. difficult cases), prior custody and actual evaluation gates intact; 14 guarded customer map/feed projection. V1 clearcut/thinning goals conditional on separate rights, actual independent class-specific performance and release decisions; other named classes later. Actual acquisition and independent evaluation remain blocked: stage 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates, independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (2.648s), broad FTPS 293/293 (49.000s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13c synthetic thinning candidate and competing-change abstention

**Work:** Sentinel independent reference / FTPS stages 8–13. #2139 merged at `421d1f3fde18ad68ff9c62a6593e8c935d29fa08`; PR-head Actions 51288949935, 51288949813 and 51288949768 succeeded. Windows job 158435100779 logged the documentary test passing and AppContainer `socket_provider_unavailable` (86); actual isolation and hard OS deadline still HOLD. During development #2140 merged; renewed preflight on `f5ad9f4bbdb80c735841ec227f24dbd156fd912e` found only three unrelated AI-message-parser changes, all target files byte-identical to initial main. 23 open PR, no new changed heads observed in renewed census. No provider/owner operation.

New `scripts/sentinel_reference_laser_thinning_candidate_contract.py` composes prior synthetic paired-height/date QA with separately pinned context (exact bounds/CRS and paired acquisition days, hypothetical partial optical change, thinning treatment indication, competing cause, track-indication source and track-observation day). An invented height-track or orthophoto-track indication is context, not independent truth (height-derived data may share inputs). Require exact homogeneous paired dates, track observation within (before, after], never treat track-observation day as actual treatment date. Missing/invalid/conflicting context, storm or other cause, selective harvest or clearcut indication, missing track indication and uncertain cases abstain. No inference of no thinning from absence of a track.

Diagnostic fixture morphology: at least 36 complete usable and strictly date-ordered samples; 1/8..1/2 area has >=50 dm height loss to 5..20 dm residual, at least half retains >=80 dm on both dates with <=20 dm difference, large-loss pixels form exactly two parallel one-pixel straight continuous lines (either axis), each >=3 pixels and overlapping length >=3, with separation >=2 pixels. All cutoffs, shape and coverage are artificial exercise rules, NOT actual forestry thresholds, calibrated detector or release criteria; real thinning can take many other shapes. Zero/low/missing remain excluded, no inference of height loss from missing returns. Output at most a synthetic candidate; no actual treatment, independence, date, calibrated classification, model performance, authorization or release claim. CLI exits 2 HOLD even with extra arguments.

Independent 6x6 oracle: 8 height losses in two separated 4-pixel runs, 28 retained, accepted with matching invented context; rotated equivalent accepted; alternative source indication accepted, not qualified as independent truth. Same count with block/dispersed/adjacent/interrupted/nonoverlapping pattern rejected. Lone track, insufficient/extensive loss, unsuitable retained/residual heights, below-bin/no loss, zero/masked/mixed days and stale/wrong/extra context or receipt rejected. One initially failing negative fixture actually satisfied the declared three-pixel overlap rule; corrected test geometry to overlap only two, not weakened code or expected policy. All real flags false and I/O guards see zero calls. Existing workflow commands, benchmark pins and test identities unchanged. LF SHA-256 module `97f7d8798fc60bbcf71c7a76242b4a1f89d50b5d7f79eaf43008ac517805b420`; documentary test `d1d08535b77c2ca24f9ae61b72032c8211278e225ce55921284a8bbbe59e1fe7`.

Next order: 13d common two-class arbitration with exact same area/interval evidence and explicit unknown/competing/mixed abstention, align independent per-class denominators and metric custody; 14 guarded customer map/feed projection. V1 clearcut/thinning goals conditional on separate rights, actual independent class-specific performance and release decisions; other named classes later, remain challenge cases. Actual acquisition/independent evaluation still held: stage 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (2.772s), broad FTPS 293/293 (50.098s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13d common two-class arbitration and abstention

**Work:** Sentinel independent reference / FTPS stages 8–13. #2141 merged at `4ca2d1df822eda3e82bbb36abc5bfeb589bd2608`; PR-head Actions 51290420230, 51290420111 and 51290420481 succeeded. Windows job 158440027868 logged the documentary test passing and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Initial/renewed main identical; #2142 open changes AI communication pilot docs, script and test only, not shared handover. No provider/owner operation.

New `scripts/sentinel_reference_laser_two_class_candidate_contract.py`: require one exact synthetic paired-height receipt and one pinned closed context (CRS, bounds, homogeneous paired acquisition days, track observation day in (before,after], optical and treatment indications, competing cause and track source). Derive child context projections and pins internally; invoke both existing candidate contracts with identical pair/feature objects; accept only the closed child output schemas, exact candidate booleans and no actual/authority flags. Dual positives, malformed or authority-bearing child reports, competing storm/other cause, mixed/unknown context, selective harvest indication, conflicting track evidence and incomplete pairs abstain. Clearcut-only requires extensive-loss and clearcut indications without positive/conflicting track indication; thinning-only requires partial-loss and thinning indications with positive hypothetical track context. No-track indication is not proof of no thinning. Morphology remains the prior invented child rules, not calibrated forestry thresholds. Track date is not a treatment date; unchanged/no-candidate is not proven stable forest. Outputs fixture_clearcut_candidate, fixture_thinning_candidate or fixture_indeterminate with HOLD only; no actual change/cause/classification, independence, accuracy, evaluation or customer release authority. CLI exits 2 HOLD even with extra arguments.

Independent 6x6 oracle: 28 contiguous loss pixels for clearcut, eight parallel loss pixels and 28 retained for thinning, matched to a single fictional context each. Both accepted as synthetic only; cross-context swaps, positive thinning track on extensive clearcut context, selective/storm/other/mixed/unknown conflicts, no change, masked/mixed-date pair, stale/change receipt and malformed/extra/missing context/receipt rejected or abstain. Both real child calls observed with identical exact objects and independently checked projected pins; injected impossible dual positives and malformed/authority-bearing child outputs fail closed, not observations. I/O guards see zero calls. Existing workflow commands, benchmark pins and test identities unchanged; prior documentary file byte-identical after removing new exercise and its call. LF SHA-256 module `042251e88d7728eb27505e3ed57a3072ad6339d474bc6bba86f2e6b6d574655e`; documentary test `222a1f878c6d90cce5a307911dbbb208bbf56b4c5315dad9d768d32990565c2d`.

Next order: 13e independent two-class denominator/metric custody and abstention coverage (per-class true/false positives/negatives, unknown/mixed/storm/selective challenge strata, no omission of unclassified, missing or competing cases; independent actual truth and calibration remain held); 14 guarded customer map/feed projection. V1 clearcut/thinning conditional on rights, actual independent class-specific performance and separate release decisions; other named classes later. Actual acquisition/evaluation blocked: 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (4.080s), broad FTPS 293/293 (58.091s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13e artificial two-class metric and complete test-group denominator custody

**Work:** Sentinel independent reference / FTPS stages 8–13. #2143 merged at `bca571898bcea0daddb87a5e747d94b90002f61f`; PR-head Actions 51355669785, 51355669973, 51355669729 succeeded. Windows job 158662534076 logged documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Initial/renewed main identical; #2142 open unrelated communication pilot changes (not shared handover). No provider/owner operation.

New `scripts/sentinel_reference_laser_two_class_metric_contract.py`: closed bounded roster (1..32 artificial independent group and family IDs; unique group/family including across train/validation/test), separately exact pinned reference roster and outcome receipt. Hashes bind content only, not source independence or time. Every test group must be explicitly present exactly once; no non-test results, dropped rows or silently changed reference. Supported test dispositions are the two fixture candidate categories, explicit indeterminate/abstention, or explicit missing prediction; unsupported reference has a separate mandatory non-evaluated disposition. No stable/no-alert result accepted from the candidate-only stage. All known, challenge and uncertain support strata and unsupported references counted; storm, selective harvest, partial harvest, other/mixed change and harvest unspecified/indeterminate remain separate, not recoded as stable or a known class. Missing/abstention cannot be true negatives. No truth, model execution or actual accuracy verified; no actual evaluation/release authorized. CLI exits 2 HOLD even with extra arguments.

Per-class one-vs-rest counts on supported known explicit clearcut/thinning/stable reference groups: TP/FP/TN/FN, positive/negative abstention and missing counts. A competing candidate is a decided non-target, not a claim of stability. Decision-conditional precision/recall/specificity explicitly scoped to known supported references; all-supported positive recall and negative-specificity denominator additionally include missing and abstention as non-success, not conventional decided-only metrics. Separate coverage over supported and all test groups plus reference support coverage; exact integer fractions, zero denominator null, no default accuracy. Full challenge/uncertain outcome matrix retained (including candidate errors/challenges), never treat known-only precision as overall automatic alert precision. Unsupported reference candidates not evaluated by this contract. No calibrated thresholds/release gate.

Independent 24-group oracle: 22 test, two non-test, 19 supported including 12 known/five challenge/two uncertain, three unsupported; nine candidates, five abstentions, five missing. Symmetric known matrix and asymmetric subset, reversed order, all-unsupported/zero denominators, distinct abstention/missing and challenge-only case checked. Missing/duplicate/cross-split groups, wrong class or support, wrong disposition, stale/extra/missing pins denied. Initial test expected disposition rejection for non-string value; corrected test to expected scope/type rejection without weakening policy. Existing prior documentary file byte-identical after removing new exercise and call. I/O guards see zero calls; existing workflow commands, benchmark pins and test identities unchanged. LF SHA-256 module `36c26ec27735a9d5e1a86e2ae3a89925f9c5d161860654fbdd39bbac3c493734`; documentary test `4379b0af39c708eeb7cd7e187f23ce7d9971c3abef1341ba9c718bfc9f218ea1`.

Next order: 13f synthetic calibration/holdout and independent-label readiness gate (no actual calibration or model evaluation until rights, independent source and split/temporal evidence exist), 14 guarded customer map/feed projection. V1 clearcut/thinning conditional on rights, actual independent class-specific performance and separate release decisions; other named classes later. Actual acquisition/evaluation blocked: 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (4.608s), final broad FTPS 293/293 (54.435s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – Stage 13f artificial calibration/holdout and independent-label custody

**Work:** Sentinel independent reference / FTPS stages 8–13. #2144 merged at `1fd3ce8e74a9139964bcca6d6adb8e61797852bb`; PR-head Actions 51357678540, 51357678563 and 51357678566 succeeded. Windows job 158669576382 logged documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Initial/renewed main identical; #2142 open unrelated communication pilot changes (not shared handover). No provider/owner operation.

New `scripts/sentinel_reference_laser_calibration_holdout_contract.py`: closed 1..32 artificial roster groups and family IDs, bounded invented rectangles/grid, exact valid ordered dates, closed artifact lineage tokens. Calibration and later holdout nonempty; overlapping or touching areas across and within splits, shared group/family, shared input artifact across splits and overlapping/touching temporal windows across splits denied. These deliberately strict fictional grid/date rules are NOT actual geographic buffers, CRS, production sampling or real temporal cutoffs. Distinct supported label artifacts, field/separate-orthophoto fixture source kind, observation date within its exact roster interval, no reuse of any input lineage for reference, no reference lineage crossing splits. Unsupported label requires explicit indeterminate/missing context; supported uncertain labels remain separately counted. Shared lineage inside a split does not prove independence, and invented distinct tokens cannot establish actual reference independence. Mandatory fictional supported clearcut/thinning/stable in each split, storm/selective/mixed challenge strata in holdout: coverage exercise only, not statistically sufficient sample size or a release gate.

Separate exact roster and label pins; unfitted policy identity pins prior candidate/metric module bytes, rejects fitted/extra policy fields. Calibration projection receipt uses calibration roster/labels only and policy identity. Holdout receipt binds that receipt, full roster and reference receipts and exact holdout projections. A change to holdout references does not change the calibration-only pin; stale holdout pin rejected. Calibration changes invalidate its own pin. No threshold fitting, final performance or production release; hashes bind supplied content but do not prove chronological freezing, truth, real independent source or actual spatial/temporal isolation. Outputs only synthetic HOLD census; CLI exits 2 HOLD even with extra arguments.

Independent ten-group oracle: three calibration, seven holdout including six supported (three known and three challenge) and one explicit unavailable reference; nine label artifacts, ten input lineages, nine reference lineages. Exact output, reorder, separate orthophoto context, cross/within-split geometry overlap and boundary touch, temporal overlap, group/family/lineage collision, unsupported/duplicate/stale/extra/missing labels/receipts, missing class strata, fitted/extra policy and whole-roster substitution for calibration challenged. Prior documentary file byte-identical after removing new exercise and call. I/O guards see zero calls; existing workflow commands, benchmark pins and test identities unchanged. LF SHA-256 module `c1c9cee0d5b6ad675b2424da9caa5137c10c8b89462f7bf4db1ff2ccfadc03de`; documentary test `c159c871c2106a51674928778368dae3d124747a588ae8b0ad7c74face672e1c`.

Next order: 14a guarded internal map/feed projection with explicit candidate/unknown status, evidence/coverage and actual release hold; no synthetic fixture promoted to real customer map/event. 14b feed integration, then geographic pilot and separate production validation after rights/data/evidence gates. V1 clearcut/thinning conditional on rights, actual independent class-specific performance and separate release decisions; other named classes later. Actual calibration/evaluation/acquisition blocked: 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.

Local Linux: py_compile passed; documentary 17/17 (7.974s), broad FTPS 293/293 (56.710s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.


### 2026-12-23 – SAT-LASER-14A internal synthetic map-review projection

**Work-ID:** SAT-LASER-14A. #2145 verified merged at `2fb10fe62c87ed188d1a422c6fc7aac53e7c56d0`; PR-head Actions 51359813725, 51359813769 and 51359813887 succeeded. Windows job 158677051968 logged documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Read current AGENTS, status/data overview, handover/runbook, PR preflight and existing [change feed](SKOGSKOLL_CHANGE_FEED_CONTRACT.md), [V1 feed API mapping](SKOGSSIKT_V1_FEED_PERSISTENCE_API_MAPPING_2026-12-19.md) and [synthetic customer client](SKOGSSIKT_V1_SYNTHETIC_CUSTOMER_CLIENT_2026-12-20.md) contracts: reuse the existing server-side current rights/release boundary; no parallel customer feed or direct browser/provider pipeline. AI-review search returned no open prefix issues, incoming metadata listed one draft and README; #2142 unrelated communication pilot. No review disposition changed.

New `scripts/sentinel_reference_laser_map_projection_contract.py`: closed synthetic internal view/cell request and exact projection pin (request, paired-feature receipt, common context receipt, rebuilt candidate report). Run actual prior two-class arbitration and paired feature QA, enforce exact child report fields/HOLD/no actual or authority flags and consistent complete paired counts. Accepted artificial clearcut/thinning and valid indeterminate context produce a single internal review object only; competing storm/selective/mixed context and no coherent candidate are explicitly indeterminate, never stable or confirmed change; malformed/missing/incomplete evidence or dual-positive conflict yields no preview, not a no-change signal. Local extent is pixel grid [0,0,width,height], observation support only, not change footprint, real CRS, polygon, GeoJSON, actual area or source/parcel identity. Observation period from exact paired days, null treatment date and calibrated confidence; counts in fixture units only. Stable content-derived fixture preview reference is not an event or source identity. Customer map/feed payloads always null, visibility not assessed, rights ref null, no actual class/change/geometry/event date/quality/rights or release claim. CLI exits 2 HOLD even with customer/owner arguments. No UI, production API, event persistence, notifications or actual map wiring. Existing feed release-page and customer authorization gates remain authoritative.

Independent 6x6 oracle: 28 contiguous loss pixels and eight parallel losses produce distinct candidate categories, matched context; storm/selective/mixed/unknown, unchanged and crossed context yield indeterminate. Verify exact prior candidate invocation, observation dates, support extent, quality and no customer payload; request scope, stale and altered pins, invalid pair/context, masks, authority-bearing or malformed child outputs, injected dual positives/wrong quality counts and CLI fail closed. I/O guards see zero calls. Existing workflow commands, benchmark pins and test identities unchanged; prior documentary file byte-identical after removing new exercise and call. LF SHA-256 module `f9bde8082d18a7888d58b5e1b06ec590758ef1b40e6ecd2238063239dc43265e`; documentary test `348ae748cb1ff4329ea7383cfdb1673c488bc6799b5263ea19be314383fe7387`. Local Linux py_compile passed; documentary 17/17 (4.235s), broad FTPS 293/293 (56.041s); hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged.

Publication preflight first HOLD on main movement. #2159 merged at `3802168fa436c801ffea32b8b82e8f1798365129`, only security baseline doc and prepended central handover; full original handover bytes retained. Read security baseline, re-read exact target and dependent files, unchanged code/test/runbook/attributes; rebind candidate to current main, preserve security prepend and append unique workstream note. Offline preflight exit 2 REVIEW: 24 observed open PR with paginated files/direct state/head and updated_at, no active overlap or unavailable known files, nine older overlaps only central handover (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595). Technical assessment: append-only independent section on fresh main, no other PR modified or actual conflict with historical PR asserted; owner review and green CI before merge.

Next order: 14b synthetic map/feed shared projection parity and release hold (no fixture event/customer route); then geographic pilot and separate production validation after rights/data/evidence gates. V1 clearcut/thinning conditional on rights, actual independent class-specific performance and separate release decisions; other named classes later. Actual calibration/evaluation/acquisition blocked: 7.7c/7.8 provenance/isolation and chain review, 8 exact service profile and terms, 9 exact catalog consent, 10 named Luleå object/rights/byte and time limits and 11 exact private capacity, integrity and placement approval all held. Real raster decoding, repeat dates and independent reference coverage essential. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. Current shared handover and runbook preserved; no automatic merge.


### 2026-12-23 – SAT-LASER-14B shared internal map/timeline review parity

**Work-ID:** SAT-LASER-14B. #2160 verified merged at `7d32425971c9868d8697a98327654a1cf35a4eee`; PR-head Actions 51424350991, 51424350998 and 51424351133 succeeded. Windows job 158900839882 logged documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Re-read AGENTS, current status/data overview, handover/runbook, PR preflight, existing change feed and V1 feed API mapping; no new parallel source of truth. AI-review search returned no open matching issues, incoming listed prior draft and README; #2142 unrelated communication pilot.

New `scripts/sentinel_reference_laser_shared_review_contract.py`: closed 1..8 synthetic map-review requests, one distinct fixture cell per batch, canonical cell-sorted roster pin binds exact member projection receipts. Invoke actual 14a projection once per member; strict child HOLD/authority/output field validation, exact preview and pin references, local support extent, dates and consistent quality counts. Entire batch rejected on invalid or incomplete member, duplicate cell, stale roster pin, malformed/authority-bearing output; no partial page or empty customer layer. Map and internal timeline share exactly the same preview references, category, candidate/abstention, observation interval, receipt and quality; maps include only local observation-support rectangle, timeline sorted by observation end date descending then cell ascending with event_id, detected_at, source_event_at, source_published_at all null. Observation date not change or detection date; fixture cell identity not real source/parcel identity or independent sample. Separate nested value copies prevent a local map mutation changing timeline values. No customer map/feed payload, no events, baseline, persistence, browser/API runtime or authorization; no actual geometry, classification, quality or rights verified. CLI exits 2 HOLD even with owner/customer args.

Independent 3-member 6x6 oracle: clearcut/thinning and competing-storm indeterminate, two distinct observation end dates; exact order and common row parity, reverse input order stable, one actual child invocation per member, mutation isolation, duplicate/missing/modified requests, stale/changed pins, late member failure and malformed authority/quality/geometry/date outputs challenged. I/O guards see zero calls. Existing workflow commands, benchmark pins and test identities unchanged; prior documentary file byte-identical after removing new exercise and call. LF SHA-256 module `51e0abb902f4bdb71e13a236ce1dc583991907403fe249fd27e53f797c3a7a06`; documentary test `9cef749071906611795021d1d640c2e6ea101729155de6f6950fae1212c47a50`. Local Linux py_compile passed; documentary 17/17 (6.229s), broad FTPS 293/293 (56.928s); hosted CI not yet run. Linux synthetic namespace witness observed, Windows hold unchanged.

Next order: 14c separate offline presentation/layer-filter fixture using identical shared internal review rows, no actual customer release. Geographic pilot and production validation remain held until approved provider scope, verified provenance/isolation, rights, exact catalog consent, Luleå object/byte/time limits, private archive approval, repeat raster evidence and independent class-specific validation. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. No automatic merge.

Publication initially HOLD because active #2161 modified central handover. Owner confirmed merge; verified #2161 merged at `62ce7997b30175ffa2ab2f77a7548a5f923ae263` (security review doc and central handover prepend). #2162 then opened with shared handover change, held again until owner confirmed merge. Verified #2162 merged at `d0677966262a92698a55bd903392aa23cccc19bf`: design docs/backlog, two offline start-layout fixture files and exact handover insertion preserving all existing content in order. Reviewed security/design context; no changes to this workstream's code, test, runbook, attributes, source/data status or map contract. Rebind exact tested code to current main, append unique workstream note without replacing earlier sections. Renewed offline preflight exit 2 REVIEW (24 observed open PR, same head/updated_at and previously verified paginated file paths; nine older handover-only overlaps #1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595, no active overlap or missing known paths). Technical assessment: unique append on fresh main preserves all existing sections; no old PR modified or actual conflict asserted. Prior tests apply to identical candidate code and unchanged relevant test baseline, not a new test execution after unrelated merges. Owner review/green hosted CI before merge.


### 2026-12-23 – SAT-LASER-14C offline shared review presentation and layer filters

**Work-ID:** SAT-LASER-14C. #2163 verified merged at `0b6b3034a4ae854645f80788875a880303c7746a`; PR-head Actions 51426805241, 51426805275, 51426805282 succeeded. Windows job 158909259994 logged documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Read AGENTS, current status/data overview, handover/runbook, existing change feed/API mapping, preflight, PM-035 design and actual offline fixtures. AI-review search returned no open matching issues, incoming listed prior draft and README; #2142 separate communication pilot. #2164 merged during work at `ac764c45673ab508fcf396c4d371902720041914`; compare showed only design/backlog/handover and two PM-035 fixtures, unchanged relevant tests/shared-review contract. Read updated semantic-profile roles; align standalone fixture with candidate palette, system font, visible focus, 44 px controls, text plus neutral/patterned local support rectangles (no final visual approval or change to PM-035 assets).

New `tests/fixtures/sentinel-laser-shared-review-presentation.html` is standalone offline review fixture; `tests/fixtures/sentinel-laser-shared-review-presentation.cjs` manual Node synthetic DOM regression. Embedded exact actual 14b synthetic report from prior independently specified three-member oracle, not manually invented event payload. Existing documentary exercise now reads normalized HTML, checks exact SHA-256 and exact parsed report equality with actual shared review output (no new test identity). Sentinel sparse checkout includes tests/scripts; no workflow/benchmark changes. HTML checks closed HOLD report/page/member schemas and map/timeline shared parity, exact unique fixture refs/cells, allowed categories, observation interval/end-day, null event/detection/source dates, null customer payloads and rights, valid local pixel support/quality, closed authority flags; malformed report disables filters and shows unavailable, never empty real forest. Both filters and selected observation derive from same verified rows, chronological observation ordering maintained, focus restored after selection, deselect all yields explicit empty selected test view. Local grid is not geography/change footprint; no real source identity/event/confidence/production routing. No external resources, CSP connect-src none, no remote links, no network/production/storage/API/auth/provider operations. No actual user UI or browser claim.

Local strict HTMLParser structure and Node synthetic DOM regression PASS (three categories, all filters, cross-view selection/focus, empty choice, invalid member/authority/date/quality/parity/multiple refs). Chromium wrapper present but binary unavailable, Playwright browser binaries absent; real browser visual/responsive/assistive tech acceptance not performed. LF SHA-256 HTML `a54aba9b2ee2a45a82d255cbc1e81ee739fc5c1b08b8833e7055d832016ef2be`, CJS `46a6ef2fcc10f9002fcf7520e1b7767f55eda0c43259ef9f58e98a5ba871728b`, documentary test `1bee7e67cf2f402cac7cd0ec193e53712e198fd89f56037336372e330363bcaf`. Prior documentary file byte-identical after removing fixture-binding lines. Local py_compile, documentary 17/17 (5.067s), final broad FTPS 293/293 (58.868s) PASS; hosted CI not yet run. Linux synthetic namespace witness observed, Windows hold unchanged. Manual test command `node tests/fixtures/sentinel-laser-shared-review-presentation.cjs`.

Next order: 14d actual offline browser acceptance in approved disposable environment and review with PM-035, no real customer visibility; then geographic pilot and production validation after provider scope, verified provenance/isolation, rights, exact catalog consent, Luleå object/byte/time limits, private archive approval, repeated raster evidence and independent class-specific evaluation. Actual provider, Windows isolation and chain, model calibration, production release and costs remain HOLD. No automatic merge.

Publication held during #2165 active central handover change. Verified #2165 merged at `b3d8aa2fd7fc48995bf51bccfdf8307046a9b634`; changes limited to DB workflow, security review doc and handover prepend, prior handover retained. Owner expressly chose wait for merge and renewed preflight. Re-read security review and exact target/dependency files; unchanged relevant tests/runbook/shared contract on final main. Renewed offline preflight exit 2 REVIEW (24 observed open PR, same head/updated_at and previously verified paginated file paths; nine older handover-only overlap reviews #1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595, no active overlap or missing known paths). Technical assessment: unique append on fresh main preserves security and design additions, no old PR modified or actual conflict asserted. Prior final tests apply to the exact candidate and unchanged relevant baseline; not a new test execution after unrelated merge. Owner review/green hosted CI before merge.


### 2026-12-23 – SAT-LASER-14D bounded browser acceptance runner candidate

**Work-ID:** SAT-LASER-14D. #2167 verified merged at `ecc19235fc27dc9d10d13e242e0c1c41493bf244`; PR-head Actions 51429122269, 51429122290, 51429122374 succeeded. Windows job 158917190997 documentary success and AppContainer loopback probe unconfirmed, socket_provider_unavailable (86); actual isolation and hard OS deadline still HOLD. Read AGENTS, current source/data/handovers, preflight, existing change feed/API mapping and PM-035 design. #2168 merged during work at `8f3905fca0b7c77e7c561eb0427adf8c478d2910`; compare shows only design/backlog/handover insertion and two PM-035 map-layer fixtures; exact previous handover content preserved. Relevant HTML/CJS/test/runbook unchanged, new semantic layer design read; no change to independent PM-035 layer prototype or conflation with 14c shared review filters. AI-review search returned no open matching issues, incoming listed prior draft and README; #2142 separate communication pilot.

New `tests/fixtures/sentinel-laser-shared-review-browser.cjs` manual runner, inert by default. Exact normalized HTML SHA-256 pin, bounded closed modes --check/--self-test (never launch), explicit run mode requires separately approved disposable offline runtime, exact absolute regular nonsymlink executable path, SHA-256, expected four-part version and offline assertion. Bounded executable file reading (512 MiB) and byte/version checks; no automatic installation/download, no PATH fallback, no disabling Chromium sandbox. Hash check is not signer, origin, OS isolation or race-free execution proof. External approved no-egress, process deadline/cleanup and runtime provenance still required. Page-context offline, route-abort, service-worker block, new context and no permission/download; does not establish host isolation. No real data, server, provider, credentials, screenshot, persistent profile, production wiring or release. Actual test is staged, unexecuted: 1280 desktop, 390/360 mobile, actual role queries and controls, layout/no horizontal overflow, 44 px control boxes, shared filter parity and empty state, Tab/Space/Enter/selection focus, tap, 200% root text-size rehearsal (not native browser zoom), malformed authority report held, local page request/error counts, per-profile context close. Runtime result always HOLD with actual_browser_accepted, actual_screen_reader_verified, actual_network_isolation_verified and customer_release_authorized false even if synthetic checks observed. Real screen reader/native zoom/rendering acceptance separate; browser process external hard limit not proven by code.

Local Node --check and --self-test PASS; default/no-args and missing executable/wrong inputs fail closed. --check exit 2: Playwright present, default executable absent. System Chromium wrapper target and Playwright installed browser binaries absent; WebKitGTK MiniBrowser present but no usable display or WebDriver, not an accepted alternate environment. No browser launched and no installation. Existing 14c manual synthetic DOM regression PASS. LF SHA-256 runner `96869567c426606c103383515b087b189d9a056bf12472000fee19bdddb232c4`; documentary test `578dc9e8fcfc8924a39d5b3b4286451035464d084f27064d77be4ae52c80ce85` pins normalized runner bytes without launching in CI, prior test byte-identical after removing addition. Exact HTML unchanged `a54aba9b2ee2a45a82d255cbc1e81ee739fc5c1b08b8833e7055d832016ef2be`. Local py_compile, documentary 17/17 (5.029s), broad FTPS 293/293 (53.881s) PASS; hosted CI pending. Linux synthetic namespace witness observed, Windows hold unchanged. Commands: `node tests/fixtures/sentinel-laser-shared-review-browser.cjs --self-test` and `node tests/fixtures/sentinel-laser-shared-review-browser.cjs --check`. Actual run requires separate consent and exact verified toolchain; do not infer acceptance from this runner or CI.

Renewed offline publication preflight following #2168 merge exit 2 REVIEW (24 observed open PR, same head/updated_at and previously verified paginated file paths; nine older handover-only overlap reviews #1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595, no active overlap or missing known paths). Technical assessment: unique append on fresh main preserves design addition, no old PR modified or actual conflict asserted. Prior tests apply to identical candidate and unchanged relevant baseline. Owner review/green hosted CI before merge.

Next: select and approve a genuinely disposable offline browser environment jointly with PM-035 (reuse one runtime/acceptance protocol, not parallel production UI), verify exact browser provenance and externally supervised no-egress/deadline/cleanup, then exercise the runner and manual visual/mobile/desktop/native zoom/screen-reader review. Actual 14d acceptance remains HOLD. Geographic pilot and production validation remain held until approved provider scope, verified provenance/isolation, rights, exact catalog consent, Luleå object/byte/time limits, private archive approval, repeated raster evidence and independent class-specific evaluation. No provider correspondence, DNS, authentication, raster downloads, owner PC run, storage writes or spending. No automatic merge.

Publication held again for #2169 active central handover change. Verified #2169 merged at `87bc8ad8799a8024e41afd64ab36d42522a2acb2`; six PR-head workflows succeeded (51430855645, 51430855618, 51430855873, 51430855761, 51430856477, 51430855637). Compare from #2168 shows only customer UI workflow, checkout helper/test, security CI review and additive handover changes; previous handover retained exactly, runbook and relevant test/fixture baseline unchanged. Renewed read-only preflight exit 2 REVIEW: same 24 open PR heads/update times and nine older handover-only overlap reviews, no active holds or base overlap. Unique append preserves security changes, prior exact candidate tests remain applicable; browser execution not repeated or claimed. Owner review and green hosted CI before merge.

### 2026-12-23 – SAT-LASER-14E joint source-only PM-035 review plan

Work-ID SAT-LASER-14E. Verified #2170 merged at `4888a3950e4afbe0be43b3143ad7331c43dd90b5`; PR-head Actions 51431941894, 51431941922, 51431941928 success. #2171 verified merged at `e624e3366582fe7b1cfb8989af4b79724a051531`; PM-035 separate browser adapter and 25-case plan retained. Read current AGENTS, handover, source/data status, project rules/backlog/roadmap/decisions, preflight, PM035 design and actual independent fixtures/adapters. AI inbox open prefix search zero; incoming prior draft/README, #2142 separate communication pilot. Reuse existing two adapters and one future separately approved disposable runtime protocol, no third browser launcher, no new data/product/CI workflow or source of truth. Design and satellite boundaries remain independent. No PM035 graphic decision, font asset, slogan, product UI, feed or customer contract changed.

New manual inert `tests/fixtures/sentinel-laser-pm035-joint-review.cjs` exact raw LF SHA-256 pin of 4 existing files (both HTML and browser runner/adapter), 64 KiB per regular file, no adapter imports or browser execution. 11 declared shared color roles and focus color source parity; explicit synthetic-only categories and no actual geometry/change/class/date/quality/rights/event or customer payload, no calibrated confidence, separate observation support vs footprint and end vs event date. PM035 separate satellite uncertainty vs separately invented completed event; no internal preview refs or candidate categories imported. No data projection. Source plan explicitly 3 satellite profile units and 25 PM035 profile-case units (not equivalent or aggregated into real outcomes). Both observed zero; HOLD and all actual browser/visual/host isolation and customer release false. Shared runtime proposed, distinct contexts, evidence and approvals per spur. No executable selection, download, install, run, source data, customer event, or credential. Exact byte pin requires LF package (PM035 adapter requires exact raw bytes). No claim of rendered color/WCAG, native zoom or screen reader acceptance; external provenance/OS-egress/hard process deadline/cleanup and separate owner-approved scope required.

Local `node --check`, `node tests/fixtures/sentinel-laser-pm035-joint-review.cjs --self-test` PASS; mutation/missing byte cases for all four sources, separate authority/observation date/geometry/color/event/PM class and preview leak challenges. --plan exit 2 HOLD, --run refused; actual PM035 adapter --preflight matrix compared exact order and profile dimensions/scale; its mock selftest PASS, previous PM035 map layer DOM/23 declared contrast pairs PASS, satellite shared presentation synthetic DOM and browser runner self-test PASS. Browser --check exit 2 Playwright available, default executable absent, no real browser start. LF SHA-256 new plan `92c269ce60a2f1acae9ee39e80a53de93286f757804e7ad3acb2862cdb481c13`; documentary gate `df9943836fa4a329d96840fffb341fb794427592ef1546312afbc24280553902` (5 added lines binding exact plan without execution, removing them restores previous Git blob 119c16a24fe21eb287ef79a35c9917515ff0af68). Local py_compile, documentary 17/17 (5.864s), broad FTPS 293/293 (56.637s) PASS; Linux synthetic namespace witness observed, Windows isolation and hard OS deadline HOLD. No hosted CI for this candidate yet.

Prepublication: freshly observed 25 open PRs with direct state/head/update and paginated file paths; offline preflight HOLD exit 3 due active #2172 central handover overlap, plus nine older handover-only overlap reviews. No PR published; owner previous repeated wait/refresh preference respected. After #2172 merge recheck fresh main, exact dependencies, current open list and active overlaps; preserve all changes and append only. Next decide jointly with PM035 approved disposable offline browser environment and exact runtime provenance, no-egress/deadline/cleanup before actual synthetic run; human native zoom/screen reader/visual review separate. Geographic pilot and real validation still held on provider scope/rights, Windows isolation and chain/provenance, approved catalog and bounded Luleå acquisition and private archive. No actual provider, owner PC operation, installation, storage or cost.

Renewed publication preflight following owner-confirmed #2172 merge at `ed30fe8bd47020407d0fdc179ab172119330edb9`: three PR-head workflows 51433268617, 51433268605, 51433268380 succeeded. Compare from #2170 shows source-probe workflow/helper/test, security CI review and additive handover only. Current security review re-read; prior handover retained exactly, AGENTS/source/data/runbook/PM035 design and all four pinned sources plus documentary baseline match. Candidate byte hashes unchanged; prior local test results apply, no new browser execution. 24 observed open PRs exact same head/update as directly verified paginated prior census excluding merged #2172. Preflight REVIEW exit 2, no active holds or base overlap; nine older handover-only overlap reviews retained. Technical assessment: unique append on fresh main preserves security changes, older PRs left untouched, no actual conflict or authority implied. Owner review/green hosted CI before merge.

### 2026-12-23 – SAT-LASER-14F runner census #2, repeated HOLD and alternate runtime gate

Work-ID SAT-LASER-14F. Owner completed the existing manual read-only [browser runner inventory #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51436586216), workflow_dispatch on main `b2bff30d8b84048bd065c01a034692d15f778d63`, attempt 1, job 158942889530, completed success, all three steps success and 5/5 synthetic inventory tests. Re-read raw job logs of #2 and [#1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50324351978), job 155235204727. Parsed complete JSON object from each log (not the echoed Python source); all 16 top-level fields recursively identical, including every observed byte size/hash, mode and missing metadata state. Workflow source blob `69053a9d1ee8767211eb467bb85d7a541d69031e` identical to #1's main revision. #2173 merged and all three existing PR workflows succeeded (51434375725, 51434375588, 51434375640).

| Observation | Both runs |
|---|---|
| Runner image | ubuntu24 20261129.29.1, x86_64, nonroot, kernel 7.0.0-1020-azure |
| Chrome package | google-chrome-stable 158.0.8127.88-1 amd64, reported binary owned by package |
| Chrome executable | 309624136 bytes, same SHA256 4d7a44aee38b1a1aa1f8d52b13b76208c6230098dc9a29b47a65d3f3a9c42998 |
| Browser, launcher, sandbox and observed keyring | root owned but 0777 / group-or-world writable; all previously observed fingerprints unchanged |
| APT evidence | exact local origin candidate false; three Release/InRelease paths missing; keyring observation is not trusted reference |
| Namespace | unavailable_hold (reason unknown; no actual browser egress test) |
| Python distribution metadata | interpreter 3.12.3, Playwright null; not evidence about Node Playwright or every environment |
| Decision | HOLD, all six authority/verification flags false, 0 browser cases |

The second success certifies completion of the inventory only. Repeated fingerprints are identity observations, not authenticity, security currency, or race-free custody. No assertion of compromise; no claim about current upstream patch status. Reject the preinstalled browser route as observed. Do not chmod, disable sandbox, elevate, use uncontained fallback or repeat identical inventory automatically. Only reconsider if material image/provenance/isolation evidence changes. No third dispatch proposed on unchanged image.

Local `node tests/fixtures/sentinel-laser-pm035-joint-review.cjs --self-test` PASS; `node tests/fixtures/sentinel-laser-shared-review-browser.cjs --check` exit 2, Playwright present/default browser absent. Exact existing joint plan/HTML/runners remain unchanged. Current source/data/status and project instructions, PM035 selected font and newer design-system checkpoint, existing F1R browser/runbook/isolations and SEC-B2.3 security notes read. AI-review open prefix search zero, incoming prior draft/README; no new mandate. PM035 25-case plan remains bound to older map fixture, not the new component specimen; 3 satellite profile units, PM035 0/25 and F1R 0/8 actual cases separately held, no aggregation or release. Source Sans 3 choice does not authorize distribution.

Next alternative (recommendation for planning only): shared disposable Linux image/VM with a separately verified Node-compatible browser runtime; reuse existing F1R runtime review plan and its independent provenance and containment gates, not the rejected installed Chrome or an unverified mutable image tag. SEC-B3 runtime/package/container provenance is relevant joint dependency. Existing Python image candidate is not a verified Node runtime: exact platform/image digest, trusted distribution/signature or authenticated package chain, browser and Node/Playwright dependency closure, supported versions and independently reviewed custody must be established before choosing exact package. No artifact URL/digest or installed identity fabricated. Stage 1 is documentary review of candidates and available isolation/deadline/cleanup mechanisms, with cost bounds and no software acquisition. Stage 2 separate owner approval for exact metadata-only inventory/verification if needed; no implicit approval to pull images/install/download binary. Stage 3 separately approved synthetic isolation/sandbox/deadline rehearsal before browser execution: no shared credentials/host mounts, no automatic fallback/retry, independently observed OS no-egress, non-root sandbox and confirmed process-tree cleanup. Stage 4 exact one-shot browser approval on same verified package, separate contexts/reports for existing 3 satellite profiles and 25 PM035 cases; separate human visual/native zoom/screen-reader review and separately scoped new PM035 component cases. F1R's own 8 cases and Google metadata/signature holds unchanged. Do not add a new launcher/workflow until architecture and owner scope reviewed. Prefer avoiding extra paid infrastructure; cost and environment choice unknown. No cloud resource creation, owner PC run, provider connection, credential, raster, package, installation or deployment. Geographic pilot prep may proceed offline independently; actual catalog/rights/FTPS Windows provenance and isolation, acquisition, private archive and independent validation gates remain.

Publication preflight 24 observed open PR direct state/head/update and paginated file paths; REVIEW exit 2, no active holds/base overlaps, nine older handover-only overlap reviews (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595). Unique append preserves existing documents, older PRs untouched; not proof of no future conflict. Documentation-only changes; no new broad test execution claimed, no workflow or production edits; owner review and green applicable checks before merge.

Renewed before publication after #2177 merged at `389cbab8c1dc7b510b223a209bf2cfa58674e39d`: compare from inventory revision shows only additive AI_HANDOVER and security CI review. Both runbooks unchanged, all previous handover retained, exact runner/fixture dependencies unaffected. SEC-B3 provenance now explicitly next security gate; coordinate runtime requirements without broadening its existing four-workflow scope or changing any workflow. 24 observed open PR heads/update times unchanged, previous direct/paginated census retained; renewed REVIEW exit 2, no active holds. Unique append after #2177 preserved, no auto-merge.

Renewed after #2142 and #2178 merged at `332598fea65ad0e659713c60ff97c96d2c06a2c2`: #2178 PR UI/source workflows 51437552652 and 51437552575 succeeded. Compare from #2177 shows only AI message batch and PM035 private font preflight/docs/backlog plus additive handover. All prior handover lines retained in order; both runbooks and exact joint browser dependencies unaffected. Re-read font status: private exact TTF/OFL check 63/63 cmap codepoints, no distribution/rendering, separate component/font matrix still prospective. 23 observed open PR heads/update times match previous direct/paginated evidence excluding merged #2142, no active holds; renewed REVIEW exit 2, nine older handover-only overlap reviews retained. Append preserves all latest changes. No actual browser run or new runtime acquisition.

### 2026-12-23 – SAT-LASER-15A one-cell, one-whole-object local pilot rehearsal

Work-ID SAT-LASER-15A. Verified #2179 merged at `f4f1cebaa6126070bee0d55fe5dade690c9afc4c`; documented repeat runner HOLD remains. Continue geographic preparation independently of SEC-B3/browser route. Read current AGENTS, handover, source/data overview, project rules/backlog/roadmap/decisions, PR preflight, local pilot product evidence, independent reference design/orthophoto scope, prior archive selection/private archive, strict source scope, catalog, scan-date/raster QA and reference support. AI-review open prefix search zero, incoming prior draft/README; #2180 separate AI inbox. Reuse actual existing source-scope and archive selection (_selection validates full synthetic transcript/MLSD listing incl unselected rows); no new listing, raster decoder, storage, reference or activation path. Existing documentary proposed first local-first sample: one 2.5 km index cell and one complete self-contained G3 COG if explicit mapping and limits established. Do not equate metadata cell tiling and object extent, or forecast actual file bytes from geometry. Real nominated Luleå cell, object/directory, product permissions/rights, capacity, bytes, dates and provider profile still unset.

New inert `scripts/sentinel_reference_laser_local_pilot_contract.py`: closed artificial scope, exact one cell and one explicitly mapped complete/self-contained G3 object, separate cell and whole-object integer bounds/containment, independent tiny fixture ceiling for declared transfer bytes, whole object area and proposed time limit; strict source and entire-listing selection, exact declared size match; retain one or multiple scan-date candidates with zero pixel dates resolved (never infer from modification, filename, publication, single candidate). Separate exact receipt binds validated source plan, intent, mapping and actual selection digest; stale or forged binding rejected. Example artificial 6x6 cell, 8x8 entire object, 1000 listed bytes vs geometry, two candidate days, 0 pixel dates. Invented 64 KiB, 4096 pixels and 30 s maxima are only test values, not real transfer or coverage budgets; no actual deadline verified. One mapping census flag is fabricated and does not prove complete real catalog or unambiguous actual mapping; no actual geography or coverage. Report exposes aggregate counters only, always HOLD, no customer release or provider/owner/rights/date/capacity/format authority.

Local py_compile PASS, documentary 17/17 (4.664s) and broad FTPS 293/293 (51.070s) PASS after fixing initial test-only missing json import. New existing test-method subcases independently construct source/intent/geometry/listing and digest oracle, exact child selection call, one/two dates, same or larger whole object, reject malformed/partial/multiple/sidecar-dependence, missing coverage, stale/fake receipt, size/area/time bounds, malformed unselected row/duplicate/incomplete listing, unexpected authority and CLI arguments. Guarded network/files/process calls in pure test, inert CLI. LF SHA-256 script `ab6bb9bdd777c0d660e73d58ffe2243f195f56d22d69d5ff1608a964bbd0f1f0`; documentary gate `87418879f8c8b17c633319bdcf8a30a670e9c146f2a9f53fd82f23114623cec6`. Removing added method/call restores former exact Git blob 93eeb3ad8d84bb7aedf7be6b1991298cdfeb8157. Existing named test count and workflows unchanged; current documentary test path triggers existing synthetic CI and whole scripts/tests checkout includes new file. Script is not separately named in existing path filter; do not make independent change without updating the test pin. Windows isolation/chain/hard OS deadline/provider scope remain HOLD; Linux synthetic namespace observed only. No actual provider, owner PC, data, storage, setup or cost. Hosted CI pending candidate publication.

Next 15b: prepare exact evidence requirements for pairing two temporally distinct deliveries (G2/G3 only if documented available; distinct generation/date/custody and comparable coverage) without assuming historic presence; keep initial one-object engineering pilot distinct from two-date change, original 5+5, 2022–2025 independent 60/360 selection and model metrics. Actual listing only after exact service-profile/rights/owner consent, acquisition only after exact object/byte/time/capacity/private staging plan, native isolation and TLS gates verified. Current browser/SEC-B3 review in parallel. No customer output or geographic inference.

Prepublication 25 observed open PR, same prior heads/update plus directly verified #2180/#2181 file paths. HOLD exit 3 due current AI_HANDOVER overlaps #2180 and #2181; nine older handover-only overlap reviews retained. No PR published, local candidate and exact code blobs preserved. Owner prior wait then recheck preferences respected. After both merge, re-read main and exact dependencies, fresh preflight, append preserving all latest changes. No auto-merge.


Renewed after #2180 and #2181 merged, current main `48972c6038c1d224895db1051b833036945e461e` also includes later CI-CONFLICT advisory/post-publication review improvements (#2185 and related changes). Compare from #2179 shows AI inbox, PM035 component/font matrix and coordination tools/docs; no pilot target/dependency changes, runbook unchanged. Existing documentary baseline 93eeb3ad8d84bb7aedf7be6b1991298cdfeb8157, archive selection/source scope/scan-date exact blob identities retained; exact candidate bytes and earlier local tests remain applicable. PM035 0/10 new and 0/25 earlier actual browser cases, no change to 14F hold. 23 observed open PR heads/update match previous direct file inventory excluding merged #2180/#2181; renewed current offline preflight REVIEW exit 2, no active holds, nine older handover-only overlap reviews. Unique append preserves latest work. Follow new post-publication review of own PR using exact independent creation receipt, fresh census and actual mergeability before recommending merge. This workstream is not part of reservation pilot and does not write its ledger. No auto-merge.

SAT-LASER-15A CI correction (#2186): hosted run 51451906755 Linux synthetic success, Windows parallel (0) fails documentary test_success_is_still_blocked at raw source SHA-256, Windows aggregate fails consequentially. Observed digest 38bc0a1c9babdc0ef2396454426ed903cb15670aad3638bccb7ed66b99238571 reproduced exactly by LF-to-CRLF conversion of unchanged pinned source. Append exact filename `text eol=lf` to scripts/.gitattributes following existing pins. Isolated Git checkout with core.autocrlf=true confirms index/worktree LF and exact original SHA-256 ab6bb9bdd777c0d660e73d58ffe2243f195f56d22d69d5ff1608a964bbd0f1f0; local compile and documentary 17/17 PASS (5.660s). Source/test pins, test names, workflows, required checks and actual authorization HOLD unchanged. Fresh census same base and 23 other observed open PRs, no current overlap; REVIEW nine older handover-only overlaps. Hosted rerun remains pending. No actual provider, owner, raster or storage operation.


### 2026-12-23 – SAT-LASER-15B distinct delivery custody and comparable cell rehearsal

Verified #2186 merged at main 6929a56d0143363616eba9443e7a75987d4fcef7; all three workflows for corrected head a9a06f0418f12b94365a12d068bf544d4ac6643c completed successfully (including Sentinel Windows aggregate). Read current AGENTS, handover/source/data status, project rules/backlog/roadmap/decisions, PR preflight and pilot runbook, relevant local pilot, scan-date, raster QA and change-feature contracts and documentary gate. Open AI-REVIEW prefix search none; incoming README and prior draft observed. Mistral #2187 is distinct workstream, active handover overlap, no reservation ledger action.

New inert scripts/sentinel_reference_laser_delivery_pair_contract.py composes two exact 15a whole-object plans, each with independent fixture delivery identity, explicit fixture availability, complete listing/selected object, opaque invented original bytes matching declared size, separately pinned normalization/scan receipt and per-delivery custody. Require distinct original digests and distinct selection receipts (conservative: identical listing/selection is not admitted by this rehearsal even if real historic evidence might later establish distinct objects), identical normalized cell grid, each cell extraction tied to mapped cell and exact index candidate set. Candidate periods must be strictly ordered/nonoverlapping, not inferred from filenames, modification dates or a single candidate. Existing scan QA requires explicit acquisition day for each usable pixel; existing change feature contract supplies exhaustive disjoint pixel census, with zero/low/missing exclusions. Separate pair receipt binds both custody records, actual child feature receipt rebuilt from validated scan receipts. No new classifier or data transformation. Same G3 fixture family only; real historic availability unknown; G2/MRF conversion and cross-generation comparability not claimed or implemented. Opaque bytes and declared normalization binding are artificial, do not verify decoding. Both generation/version identities, object coverage, time provenance, correct normalization and authorization must later be verified against actual documentation/bytes, no assumed equivalence or availability. All returned actual flags false and decision HOLD.

Independent four-pixel oracle: 2 deliveries, 1 metadata cell, 24 declared fixture bytes, before two days and after one day, 3 eligible paired pixels (one loss, equality, gain) and one excluded. Reject absent availability, duplicate delivery, extra authority, malformed whole-object plan, mismatched byte count/hash, fake normalization, missing date association, mismatched cell/index, different grid, same raw bytes or selection, overlapping/reversed candidate periods, stale/extra pair pins, no common usable samples. Guarded network/files/process APIs and inert CLI. Local compile PASS; documentary 17/17 initial PASS (4.930s); final broad FTPS 293/293 (52.542s) PASS after test-only cleanup of fixture literal. Existing test identities and workflows unchanged; exact source LF SHA256 6263722190742f33994e3401aca1d2ce8dac767f4a2c2aca6a418386bc8a9658, Git blob d0f8ef165483109f282b8b91a5ff24b44307ee44; test SHA256 776e8d596aa17b1d675c564fc9573a3da597e0d41ce18bbafd52caaedc53ccbc, blob c38a4095d69b8f1ea44a215aefc35b442756c806. Exact filename LF rule appended to scripts/.gitattributes candidate; isolated core.autocrlf=true checkout confirmed exact same pinned SHA and working-tree LF. Existing documentary path triggers hosted synthetic check; do not independently change new script without updating pin. Hosted verification not started.

Preflight 24 observed open PRs, 23 unchanged direct/paginated evidence plus individually observed #2187 paths; HOLD pr_2187_recent_overlap central AI_HANDOVER only, nine older central-only overlaps. No PR published. Wait according to Robert's established preference; renew main, source pins, exact scope and fresh census after merge. Preserve all newer append text, no auto-merge. Next 15c prepare actual Luleå geographic nomination and exact coverage/size/time permissions packet offline; no listing/download without service profile, rights and fresh owner authorization, isolation and TLS gates. Browser 14f SEC-B3 HOLD, independent 5+5, 2022–2025 60/360 selection and model metrics unchanged. No actual provider, data, owner PC, storage, production or cost.

Renewed after #2187 and #2188 verified merges to 5f564b0c08b6d68fb6163497b264ffec3717a1a8: comparison shows only reservation rehearsal and PM035 photo preflight changes, no satellite source/dependency change; same original test/attributes/runbook blob identities and prior final 293/293 results remain applicable. #2188 held earlier publication due central handover. Fresh 23 other observed open PRs, no current overlaps, REVIEW nine older handover-only overlaps. No auto-merge; post-publication review required.

### SAT-LASER-15C – Luleå geographic nomination plan (offline, provisional)

Nominate Luleå municipality (2580) only for the first engineering sample; no exact cell, coordinate, object or property is nominated yet. Existing SKOGSKOLL_SOURCE_STATUS.md and SKOGSKOLL_DATA_OVERVIEW.md record the earlier documented cadastre/spatial snapshot `20261202T180727Z` with 692 Luleå polygon events (Boden 939 excluded from this pilot), canonical paired-cohort SHA-256 `9e9a9e7f6e0e2206a1c9c49d9d40c421d578989aa356c2582ce15ff7b5fc0325`. This is a historical event inventory, neither a current complete inventory nor independently verified completed treatment or true class; no raw events or property data opened, copied or used here. Existing five-polygon Sentinel pilot (3 Luleå, 2 Boden) is separate metadata/probe evidence, not proof of raster overlap or harvested condition. Reuse an approved pinned municipality geometry/event roster only after separate evidence/rights review. Do not select on height loss, predicted class or visible model outcomes.

Proposed nomination order: (1) obtain authorized official index metadata and exact source/version/digest and municipality boundary in EPSG:3006; intersect polygonal coverage with Luleå, preserve exact native geometries and record all candidate cells, rejected rows and reasons; a point/partial boundary or broad footprint is not proof of full cell coverage. (2) deterministic candidate selection independent of class model: require full mapped cell coverage for first single self-contained G3 COG, exact distinct documented source delivery identity, exact complete catalog and mapping, independent byte limit and separate permitted time/capacity plan; order eligible index IDs by canonical identifier only after complete bounded enumeration, no fallback on missing evidence. First technical sample max one 2.5 km index cell and one full object only, if authority obtained. A 2.5 km square represents nominal 6.25 km² and 6.25 million 1m pixels; not a transfer estimate or actual raster footprint. Do not nominate name/path or infer dates from filenames/mtime. (3) after single-object QA, independently decide whether a second temporal delivery exists for same comparable cell/grid; G2/MRF compatibility still unresolved, no presumed historical availability. Separate acquisition consent and budget for second object. (4) independent reference selection for verified clearcut/thinning and unchanged/challenge/unknown conditions using independent documented actual treatment/reference and separately licensed orthophoto or equivalent, not planned event alone; prevent spatial/temporal leakage, preserve original 5+5, 2022–2025 60/360 selection and held-out metric design; do not choose a favourable initial cell as representative accuracy evidence. One cell may lack either class; report explicit denominator/unknown and stop rather than expand automatically. Sentinel overlap is not automatic independent truth. Actual candidate count, cell ID, object mapping, sizes, date coverage, reference counts and precise storage/transfer limit all unknown.

Readiness record before any actual operation: exact product/account rights and scope, separately approved one-shot catalog (no RETR), independently verified isolation and TLS/chain, nominated exact cell/object, declared bytes and explicit maximum time/size/reserve, owner-approved private staging and source/format/date QA, verified archive custody/readback. No provider request, real raster or event read, owner PC run, storage operation, new authorization or budget from this plan. No production/customer output. This is a planning-only 15c substep, not executed geographic selection or qualification. Next after 15b merge: implement a closed synthetic deterministic nomination/geometry/receipt gate and independently verify it against prior single-object and pair contracts; actual data selection remains HOLD pending prerequisites.


### 2026-12-24 – SAT-LASER-15C geographic nomination integration (offline)

#2189 verified merged at `2f708658147a72218eee530a4f3653a9525650e9`; three PR workflows success. #2206 verified merged at `05c05a6c590a0a47c9ff1fe48194532155739e99`; old HOLD respected. Compare from prior base 2c00c565dd4f0bbd45506a03401981bec716d142 only PM035/central handover changes; pilot/test/dependency blobs unchanged. Previous chat's 5/5 local candidate was not available at first; conservative replacement reconstructed from merged 15C plan, preserved and checksum-verified on resumption. Exact bounded artificial rectangle roster (max eight), canonical fixture IDs, strict typed complete census and individual 15A whole-object plans for all rows, disjoint cells, full municipality coverage only, independent receipt binding scope and all pilot receipts. Partial and boundary-only do not qualify; absent/invalid/ambiguous evidence stops rather than fallback. 15B pair must independently pass and include selected exact pilot receipt. Independent four-cell fixture: 2 fully covered, 1 partial, 1 boundary-only, canonical b independent of order; malformed, duplicate, stale/overlap, no covered cell, unbound pair and CLI refusals. No actual geography, actual cell, catalog completeness, real EPSG:3006 polygon intersection, rights, availability, owner authority or raster operation. Fixture bounds/limits not actual transfer budget. Always HOLD, no customer release.

Python 3.12.16 compile PASS; documentary 17/17 (3.711s) and final broad FTPS 293/293 (50.955s) PASS with current exact dependencies and presentation fixtures restored; first attempts had missing locally materialized dependencies/fixture, resolved without candidate code changes. Linux synthetic namespace witness only; actual Windows isolation/hard deadline held. Source LF SHA256 b48d6ddb1718537671842507fe2069e56bde37e2e2d876672adc1c8000036ec7, test SHA256 a892f270284d77b03ce9e1ba7169710aad430acf9adebbbd95c36af6244e2600. Existing named methods and workflows unchanged; exact filename LF rule, existing documentary test path triggers existing hosted synthetic check. Prior #2207 active central handover HOLD respected; verified merged at `4df5557ae659c9944f514c155626071e600f136f`. Compare since prior base shows only security test/review and handover changes; all pilot/test/dependency blobs unchanged. The final regression results remain applicable. Renewed preflight 23 directly observed open PR, no current overlap, nine older central handover-only overlap reviews, REVIEW exit 2; no auto-merge. Unique append preserves earlier text. Next after owner merge: verify hosted controls, prepare exact private metadata/rights/capacity/owner decision packet and separate real geometry/source nomination gate; no actual listing/acquisition without separate consent and prior isolation/TLS gates. 15D private archive and 16 Sentinel validation follow after independent acceptance. No provider, actual raster, storage, owner PC, production, workflow, permission or cost action.


### 2026-12-24 – SAT-LASER-15C-READINESS – exact private nomination decision packet

#2208 verified merged at `3eeb1341fb5775b52f4eb2ed0f1a996229bb649b`; Sentinel independent reference synthetic contract, customer UI and snapshot PR workflows all success. Existing 15C rectangle fixture not a real geographic selection. Reuse earlier [geographic input inventory](SENTINEL_LULEA_BODEN_GEOGRAPHIC_INPUT_INVENTORY_2026-12-18.md) and [boundary census](../scripts/sentinel_reference_boundary_2025.py): #1734 historical read-only review of existing private 2025 ZIP 5962980 bytes SHA-256 f8ecef5ca39fedc6bbb31ddb952050ebeb584a15f7f0fa881a54167faba5090e and GPKG 10981376 bytes SHA-256 94edf29c9b2041bc1a207e58531e37db7b94e34e73cda6ed7aafb4fcce91a2c4; exact member equality, declared 2D MULTIPOLYGON EPSG:3006, 290/21/1 layers, exactly one municipality code 2580. No new read, current availability or actual geometry acceptance. No supplier attestation, historical boundary equivalence or land/forest mask. Proposed fixed 2025 study geometry solely for engineering sample; separate owner review of reference-time policy and boundary-source reuse before real selection. Older 2022–2025 5+5, 60/360 and independent truth gates unchanged.

Actual private decision packet (all unresolved unless specifically documented above):
1. Boundary: exact already archived files, validated prior byte pins and current custody, fixed study time, source rights; obtain approved read-only private copy only if needed, rerun exact census, validate native 2580 polygon with reviewed geometry engine. Do not repair, reproject, buffer, simplify or assume legal/historical stability.
2. Index: authorized official product/version/schema/CRS and bounded complete index extent/cell roster, source byte/pagination digest and explicit geometry/mapping custody; exact index location/service and current source scope unknown. Request metadata-only scope separately, no provider listing, no RETR or equivalent. No guessed filename, real cell, file extent or pixel date.
3. Geometry: reviewed GDAL/GEOS/PostGIS or equivalent existing project runtime provenance, isolation, pin and bounded resource limits first. Actual native execution remains separately held. For valid 2D EPSG:3006 Polygon/MultiPolygon, retain original geometry, verify full-cell covers (including holes/multipolygon gaps), no centroid/bounding-box or rounded area proxy; record touches/partial/outside and rejected/unknown rows, stop on missing evidence rather than rank incomplete census. No actual polygon ingestion/intersection in this candidate.
4. Catalog: after separate service profile, TLS, isolation and owner mandate, bounded metadata listing only; exact one complete independent G3 COG mapping and declared bytes, independent scan-date provenance, no automatic second acquisition. Actual catalog completeness, object ID/extent, availability and bytes unknown.
5. Rights and private local budget: exact source terms/access/bearer scope and private analysis purpose; supplier contact not made. Exact free/reserve bytes and explicit maximum transfer bytes/time independent from geometry; preserve 3x local coexistence plus reserve, stage outside sync, no cloud writes or auto-fallback. Cost unknown; real owner consent separate and bound to exact review packet; no authority inherited from fixture.
6. Only after separately verified gates and approval, nominate one actual cell/object; second historical delivery and raster archive are separate decisions. No Sentinel class metrics, imagery or customer release.

New inert `scripts/sentinel_reference_laser_nomination_readiness_contract.py`: validates existing 15C nominated exact pilot plus six exact invented observation lanes (boundary index, coverage predicate binding both geometry pins, catalog, rights, transport); no actual geometry engine, no computed coverage, fixed artificial statements only. No raw names or real coordinates, no authority. Local-only archive envelope reused, 3x coexistence + reserve, budget/time at or below 15A plan, no second object or cloud, separate receipt binds nomination, observations and limits. Independent fixture b: 12 declared fixture bytes, 36 local coexistence + 5 reserve, 10 fixture seconds, 0 cloud bytes, owner not requested. These are not real limits. Reject unbound, stale, malformed, missing or contradictory fixture evidence; false covers, alternative predicate, repaired geometry, bbox/centroid, wrong CRS/cell/digest, two objects, missing rights, runtime start, spent/cost/second/cloud flags, inadequate reserve/size/time, stale receipt or added authority. Network/files/process guard and CLI refusal. Python 3.12.16 compile PASS; documentary 17/17 (4.389s), broad FTPS 293/293 (52.006s) PASS. Existing named methods and workflows unchanged; new script LF pin SHA256 f9cfd4a87dc27b9f59702f08a6226e0bea5b2e9ab5974b19775dccb55e5d883d; new documentary test SHA256 b00bcd2e6dd21336bbd604f6becbb2d0e21ac78794f8a1be98063a8596b62322. Actual native Windows isolation/hard deadline, GEOS provenance, TLS and rights HOLD. #2209 active AI_HANDOVER overlap, 24 observed open PR, nine older central-only overlaps; offline preflight HOLD exit 3. No PR published. Wait for #2209, renew main and target pins, fresh preflight and update this note before publication, no auto-merge.

Renewed after #2209 verified merged at `303ef542d48de9e1e54cf02b3af60cc69e1f82ec`: compare from #2208 only security test/review and shared handover changed; exact candidate/test dependencies unchanged, all local test results remain applicable. Prior HOLD respected. 23 observed other open PR, nine older central-only overlaps, no active target overlap, REVIEW exit 2. Unique append preserves latest work; post-publication review and owner merge only after green controls.


### 2026-12-24 – SAT-LASER-15C-BOUNDARY-HEADER – private boundary-header and runtime qualification

#2210 verified merged at `f92317159d86e424b895495b53396562297ec4a2`, three PR workflows success. The prior 2025 boundary census (#1734) observed exact archived 2D MULTIPOLYGON EPSG:3006 schema and unique code 2580, not geometry values. Reuse fixed candidate and previous byte pins, not a new order. Source-rights and analytical reference-time policy not settled. No OneDrive/private file reads now.

Read-only static inventory on current disposable Linux workspace (Debian 13, not owner Windows): active Python 3.12.16/SQLite 3.55.0 version observation, Python Shapely/pyproj/GDAL/psycopg/geopandas distributions not found. /usr/bin/ogrinfo exists, SHA-256 8d6190a8ac360e4f2ffafd49a5ae3437f275c247e5379bcfa00e3dfe33c24cc7, ELF NEEDED libgdal.so.36 plus C++/C runtime. libgdal.so.36 symlink target name libgdal.so.36.3.10.3, SHA-256 6dcf0cf936e06c34552c2b25f10fd6155e8c1f6912d76c7ce26dfdf06bda3e34, 50 directly declared NEEDED libraries including libexpat.so.1, libgeos_c.so.1, libproj.so.25, libsqlite3.so.0; GEOS C lib target name libgeos_c.so.1.19.2 SHA-256 50a74a5e45e18803ee2af907724cfc824add2294b9d273849e8f206bcf45591f and declared libgeos.so.3.13.1 dependency. PROJ target name libproj.so.25.9.6.0 SHA-256 8290d3e1116139cea04d2e74336aa077d8974f3e3c285e1a2420c1f210973fa4; expat target name libexpat.so.1.13.0 SHA-256 36e7e50d21edcabed383bfddc594bb261c1c7cce456afdf23c5f53e849cda67c; SQLite target name libsqlite3.so.0.8.6 SHA-256 317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715. dpkg-query package list zero records and no owner for ogrinfo; not verified builds, loaded-runtime dependency closure, advisory status, provenance or owner environment. No claim of exact library versions from filenames. Static readelf/hash only, no ogrinfo/GDAL/GEOS/PROJ execution or package installation, no package solve, no new registry search. Prior [native hold](SATMOSAIK_NORRBOTTEN_CONDA_NATIVE_ADVISORY_HOLD_20261217.md) remains; direct XML dependency is an additional reason not to infer safety from using GPKG. Existing disposable PostGIS #5 and multi-session #2 are synthetically successful historical separate scopes; not authorization for geometry/header or new dispatch. Reuse reviewed engine only after separate runtime provenance, dependency and advisory review, isolation and explicit approval.

New [pure header/root screen](../scripts/sentinel_reference_laser_boundary_header_contract.py) based on [OGC GeoPackage 1.4 section 2.1.3.1.1/table 5](https://www.geopackage.org/spec140/index.html): admit exact 17 or 49 bytes (8-byte standard header, optional 32-byte XY envelope, nine WKB root bytes), independent header/root endian, expected 3006, normal nonempty flags, 2D MultiPolygon root type 6, bounded declared positive part-count against total byte size. Plausibility finite ordered XY envelope, not topology/coverage; no envelope acceptable as header-only, no geometry extent inferred; reject unsupported dimensionality/extended/empty/reserved, wrong SRS/root, truncated/oversize prefix, bad endian/root count, nonfinite/inverted envelope. Maximum declared geometry bytes set conservatively to known GPKG file size 10981376, root part cap 100000 is engineering policy not actual count. Exact prefix digest, aggregate summary only; no coordinate values returned; no WKB polygon body traversal, native reader, SQL or file entrypoint. Even syntactically plausible header may have invalid WKB body or fake envelope, no actual flags true. Independent 8 accepted endian/envelope combinations and malformed cases; CLI inert and guarded network/file/process calls. Python 3.12.16 compile PASS, documentary 17/17 (3.872s), broad FTPS 293/293 (50.705s); existing named methods/workflows unchanged, LF source SHA256 f0c2006aa35cc4dee594cdd0106332ae5c07456419a0f79c70f6b1704918d74f, documentary SHA256 8a87972a1a5b17b2ad2ccf45b3fd1569b473bb9e09292bba581533b9b6d09735. Actual Windows isolation/hard deadline and native holds unchanged.

Proposed next owner decision, not approval: fixed 2025 study geography for initial engineering sample only; reuse exactly existing private `kommun-lan-rike_2025.zip` 5962980 and `kommun-lan-rike_2025.gpkg` 10981376 bytes, combined 16944356 expected bytes; one read each, only if still exact same expected hashes documented in #1734, no supplier call, no retry if drift, no new data or cost. Propose max five minutes, separate enforceable transfer/cleanup review. First prepare fixed private read-only adapter for exact source and current runtime; re-run existing source-byte/schema/identity census, then immutable query of just `kommun` row code 2580 and county 25, exact count one, typeof BLOB and length. Read first 8 bytes only to determine envelope flag, then exact header + root prefix 17/49 bytes, no full geometry returned or persisted (SQLite page reads are not bounded to prefix bytes, and must not be claimed so). Bind private receipt to whole-file verified pin, query scope, exact prefix digest/length and separate runtime evidence. Return aggregate-only summary and remove temporary copies; no real polygon parse, extent export, WKB-body validation, provider listing or raster, no Azure/OneDrive writes. Any missing evidence or changed pin HOLD. Actual receipt, rights, owner authorization and runtime acceptance absent. Separately decide actual polygon runtime, synthetic geometry covers including holes/islands and verified index source after header review; 15D and 16 unchanged.

Preflight HOLD exit 3; pr_2211_recent_overlap; no PR yet. No auto-merge; fresh post-publication review after creation.

Renewed after #2211 verified merged at `afcf883978b4999ada2bdeb949848285d3e01b64`: compare since #2210 only PM035 and shared handover changed; exact candidate/test dependencies unchanged, all local test results remain applicable. Prior HOLD respected. 23 observed other open PR, nine older central-only overlaps, no active target overlap, REVIEW exit 2. Unique append preserves latest work; post-publication review and owner merge only after green controls. Robert reported merge but has not yet approved proposed OneDrive read; no actual boundary read started.


### 2026-12-24 – SAT-LASER-15C-BOUNDARY-READER – fixed local header review

#2212 verified merged at `9d5660c07ba6ff1fa567242cb2f1664f1b78eb39`, three green PR workflows. Robert approved conditional one-shot scope as proposed in #2212. OneDrive metadata-only search found exactly one matching each named ZIP (5962980) and GPKG (10981376); sizes agree with #1734; metadata does not prove bytes or content identity. No original file content fetched. Connector raw fetch exposes no enforceable end-to-end hard deadline or verifiable temporary reference cleanup; consent unconsumed and actual read HOLD. No supplier, raster, native GIS, cloud writes or additional cost authorized. Private connector identifiers not published.

New local-only `scripts/sentinel_reference_laser_boundary_private_review.py` binds the unchanged #1734 read_pinned/member_bytes/census source (Git blob b2d3b2eb8bd47c9f8bcec49adcc032153ca25d) to immutable read-only SQLite on private temporary DB, exact expected Python 3.12.16/SQLite 3.55.0 versions, cooperative monotonic checkpoints and progress handler, trusted_schema OFF/query_only ON. Fixed target 2580/25/Luleå kommun, exactly one, typeof BLOB/length/first 8 then exact 17/49 header+root prefix; compares first eight, screens with #2212 pure contract, returns aggregate pin/census/scope/prefix digest only. No full BLOB materialized by Python, physical SQLite page reads may exceed prefix, no coordinate values or actual topology/coverage proof. Temporary DB cleanup only; caller-owned originals, hard deadline, provenance and actual approval verification are deliberately not asserted. CLI inert even with owner-approved argument; separately supervised caller required. Deadline is cooperative, not hard I/O timeout. Synthetic real SQLite/ZIP/census with 290 municipalities, 21 counties, exact synthetic byte pins, malformed/duplicate/missing row, incompatible runtime and expired deadline before file read, pin drift refusal, 17/49 projections, false authority and invalid body not validated. Compile PASS; documentary 17/17 (4.491s), broad FTPS 293/293 (52.919s) PASS. LF script SHA256 b53c56b7a3aa269c25e61ae638c62bff9a6bcb3b4e6bdf715c092bb750b1e56f; documentary SHA256 0b899183a3a97382b4f1a5f372b44ba7c115fc0188b3f2e7c5f48e70c8bf5ef2. Not actual runtime qualification. Preflight HOLD exit 3 due to active #2213 AI_HANDOVER overlap, 24 open PR, nine old shared-only reviewed overlaps. No PR publication. After #2213 merge renew main, source pins, fresh preflight; then independently qualify supervised transfer/cleanup before using one-shot owner approval. No actual geographic nomination or raster; 15D/16 remain planned.

Renewed after #2213 verified merged at `1f3e3e294e7387da09846dd033e0ba72ddedc57b`: compare from #2212 only central handover and AI review direct submission changed; exact candidate/test dependencies unchanged, previous 17/17 and 293/293 remain applicable. Prior HOLD respected. 23 observed other open PR, same nine older central-only overlaps, no active target overlap, REVIEW exit 2. Unique append preserves latest work; owner merge only after green controls. No private file read or consent consumption.

Renewed after #2214 verified merged at `00dc19913657c133aac7ecb00803d22e96dfa979`: late #2214 handover overlap respected before branch/PR creation; compare since #2213 contains PM-035-only code/docs and shared handover. Candidate and test dependencies unchanged; prior 17/17 and 293/293 remain applicable. Fresh 23-open-PR inventory retains the same nine older shared-only overlaps and no active overlap; REVIEW exit 2. New base and append preserve PM-035 handover. No private source read, consent consumption or raster.


### 2026-12-24 – SAT-LASER-15C-BOUNDARY-TRANSFER – bounded synthetic two-file staging

#2215 verified merged at `0e25478979a7698b822948c4d52e7099b322925d`, all three PR workflows successful. Conditional owner one-shot approval remains unconsumed. New [fixed synthetic rehearsal](../scripts/sentinel_reference_laser_boundary_transfer_rehearsal.py) models the two-object transfer seam with only invented in-memory bytes, two fixed synthetic names, write-once exclusive creation, per-object cap, exact length/digest, one attempt per object; no real ZIP/GPKG parsing, owner paths, provider, URL, credentials, connector or GIS. Separate spawned POSIX worker, parent-owned private stage identity, no accepted receipt before clean child exit, independent bounded file verification, exact two names, no symlink, hardlink or extra artifact, no worker-controlled object deserialization. Parent reserves 1.5s for bounded terminate/kill/reap via existing fixed supervisor, then observes cleanup of only its own stage and absence before synthetic acceptance. Parent checks total observed time; filesystem cleanup/process start may still block and no actual OS hard deadline, secure erasure, Windows containment, remote transfer cancellation or remote reference cleanup is asserted. CLI HOLD including owner-approved argument. Synthetic tests complete, short, overflow, same-size drift, first/second stalled transfer, stalled after receipt, crash, missing receipt, extra artifact, symlink, explicit cleanup denial; fixed attempt counts, worker exit, no accepted result on fault. POSIX only, unsupported platform HOLD. Compile PASS; 17/17 documentary (10.224s), 293/293 broad FTPS (57.321s) PASS. Script SHA256 f8583e8ac8f74de64628dd323cb7628088120eaff64d61563285b69ff4746769; documentary SHA256 41b9bd8485e18d60ed553c5abf7e977beb4850dcbb61966b9606e3d0bbe8fae9. No actual source read, native GIS, raster or cloud writes.

Connector schema review only: raw file fetch exposes no caller-provided hard cancellation deadline or verified raw-reference lifecycle cleanup, no new original calls. Actual connector route remains HOLD. Alternative for separate owner decision: owner-local pre-existing byte copies in private non-sync staging, physical residency independently verified (not inferred from OneDrive listing; current physical residency unknown), no hydration, no new supplier call, no transfer of originals to chat, explicit Windows Job/isolation/runtime provenance, exact version/byte pins and separate supervised staging+cleanup qualification. Prior Windows synthetic job evidence is not qualification of this actual route or consent expansion. Either route must prove the agreed two-file/one attempt/maximum five-minute scope and cleanup before actual read; if infeasible ask owner to revise explicit scope, never silently weaken it. No actual geographic nomination or raster; 15D/16 remain planned.

Initial preflight REVIEW exit 2; 23 open PR, same nine reviewed older shared-only overlaps. During tests #2216 opened and now preflight HOLD exit 3, 24 open PR, active shared AI_HANDOVER overlap. No PR published. Preserve local candidate, renew main/pins/preflight after #2216 merge and owner merge only after green controls.

Renewed after #2216 verified merged at `2706f982c2812ade9b4b4f08eabe5bb91d9d8b45`: earlier attempts correctly held while API still showed open. Compare from #2215 contains only separate security fixtures/docs and central handover. Exact candidate dependency blobs unchanged, prior 17/17 and 293/293 remain applicable. Fresh 23 open PR inventory, same nine previously reviewed older shared-only overlaps, no active target overlap, REVIEW exit 2. Unique append preserves latest work. No original read or consent consumption.


### 2026-12-24 – SAT-LASER-15C-BOUNDARY-ROUTE – actual route readiness HOLD

#2217 verified merged at `bdf0c28f1d96e92657933111603246f02419e071`; all three PR workflows (Sentinel synthetic contract, snapshot, UI) success. Existing fixed reader and POSIX invented transfer rehearsal are accepted at synthetic scope only. No new code/test execution or private original content read in this checkpoint.

Inventory-first OD-10/PC-02 read-only metadata search in already connected inventory hierarchy: latest observed ordinary inventory pair dated 2026-12-22 20:02 UTC (21:02 Stockholm), over 36h old at review. Targeted searches for dated 23/24 December returned no results; absence of search results is not proof of no report. No full private inventory content fetched: the observed candidate is stale and documented schema 2.1 lacks physical residency evidence. Scope/completeness and local presence/absence of the two source objects remain unknown. No identifiers, paths, raw inventory or source content disclosed. The previous #2212 approval is unconsumed; no new fetch, supplier contact, download, hydration or cost.

Read existing [Windows owner readiness](WINDOWS_OWNER_EXECUTION_READINESS.md#verifierad-native-json-grind-efter-2105-2026-12-22), particularly W0–W6 review: W0 Restricted owner-reported; W1/W4 build/import observations not independent runtime provenance; W2 fixed synthetic guarded reads not real owner custody/residency; W3 synthetic Job and Linux namespace not Windows owner egress closure/hard deadline/cleanup; W5/W6 owner execution/binding still HOLD. Reuse shared guarded reader/Job qualification if sufficient, not another parallel launcher. The #2215 reader currently pins Python 3.12.16 and SQLite 3.55.0 observed on disposable Linux; owner Windows Python 3.12 reported, exact patch/SQLite/provenance unknown. Do not silently relax pin or prescribe install/policy bypass. Connector raw fetch remains HOLD: no enforceable end-to-end hard cancellation/byte cap and verified reference cleanup exposed. POSIX fixture cannot establish these properties for either live route.

Recommended next owner decision (not approval): consider only existing known two 2025 boundary objects on owner's private PC; optionally manually observe their existing Explorer status/locations without opening, copying, syncing, downloading, pinning/Always keep, recursive discovery or commands; return only both apparently local / one or both cloud-only / unknown and no paths or screenshot required. This is a feasibility hint only, not residency/custody proof. If owner wants to proceed, separately review W0–W4 and exact runtime/normal OS controls, prepare separately authorized synthetic-only Windows qualification of two-file staging+deadline+cleanup before a separate exact local-original disposition. If owner does not have confirmed pre-existing candidate copies, stop local route; do not hydrate or acquire replacements. If the agreed hard end-to-end <=300s (one attempt per source, exact #1734 pinned pair, clean staging) is infeasible, return HOLD and seek a new explicit scope decision; do not make silent substitutions or reuse approval across routes. No original read before verified independent gate, no actual municipal geometry or cell nomination, no raster, 15D/16 planned. Prefer this bounded feasibility question rather than repeating generic synthetic transfer variants.

Preflight 23 open PR, same nine older reviewed shared-only overlaps, no active target overlap, REVIEW exit 2. No open [AI-REVIEW] issue observed, incoming directory contains existing prior draft and README; no new review action. Docs only, source data overview unchanged; no tests rerun because no code change; previous 17/17 and 293/293 and CI evidence stay scoped. Owner merge only after checks.


### 2026-12-24 – SAT-LASER-15D-ARCHIVE-RESTORE – synthetic full-generation recovery

Owner approved continuing 15D offline while private PC is unavailable; 15C local metadata check and original-read approval stay paused/unconsumed. No work on employer device or private originals. New [archive restore contract](../scripts/sentinel_reference_laser_archive_restore_contract.py) reuses the existing private archive plan and canonical manifest identity: caller-provided pinned source manifest must match exact full selected historical generation; all original prior names must still be represented in complete invented archive inventory. Strict bounded generation/name/length/digest rows, case-insensitive duplicate refusal and exact spelling preservation, unchanged archive before/after, distinct recovery generation absent from both archive and working inventories, exact working before plus only the recovered generation after. No replacement, fallback or deletion. Independently validate both artificial archive and recovered bytes against original pinned length/SHA256, not just against each other, one read/create/readback each, explicit create-only evidence, separate 2x additional local staging/recovery and reserve budget (no dedup assumptions). Aggregate receipt binds manifest, source/destination, both working snapshots and unchanged archive inventory; no raw names/bytes returned. Snapshot continuity is metadata only for unrelated generations, not byte integrity or authentication. All actual restoration/write/delete/authority flags false, CLI inert even with owner-approved argument. No filesystem, provider, data access, network, actual cloud archive or original file operation. Test independent oracle 2 files/8 bytes/16 additional bytes + 5 reserve, prior generation and old working row, reordered snapshot parity, stale pin and matching-but-wrong archive/recovered bytes, original drift, case alias duplicate and spelling drift, lost prior/source/working, collision, extras, wrong length, attempt/count/boolean, capacity and I/O guard. Compile PASS; 17/17 documentary (10.962s), 293/293 broad FTPS (61.177s) PASS. Script SHA256 97f02fc90dc1a5ca352165d5c2dddc4036d4bf4bdfe3f826a81b081f9e8f3a84; documentary SHA256 d2a298ce26988b0f561cf5fb492374cd1aef3fac1c745ef68375d85b39cd68ce. Existing archive planner, named tests, workflows, source status and data overview unchanged. Actual archive/restore and 16 remain planned; no real cell selected. Next after publication: bind synthetic recovery to explicit reviewed retained manifest/target-specific archive receipt, qualify actual storage only under separate owner decision after 15C real sample/rights/capacity; no forced rehydration.

Preflight from `1cf3f84d5a1801699d2fb2a19278dfda87d2a8d7`: 24 observed open PR, same nine older reviewed shared-only overlaps and active #2221 AI_HANDOVER overlap, HOLD exit 3. No PR published. Preserve local candidate, renew main/pins/preflight after #2221 merge; owner merge only after green controls. No open AI-REVIEW issue observed, existing incoming draft and README; no new review action.

Renewed after #2221 and #2222 merged, latest main `464c0fbd54ad6c1918551ca3a94116a3c0421025`: compare from original base contains only shared handover and separate PM/AI review documentation and PM-035 fixtures. Earlier holds respected, exact candidate dependency blobs unchanged. Previous 17/17 and 293/293 remain applicable. Fresh 23-open-PR inventory retains the same nine older reviewed shared-only overlaps and no active overlap; REVIEW exit 2. Unique append preserves latest work. No actual data, storage or consent change.


### 2026-12-24 – SAT-LASER-15D-ARCHIVE-CHAIN – synthetic retained archive and recovery integration

#2223 verified merged at `673b8b1f316748d9fea4a945b37c431eeb2e50fd`; PR synthetic Sentinel/UI success, snapshot storage success attempt 3. Earlier snapshot attempt 1 failed the correct cohort provenance gate despite four successful workers: downloaded public CI artifacts matched their logged SHA256, exact revision/inventory/profile and Python matched, package-environment hashes differed; install logs identified rpds-py 2026.9.1 vs 2026.12.2. No CI policy/package change, no claim of permanent fix. Private PC unavailable; 15C local metadata check remains paused and original read approval unconsumed.

New [chain contract](../scripts/sentinel_reference_laser_archive_chain_contract.py) replays existing exact synthetic listing selection, verified copies/manifest and routing envelope, binds separate source and size-only route digests, requires fixed shared fixture generation, sorted per-name file lengths, same hypothetical original local/cloud capacity envelopes (Azure allocation ceiling not measured free space), explicit private OneDrive or Azure target, no fallback/local-only promotion. Retained digest binds selection, archive manifest/binding, route manifest and exact synthetic target/capacity inputs. Recovery must replay identical retained digest before independently applying #2223 full-generation restore contract with separate additional staging/recovery budget. Cross-target, stale manifest/selection/receipt, corrupted bytes, mismatched capacity, target fallback/local-only, changed archive, invalid recovery readback/capacity/shape fail closed. No mutable inputs changed; aggregate receipt only, all actual flags false, CLI inert. This is a replay of invented observations, not authenticity, actual storage custody, cloud cost or recovery evidence. OneDrive and Azure positive independent fixtures, 2 files/8 bytes and 16 additional local bytes. Target switch with individually valid synthetic Azure envelope rejected under retained OneDrive receipt; separately retained Azure fixture succeeds. Compile PASS; 17/17 documentary (11.046s), 293/293 broad FTPS (57.772s) PASS. Script SHA256 3b68fd1ba5b0c5b59fa2a0cbb36ad0c1708181a1d0eab825b124a59c718b8a7c; documentary SHA256 297b36e691b8f2baa904eef573d8493ec775c83349f7a33b393d6a9fc8d46072. Existing selection/archive/route/restore contracts and workflows unchanged; no file/provider/network/cloud write, private data or actual raster. No actual geographic nomination. 15D synthetic chain candidate complete; actual storage and Sentinel validation remain gated.

Initial preflight REVIEW exit 2, 23 open PR, same nine older reviewed shared-only overlaps. During tests #2224 opened; recheck HOLD exit 3, 24 open PR, active shared AI_HANDOVER overlap. No PR published. Preserve local candidate, renew main/pins/preflight after #2224 merge; owner merge only after green controls. No open AI-REVIEW issue observed; existing incoming draft and README; no action. Next after merge: synthetic 16 validation contract review/identify remaining independent validation gaps without duplicating existing metric/holdout fixtures, actual 15C/15D source, rights, capacity, permission and runtime gates retained.

Renewed after #2224 and #2225 verified merged, latest main `8cf0e4fa6995cdac7d347c17d99b787a6aa4a07f`: compare from #2223 contains shared handover and separate PM-035/security files only. Prior active overlap holds respected; exact candidate dependency blobs unchanged. Previous 17/17 and 293/293 remain applicable. Fresh 23-open-PR inventory retains the same nine older reviewed shared-only overlaps and no active overlap; REVIEW exit 2. Unique append preserves latest work. No actual data, storage, CI-dependency or consent change.


### 2026-12-24 – SAT-LASER-16-HOLDOUT-METRIC – bind synthetic holdout custody to metric denominator

#2227 verified merged at `c5df27d60eac1e792e7ea515c1fc840ceae82fa5`; PR Snapshot, UI and Sentinel workflows successful on attempt 1. 15D synthetic archive chain complete; actual 15C private boundary/header, geographical nomination, raster transfer and actual archive/recovery remain HOLD while private PC unavailable. Earlier conditional one-shot approval remains unconsumed.

The existing calibration/holdout custody and two-class metrics were individually rehearsed but accepted separate rosters. New [holdout metric bridge](../scripts/sentinel_reference_laser_holdout_metric_contract.py) replays exact existing custody, derives the metric roster solely from validated group/family/split/support/reference-class data, maps calibration to non-test and holdout to test, requires a receipt binding the exact holdout custody and derived metric result receipt, replays existing metric contract, reconciles denominators and supported strata counts. No external metric roster accepted. Mixed/challenge, unsupported, missing and abstention kept distinct; no synthetic stable prediction or reference truth asserted. Duplicate/omitted or calibration result, invalid disposition, changed label provenance under stale pin, malformed input, extra authority flag rejected; reordered results with renewed receipt preserve census. Independent fixture oracle: 10 groups, 3 calibration, 7 holdout (6 supported, 1 unsupported), 4 candidate/7 total, 1 abstention and 1 missing. Artificial arithmetic only, not accuracy or sample adequacy. No runtime/model execution, fitted thresholds, actual independence or chronology established. CLI inert HOLD; no I/O, network, provider, source data, customer release, or changed consent.

Compile PASS after correcting a local test-source syntax typo; documentary 17/17 PASS (10.408s), broad FTPS 293/293 PASS (58.184s). Script SHA256 95af3f280a9e96a54c395582c4d338b63e8dcf4003edadffe8e5eae385560900; documentary SHA256 d2565d030d884b50cddc2cef13b537eae98fd272c3e11dcb131fb8aa049a926d. Existing contracts and workflows unchanged; LF pin and documentary integration only. Verified exact main test/attributes bases and candidate blobs.

24 open PR census, REVIEW exit 2 with same nine previously reviewed older overlaps limited to AI_HANDOVER (#1255/#1229/#1223/#1186/#1168/#1157/#1072/#839/#595); no active overlap at recheck. Unique append preserves current main; no merge or automatic operation. No open AI-REVIEW issue observed, existing incoming draft and README retained. Next after merge: rehearse binding of candidate result provenance to held-out reference group and frozen policy without inventing actual predictions; then separately design a real validation sample/acceptance protocol and review rights, source, runtime and capacity before any actual execution. Actual 15C/15D/16 remain gated.


### 2026-12-24 – SAT-LASER-16-HOLDOUT-CANDIDATE – synthetic candidate replay and holdout provenance

#2229 verified merged at `bbee2545bae0cfb1ce34d4d28f44ef06301b1aac`; all three PR workflows (Snapshot, UI, Sentinel) successful on attempt 1. Actual 15C/15D/16 stay HOLD, private PC unavailable, original conditional one-shot approval unconsumed.

New [candidate replay bridge](../scripts/sentinel_reference_laser_holdout_candidate_contract.py) validates existing custody, accepts exactly one observation or explicit missing-input disposition for each holdout group, checks invented lineage tokens, and seals sorted group scope plus candidate receipt identities, holdout roster and unfitted policy identity. No caller-supplied classification accepted. Replays existing two-class candidate on exact bound normalized height arrays, scan-date evidence and fictional optical/treatment context. Valid candidate from wrong group extent/date, stale input seal, duplicate or omitted group, calibration row, incorrect lineage, malformed/invalid replay or unexpected authority fail closed. Explicit ambiguity is abstention; missing input is not abstention. Separately joins labels after replay, preserving prediction digest/counts even for unsupported labels. Input seal excludes reference labels; independent label change in fixture changes metric census but not input or prediction hashes. Custody validation occurs before replay, so this is not a truly blind acquisition or proof of prior freezing, independent chronology, actual Sentinel evidence, authentic model execution or production accuracy. All actual flags false; inert CLI, no I/O/network/cloud/source rights/actual data or release. Artificial 7 holdout groups: 3 clearcut, 2 thinning, 1 abstention, 1 missing; one unsupported reference with retained clearcut prediction. 4/7 supported metric candidate coverage; 5/7 when separately rejoined with supported artificial reference. No statistical acceptance threshold.

Compile PASS; initial documentary test failed because duplicate mutation also had invalid lineage (correct earlier rejection); isolated duplicate fixture corrected, documentary 17/17 PASS (10.502s), broad FTPS 293/293 PASS (57.882s). Script SHA256 feafff3f45e9ee797615bc9479a0216f1acf1aad179ca519975ae377351fd415; documentary SHA256 422f4c173756c14e213f91f9eff1e45d30ff294ee9bb24dbf2dcc67aa8592541. Exact main test/attributes bases and candidate blob identities verified. Existing contracts and workflows unchanged; LF pin and documentary fixture integration only.

Initial 23-open-PR census REVIEW exit 2, same nine older reviewed AI_HANDOVER-only overlaps. During tests #2230 opened, 24 open PR, recheck HOLD exit 3 for active AI_HANDOVER overlap; #2230 still open at final check. No candidate branch or PR published. Preserve local patch; renew main/pins/preflight after #2230 merge, then publish only if scope remains clean. No open AI-REVIEW issue observed; incoming draft and README retained. After merge: 16c separately define validation sample and acceptance protocol (rights, metrics/coverage and uncertainty), no actual acquisition or evaluation.

Renewed after #2230 verified merged at `bab08825c68f4c2d1b7e43c7b207ce6c7d94c75b`: compare since #2229 contains only the shared handover and separate PM-035 design/test files. Exact candidate dependency, test and LF-attributes bases unchanged; previously observed 17/17 and 293/293 remain applicable. Fresh 23-open-PR census REVIEW exit 2, same nine older reviewed AI_HANDOVER-only overlaps and no active overlap. Unique append preserves latest main, no source, actual data, storage, workflow or consent change. Owner merge only after green controls and current conflict recheck.


### 2026-12-24 – SAT-LASER-16C-VALIDATION-PROTOCOL – stage proposed actual validation readiness and acceptance design

#2231 verified merged at `43959b678ca8e995076c78d3477ead44b98bae33`; PR Sentinel independent reference synthetic contract, customer UI and snapshot workflows success attempt 1. New [validation acceptance protocol](SENTINEL_LASER_VALIDATION_ACCEPTANCE_PROTOCOL_2026-12-24.md) reconciles existing independent-reference design, transition gate, Luleå/Boden scope and forest-frame plan with laser holdout replay/metric semantics. Distinguishes one-cell engineering/archive, existing 5+5 reference feasibility (not statistical sample), and future independently designed evaluation. Preserve 2580/2582, 2022–2025, fixed feasibility as-of 2026-12-18 and 60/360; no actual selected slot, geographic cell, raster, archive/recovery or source access. Independent eligible actual labels remain documented 0/0. Planned notification archive is not completed-event candidate truth. Reference independence, physical dependencies, blind review, stable observation and source rights required; retain selection shortages and abstentions. Proposed representative/grouped design with separate enriched challenges, explicit estimand, inclusion probabilities/nonresponse/weights and cluster uncertainty; no extrapolation of enriched samples to population precision. Clarifies known-class conditional metrics vs stable/challenge alerts and raw/support/availability/coverage denominators; candidate-only specificity is not stable detection, and unsupported truth never scored. Separate actual data, sample/reference, frozen intent, evaluation and owner-release gates. Numerical precision targets, confidence levels, minimum sample counts/coverage, quotas, risk tolerances and real execution authority UNSET; owner and methodological review before holdout lock. This is a proposed design only, not a new approval or alternate truth source.

Documentation-only (three MD paths); Markdown/table/required-status checks PASS, internal links verified from exact main, new doc SHA256 a9b9348629f80a08a587691a1f3ad038cb62922a4d3492bcd953bc3bb149a49b. No code, tests, workflow or runtime changes; no new model tests run. 23 open PR census REVIEW exit 2 with same nine previously reviewed older AI_HANDOVER-only overlaps and no active overlap; unique append preserves latest main. No open AI-REVIEW issues observed; incoming draft/README retained. Actual 15C/15D/16 and unconsumed earlier conditional one-shot approval unchanged while private PC unavailable. Next after merge: review protocol decisions; actual private boundary/paired raster and independently gated 5+5 feasibility only when private PC and prerequisites available. No further generic synthetic expansion or real execution merely because this document is merged.
