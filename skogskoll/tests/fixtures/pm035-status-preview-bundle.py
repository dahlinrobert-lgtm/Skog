"""Deterministic status-revised owner preview package, ONLY pinned public synthetic fixtures.

No HTTP server, browser, installation, network, private media or deployment.
The archive is a delivery candidate, not an accepted or authenticated website.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

BASE = "8a6e4c619f306e84e114d91b699f080d8a2bdb5d"
MANIFEST_PATH = "skogskoll/tests/fixtures/pm035-status-portal-assets.json"
MANIFEST_SHA = "db324509c87bdb96d185f9f4c4f357b74826e3ed7d4bb6278d0a8999f600d9e7"
ENTRY = "skogskoll/tests/browser/customer-journey/pm035-status-entry.html"
APP = "skogskoll/tests/browser/customer-journey/pm035-status-app-candidate.html"
WEB = "skogskoll/tests/browser/customer-journey/pm035-status-portal-web.html"
INFO = "PM035-PREVIEW-INFO.json"
README = "LAS-MIG.txt"
MAX_ARCHIVE = 256 * 1024
MAX_MANIFEST = 16 * 1024
MAX_ASSET = 16 * 1024
README_BYTES = ("""SKOGSSIKT – STATUSREVIDERAD PRIVAT FÖRHANDSKOPIA
Endast syntetiska testdata. App och webb provar paus/återaktivering.
Ingen publicerad betaversion, skarp produkt, riktig inloggning,
kundinformation, extern karta, privat naturbild eller font.

Ingångssidan finns i:
  skogskoll/tests/browser/customer-journey/pm035-status-entry.html

Extrahera hela arkivet i en ny privat mapp på din privata dator.
Ingångens statiska HTML/CSS kan förhandsvisas lokalt i din webbläsare.
Appens och webbens JavaScript-moduler kan blockeras av file://.
För en fullt interaktiv förhandsvisning behövs en separat granskad
lokal eller privat webbmiljö. Denna kopia innehåller ingen server,
installationsinstruktion, publik adress eller webbläsare.
Använd inte en arbetsgivares dator. Ändra inte webbläsarens säkerhetsinställningar.
Inga riktiga webbläsartester eller visuella acceptanstester har körts här.
Två lokala prototyplänkar, skarpa alternativ är inaktiva.
Returlänken i webbprovet går till samma ingångssida.
Publicering är inte godkänd.
PM035-PREVIEW-INFO.json och manifestet identifierar den exakta källkopian.
""").encode("utf-8")


class BundleError(ValueError):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_regular(root, name, maximum):
    """Bounded checkout read, no symlink or reparse traversal (not an OS sandbox)."""
    parts = PurePosixPath(name).parts
    if not parts or PurePosixPath(name).is_absolute() or any(
        p in ("", ".", "..") or "\\" in p or ":" in p for p in parts
    ):
        raise BundleError("unsafe member")
    p = Path(root)
    root_stat = p.lstat()
    if stat.S_ISLNK(root_stat.st_mode) or getattr(root_stat, "st_file_attributes", 0) & 0x400 or not stat.S_ISDIR(root_stat.st_mode):
        raise BundleError("not a trusted regular root directory")
    for i, part in enumerate(parts):
        p = p / part
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise BundleError("linked source")
        if i < len(parts) - 1:
            if not stat.S_ISDIR(s.st_mode):
                raise BundleError("not a directory")
        elif not stat.S_ISREG(s.st_mode) or s.st_size > maximum:
            raise BundleError("not a bounded regular file")
    with p.open("rb") as source:
        data = source.read(maximum + 1)
    if len(data) > maximum:
        raise BundleError("source above ceiling")
    return data


def members(root):
    manifest = read_regular(root, MANIFEST_PATH, MAX_MANIFEST)
    if sha(manifest) != MANIFEST_SHA:
        raise BundleError("manifest drift")
    rows = json.loads(manifest)
    if not isinstance(rows, list) or len(rows) != 18:
        raise BundleError("manifest scope")
    assets = {}
    for row in rows:
        path = row["path"]
        if path in assets or not path.startswith("skogskoll/") or not path.endswith((".html", ".css", ".mjs")):
            raise BundleError("scope")
        size = row["bytes"]
        if type(size) is not int or not 0 < size <= MAX_ASSET:
            raise BundleError("asset ceiling")
        raw = read_regular(root, path, size)
        git_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if len(raw) != size or sha(raw) != row["sha256"] or git_blob != row["blob"]:
            raise BundleError("asset drift")
        assets[path] = raw
    if not {ENTRY, APP, WEB}.issubset(assets):
        raise BundleError("entry scope")
    info = {
        "schema": "pm035-status-preview-bundle-v3", "sourceRevision": BASE,
        "assetManifestSha256": MANIFEST_SHA, "assets": len(assets),
        "assetBytes": sum(map(len, assets.values())), "entry": ENTRY, "app": APP, "web": WEB,
        "syntheticOnly": True, "actualBrowserRuns": 0, "visualAcceptance": False,
        "collectorParityVerified": False, "qualificationRebound": False,
        "hostingAuthorized": False, "publicationAuthorized": False, "release": "HOLD",
    }
    meta = json.dumps(info, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    return {**assets, MANIFEST_PATH: manifest, INFO: meta, README: README_BYTES}


def build(root):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(members(root).items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data)
    result = output.getvalue()
    if len(result) > MAX_ARCHIVE:
        raise BundleError("archive ceiling")
    return result


def verify(root, archive_bytes):
    if not isinstance(archive_bytes, bytes) or len(archive_bytes) > MAX_ARCHIVE:
        raise BundleError("archive size/type")
    # Canonical byte equality does not extract or decompress an untrusted ZIP.
    if archive_bytes != build(root):
        raise BundleError("noncanonical or altered archive")
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        expected = members(root)
        if archive.namelist() != sorted(expected) or archive.testzip() is not None:
            raise BundleError("archive membership or CRC mismatch")
        if any(archive.read(k) != v for k, v in expected.items()):
            raise BundleError("readback mismatch")
    return {"archiveBytes": len(archive_bytes), "sha256": sha(archive_bytes),
            "members": len(expected), "assets": 18, "actualBrowserRuns": 0,
            "publicationAuthorized": False, "release": "HOLD"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        archive = build(args.root)
        report = verify(args.root, archive)
        # Exclusive new output; no overwrite of a previous deliverable.
        with args.output.open("xb") as target:
            target.write(archive)
        if args.output.read_bytes() != archive:
            raise BundleError("saved archive readback mismatch")
        print(json.dumps(report, sort_keys=True))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"HOLD: {type(exc).__name__}\n")


if __name__ == "__main__":
    main()
