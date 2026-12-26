"""Pure in-memory development-portal layout. No hosting provider, server or deployment."""
import hashlib
import importlib.util
import io
import json
import pathlib
import posixpath
import re
import sys
import zipfile

HERE = pathlib.Path(__file__).parent
LEGACY = "revisions/original-portal/"
LATEST = "revisions/pm035-2443/index.html"
BASE = "skogskoll/tests/browser/customer-journey/"
ENTRY = BASE + "pm035-entry.html"
ENTRY_SHA = "2703636f0f18e43239bbb0c483e0a8531180da70ff2c7f0d4cc5c574f159eabd"
MIME = {".html": "text/html", ".css": "text/css", ".mjs": "text/javascript"}
REQUIRED = (
    "private_host_identity", "owner_access_and_unauthenticated_denial",
    "cost_and_retention_limits", "exact_release_and_http_headers",
    "isolated_browser_and_visual_acceptance", "rights_and_synthetic_only",
    "rollback_and_deletion", "explicit_owner_hosting_approval",
)


def _verifier():
    spec = importlib.util.spec_from_file_location("offline_delivery", HERE / "pm035-offline-review-delivery.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("entry anchor mismatch")
    return text.replace(old, new)


def render_index(entry):
    if hashlib.sha256(entry).hexdigest() != ENTRY_SHA:
        raise ValueError("original entry pin mismatch")
    text = entry.decode("utf-8")
    for name in ("pm035-web-entry.css", "pm035-shell-candidate.html", "pm035-web-candidate.html"):
        text = _once(text, 'href="./'+name+'"', 'href="'+LEGACY+BASE+name+'"')
    text = _once(text, "Skogssikt – välj version", "Skogssikt – utvecklingsportal")
    text = _once(text, "Välj app eller webb. Prototyperna använder endast syntetiska testdata. Skarpa versioner öppnas först efter separat lanseringsbeslut.",
        "Lokal kandidat för utvecklingsportal. App- och webbprototyperna är den ursprungliga revisionen. Den senare kundresan visas separat. Endast syntetiska exempel; ingen publicerad beta eller skarp produkt.")
    text = _once(text, "<h3>App-prototyp</h3>", "<h3>App-prototyp – ursprunglig version</h3>")
    text = _once(text, "<h3>Webb-prototyp</h3>", "<h3>Webb-prototyp – ursprunglig version</h3>")
    text = _once(text, "</main>", '<section class="entry-group" aria-labelledby="entry-current"><h2 id="entry-current">Senaste designkandidat</h2><article class="entry-card"><h3>Sammanhållen kundresa #2443</h3><p>Separat fiktiv mobilprofil 390. Inte samma revision som app-/webbproven.</p><a href="'+LATEST+'">Öppna designkandidat</a></article><article class="entry-card"><h3>Privat beta</h3><p>Ej publicerad.</p><button type="button" disabled>Beta – inte tillgänglig</button></article></section>\n</main>')
    return text.encode("utf-8")


def _link_inventory(files):
    """Check literal local HTML links and declared static from-imports, not browser behavior."""
    links = []
    for path, data in files.items():
        suffix = pathlib.PurePosixPath(path).suffix
        if path == LATEST:
            continue  # exact checked-in preview digest; no interpretation of inline JS here
        if suffix == ".html":
            refs = re.findall(r'\b(?:href|src)="([^"]+)"', data.decode("utf-8"))
        elif suffix == ".mjs":
            refs = re.findall(r'\bfrom\s+["\']([^"\']+)["\']', data.decode("utf-8"))
        else:
            refs = []
        for ref in refs:
            if ref.startswith(("/", "\\")) or ":" in ref or "?" in ref or "#" in ref:
                raise ValueError("unexpected link syntax")
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), ref))
            if target not in files:
                raise ValueError("unresolved literal local link")
            links.append({"from": path, "to": target})
    return links


def layout(archive_bytes, preview_bytes, manifest_bytes):
    q = _verifier()
    q.verify_archive(archive_bytes, manifest_bytes)
    q.verify_preview(preview_bytes)
    rows = q.manifest_from_bytes(manifest_bytes)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        files = {LEGACY + row["path"]: archive.read(row["path"]) for row in rows}
    files[LATEST] = preview_bytes
    files["index.html"] = render_index(files[LEGACY + ENTRY])
    if len(files) != 20:
        raise ValueError("unexpected release roster")
    links = _link_inventory(files)
    routes = [{"path": p, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
               "content_type": MIME[pathlib.PurePosixPath(p).suffix]} for p, b in sorted(files.items())]
    return files, {"routes": routes, "literal_links": links, "required_external_reviews": [
        {"id": k, "status": "NOT_VERIFIED"} for k in REQUIRED],
        "hosting_authorized": False, "published": False, "actual_browser_cases": 0,
        "decision": "HOLD"}


def main(args):
    if len(args) != 3 or args[0] != "--preflight":
        raise ValueError("source-only CLI")
    q = _verifier()
    manifest = q.bounded_read(HERE / "pm035-entry-acceptance-assets.json", 8192)
    _, report = layout(q.bounded_read(args[1], q.ARCHIVE_LIMIT), q.bounded_read(args[2], q.PREVIEW_BYTES), manifest)
    return report


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, sort_keys=True))
    except (OSError, ValueError, UnicodeError, zipfile.BadZipFile, RuntimeError):
        print("HOLD: offline layout verification failed; no server or publication.", file=sys.stderr)
        sys.exit(2)
