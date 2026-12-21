"""Inert pinned private-input worker candidate. No CLI, no provider, no real run.

The caller supplies already obtained exact source bytes and a synthetic request.
Only the CI test calls the supervisor. Actual local custody, runtime and owner
approval are separate gates, not implied by these byte pins.
"""
import base64
import hashlib
import hmac
import json
import re
from datetime import datetime

SOURCE_PINS = {
    "inventory-owner-report-reader-candidate.cs": "fdf2cf7583dc09a4aa094593e7b4ef058c92b7fd719f85fff5c746a0436e253d",
    "inventory-local-storage-residency-candidate.ps1": "aa4ad76a23b41c405f1086e80f8345876f07b5613ff6fa7d578671d5bc6d12f7",
    "inventory-local-storage-status-candidate.ps1": "729b5c0c187e995821e898aa60a1894346b9344d75ff4450a8e470ae853ee185",
    "inventory-local-storage-adapter-candidate.ps1": "44f0e1f7b24a34218801703fb6503b1d8a02dc766ab165f1e573eb3c165d9828",
    "inventory-owner-status-receipt-candidate.ps1": "1351b89faa5d84b6b9bca713349b3f407c7e0790b5332349b1d169476a4132b0",
}
ALIASES = ("boden_property", "planned_harvest", "completed_harvest")
MAX_REQUEST = 16384
MAX_PIPE = 131072


def _unique(pairs):
    result = {}
    seen = set()
    for key, value in pairs:
        folded = key.casefold()
        if folded in seen:
            raise ValueError()
        seen.add(folded)
        result[key] = value
    return result


def _pieces(value):
    return (type(value) is str and 0 < len(value) <= 1024 and
            all(part and not part.endswith((".", " ")) and
                not re.search(r'[/:*?"<>|\x00-\x1f]', part) and
                not re.match(r"(?i)^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", part)
                for part in value.split("\\")))


def _request(raw, now):
    if type(raw) is not bytes or not 1 <= len(raw) <= MAX_REQUEST:
        raise ValueError()
    job = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    if type(job) is not dict or set(job) != {"schema", "report_path", "bindings"} or job["schema"] != "owner-fixture-1":
        raise ValueError()
    path = job["report_path"]
    if (type(path) is not str or len(path) > 240 or
            not re.fullmatch(r"[A-Z]:\\.+\.json", path) or not _pieces(path[3:])):
        raise ValueError()
    rows = job["bindings"]
    if type(rows) is not list or len(rows) != 3:
        raise ValueError()
    seen = set()
    for alias, row in zip(ALIASES, rows):
        if (type(row) is not dict or set(row) != {"dataset_alias", "root_id", "relative_path"}
                or row["dataset_alias"] != alias or type(row["root_id"]) is not str
                or re.fullmatch("[a-f0-9]{64}", row["root_id"]) is None
                or not _pieces(row["relative_path"])):
            raise ValueError()
        key = (row["root_id"], row["relative_path"].casefold())
        if key in seen:
            raise ValueError()
        seen.add(key)
    if type(now) is not str or re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", now) is None:
        raise ValueError()
    datetime.strptime(now, "%Y-%m-%dT%H:%M:%SZ")
    return job


def prepare_fixture_input(sources, request, now):
    """Return bounded private stdin frame or None, never paths in diagnostics.

    Exact Git blob contents only; no CRLF normalization, no fetching/reading
    files here. A fixture path is a caller-owned CI fixture, not an authority.
    """
    try:
        job = _request(request, now)
        if type(sources) is not dict or set(sources) != set(SOURCE_PINS):
            raise ValueError()
        encoded = {}
        for name, digest in SOURCE_PINS.items():
            raw = sources[name]
            if (type(raw) is not bytes or not 1 <= len(raw) <= 32768 or
                    not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), digest)):
                raise ValueError()
            raw.decode("utf-8")
            encoded[name] = base64.b64encode(raw).decode("ascii")
        frame = json.dumps({"job": job, "now_utc": now, "sources": encoded},
                           ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return frame if len(frame) <= MAX_PIPE else None
    except (ValueError, TypeError, KeyError, RecursionError):
        return None


# Fixed bootstrap: only public code/pins in argv. Private request and pinned
# sources travel over bounded stdin. No dot-source from an unverified path.
_BOOTSTRAP = r"""
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
# Fixed synthetic stage exit codes only; never emit exception text or inputs.
$failure=41
try {
    if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) { throw 'hold' }
    $failure=42
    $stream=[Console]::OpenStandardInput()
    $buf=[byte[]]::new(4096)
    $mem=[System.IO.MemoryStream]::new()
    try {
        while (($n=$stream.Read($buf,0,$buf.Length)) -gt 0) {
            if ($mem.Length+$n -gt 131072) { throw 'hold' }
            $mem.Write($buf,0,$n)
        }
        $inputBytes=$mem.ToArray()
    } finally { $mem.Dispose(); $stream.Dispose() }
    $failure=43
    $utf8=[System.Text.UTF8Encoding]::new($false,$true)
    $frame=ConvertFrom-Json -InputObject ($utf8.GetString($inputBytes))
    if ($frame.job.schema -cne 'owner-fixture-1') { throw 'hold' }
    $failure=44
    $pins=PIN_TABLE
    $code=@{}
    $sha=[System.Security.Cryptography.SHA256]::Create()
    try {
        if (@($frame.sources.PSObject.Properties).Count -ne $pins.Count) { throw 'hold' }
        foreach ($name in $pins.Keys) {
            $prop=$frame.sources.PSObject.Properties[$name]
            if ($null -eq $prop -or $prop.Name -cne $name -or $prop.Value -isnot [string]) { throw 'hold' }
            $bytes=[Convert]::FromBase64String($prop.Value)
            if ($bytes.Length -lt 1 -or $bytes.Length -gt 32768 -or
                [Convert]::ToBase64String($bytes) -cne $prop.Value -or
                [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() -cne $pins[$name]) { throw 'hold' }
            $code[$name]=$utf8.GetString($bytes)
        }
    } finally { $sha.Dispose() }
    $failure=45
    [string]$nativeSource=$code['inventory-owner-report-reader-candidate.cs']
    Add-Type -TypeDefinition $nativeSource -Language CSharp -ErrorAction Stop
    $failure=46
    foreach ($name in @('inventory-local-storage-residency-candidate.ps1','inventory-local-storage-status-candidate.ps1','inventory-local-storage-adapter-candidate.ps1','inventory-owner-status-receipt-candidate.ps1')) {
        . ([scriptblock]::Create($code[$name]))
    }
    $failure=50
    if (-not [InventoryOwnerReportReaderCandidate]::IsExactReportPath([string]$frame.job.report_path)) { throw 'hold' }
    $failure=47
    [byte[]]$bytes=[InventoryOwnerReportReaderCandidate]::ReadExactCandidate([string]$frame.job.report_path)
    $failure=48
    $receipt=New-InventoryOwnerStatusReceiptCandidate -ReportBytes $bytes -Bindings $frame.job.bindings -NowUtc $frame.now_utc
    if ($receipt.decision -cne 'candidate') { throw 'hold' }
    $failure=49
    [Console]::Out.WriteLine(($receipt | ConvertTo-Json -Compress -Depth 3))
    exit 0
} catch { exit $failure }
"""


def fixture_command(powershell_exe):
    """Public bootstrap only; no report path, bindings or source input in argv."""
    if type(powershell_exe) is not str or not re.fullmatch(
            r"[A-Z]:\\(?:[^\\]+\\)*WindowsPowerShell\\v1\.0\\powershell\.exe",
            powershell_exe, re.IGNORECASE):
        return None
    table = "@{" + ";".join("'" + k + "'='" + v + "'" for k, v in SOURCE_PINS.items()) + "}"
    script = _BOOTSTRAP.replace("PIN_TABLE", table)
    return [powershell_exe, "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand",
            base64.b64encode(script.encode("utf-16-le")).decode("ascii")]
