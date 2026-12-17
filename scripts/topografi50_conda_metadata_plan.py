"""Metadata-only Windows conda-forge solve; never install a target environment."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request

URL = "https://github.com/mamba-org/micromamba-releases/releases/download/2.10.0-0/micromamba-win-64.exe"
EXE_SHA = "f8b4284bd4eb1134122eaf93b3ea6c7be567e596de5829e1a6f478e34e41974a"
EXE_BYTES = 11723264
CHANNEL = "https://conda.anaconda.org/conda-forge"
PINS = {
    "python": ("3.12.16", "hb12b558_0_cpython", "c51326f96259254d1f977d131b3bd9a366021f4c96cd3724e9c74ec56fc4983e"),
    "geos": ("3.15.1", "he7359fe_0", "fc28a4209882a254a8892dce1b4ac2d51bcfa2a02a21d7cf8c3d4fe00d75122b"),
    "shapely": ("2.2.0", "np2py312h957dffc_5", "47ee562671600851b6566875a18d437b4c616f44d43c719e141cee0ad6bb5624"),
    "numpy": ("2.5.5", "py312ha3f287d_1", "677c8cfe1d4ffe7e8d2d397175f62dfdeabda8950ae6fa19596173315570b6e2"),
}
MAX_JSON = 2 * 1024**2
MAX_PLAN_BYTES = 512 * 1024**2
MAX_PACKAGES = 128
TOKEN = re.compile(r"[A-Za-z0-9_.+-]{1,160}\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")

def fail():
    raise ValueError("metadata_plan_denied")

def record(r):
    if not isinstance(r, dict):
        fail()
    name, version = r.get("name"), r.get("version")
    build = r.get("build_string", r.get("build"))
    if "build" in r and r["build"] != build:
        fail()
    subdir = r.get("subdir", r.get("platform"))
    sha, size, url = r.get("sha256"), r.get("size"), r.get("url")
    if not all(isinstance(v, str) and TOKEN.fullmatch(v) for v in (name, version, build)):
        fail()
    if subdir not in ("win-64", "noarch") or not isinstance(sha, str) or not SHA.fullmatch(sha):
        fail()
    if type(size) is not int or not 0 < size <= MAX_PLAN_BYTES:
        fail()
    base = f"{CHANNEL}/{subdir}/{name}-{version}-{build}"
    if url not in (base + ".conda", base + ".tar.bz2"):
        fail()
    if r.get("fn", url.rsplit("/", 1)[-1]) != url.rsplit("/", 1)[-1]:
        fail()
    depends = r.get("depends")
    if not isinstance(depends, list) or len(depends) > 128 or any(
        not isinstance(x, str) or len(x) > 256 or not re.fullmatch(r"[A-Za-z0-9_.+*<>=!,| -]+", x) for x in depends
    ):
        fail()
    return dict(name=name, version=version, build=build, subdir=subdir, sha256=sha, size=size, url=url, depends=depends)

def plan(data, *, openblas=False):
    if not isinstance(data, dict) or data.get("success") is not True or data.get("dry_run", True) is not True:
        fail()
    actions = data.get("actions")
    if not isinstance(actions, dict) or actions.get("UNLINK"):
        fail()
    link = actions.get("LINK")
    fetch = actions.get("FETCH")
    if not isinstance(link, list) or not isinstance(fetch, list) or not 0 < len(link) <= MAX_PACKAGES or len(fetch) != len(link):
        fail()
    def indexed(rows):
        result = {}
        for row in rows:
            r = record(row)
            if r["name"] in result:
                fail()
            result[r["name"]] = r
        return result
    links, fetches = indexed(link), indexed(fetch)
    if links != fetches or sum(r["size"] for r in links.values()) > MAX_PLAN_BYTES:
        fail()
    for name, pin in PINS.items():
        r = links.get(name)
        if not r or r["subdir"] != "win-64" or (r["version"], r["build"], r["sha256"]) != pin:
            fail()
    if openblas:
        if "mkl" in links or "libopenblas" not in links or any(
            name not in links or not links[name]["build"].endswith("_openblas")
            for name in ("libblas", "libcblas", "liblapack")
        ):
            fail()
    return {"status": "metadata_plan_candidate", "package_count": len(links),
            "planned_package_bytes": sum(r["size"] for r in links.values()),
            "packages": [links[k] for k in sorted(links)],
            "installed": False, "runtime_verified": False, "security_cleared": False,
            "accepted_reference": False}

def run(*, openblas=False):
    if os.name != "nt" or os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_OS") != "Windows" or os.environ.get("RUNNER_ARCH") != "X64":
        fail()
    with tempfile.TemporaryDirectory(prefix="topo50-solve-", dir=os.environ["RUNNER_TEMP"]) as folder:
        root = Path(folder)
        exe = root / "micromamba.exe"
        with urllib.request.urlopen(URL, timeout=30) as resp:
            body = resp.read(EXE_BYTES + 1)
        if len(body) != EXE_BYTES or hashlib.sha256(body).hexdigest() != EXE_SHA:
            fail()
        exe.write_bytes(body)
        cache = root / "root"
        dest = root / "target"
        home = root / "home"
        home.mkdir()
        # Do not forward repository credentials, proxy configuration, or user package config.
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "SYSTEMDRIVE") if k in os.environ}
        env.update({"PATH": str(Path(os.environ["SystemRoot"]) / "System32"), "TEMP": folder,
                    "TMP": folder, "USERPROFILE": str(home), "HOME": str(home),
                    "APPDATA": str(home), "LOCALAPPDATA": str(home), "MAMBA_ROOT_PREFIX": str(cache),
                    "CONDA_PKGS_DIRS": str(cache / "pkgs")})
        cmd = [str(exe), "--no-rc", "--no-env", "--root-prefix", str(cache), "create", "--prefix", str(dest),
               "--platform", "win-64", "--override-channels", "--strict-channel-priority", "-c", CHANNEL,
               "--dry-run", "--json", "--yes"]
        cmd.extend(f"{name}={v}={b}" for name, (v, b, _) in PINS.items())
        if openblas:
            cmd.append("libblas=*=*_openblas")
        output = root / "solver.json"
        with output.open("wb") as stream:
            result = subprocess.run(cmd, cwd=folder, env=env, stdout=stream, stderr=subprocess.DEVNULL,
                                    timeout=240, check=False)
        if result.returncode or output.stat().st_size > MAX_JSON or dest.exists():
            fail()
        if any(p.is_file() and p.name.endswith((".conda", ".tar.bz2")) for p in cache.rglob("*")):
            fail()
        return plan(json.loads(output.read_text(encoding="utf-8")), openblas=openblas)

def main():
    try:
        if sys.argv[1:] not in (["--confirm-hosted-metadata-dry-run"], ["--confirm-hosted-openblas-metadata-dry-run"]):
            fail()
        openblas = sys.argv[1:] == ["--confirm-hosted-openblas-metadata-dry-run"]
        print(json.dumps(run(openblas=openblas), sort_keys=True))
    except Exception:
        print('{"status":"failed_closed","reason":"metadata_dry_run_denied","security_cleared":false}')
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
