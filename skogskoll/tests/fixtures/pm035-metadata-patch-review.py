"""Inert derivative rehearsal from exact merged 1.66.0 source bytes.

No CLI, network, installation, workflow registration or dispatch. The returned
temporary directory is a review-only 1.66.1 candidate, not an authority or a new
source of truth. No existing source is overwritten. All transformations below
are fixed, count-checked and limited to version/identity/derived pins.
"""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import runpy
import tempfile

ROOT = Path(__file__).parent
GATE = "pm035-playwright-metadata-preflight.py"
GATE_TEST = "pm035-playwright-metadata-preflight.test.py"
TRANSPORT = "pm035-playwright-metadata-transport.py"
TRANSPORT_TEST = "pm035-playwright-metadata-transport.test.py"
CUSTODY = "pm035-private-metadata-custody.py"
CUSTODY_TEST = "pm035-private-metadata-custody.test.py"
ARCHIVE = "pm035-private-metadata-archive.py"
ARCHIVE_TEST = "pm035-private-metadata-archive.test.py"
ADAPTER = "pm035-private-metadata-runner.py"
ADAPTER_TEST = "pm035-private-metadata-runner.test.py"
RENDER = "pm035-private-metadata-runner-render.py"
OLD_YAML = "pm035-private-metadata-runner.yml.txt"
REVIEW_YAML = "pm035-private-metadata-runner-v1661.yml.txt"
SOURCES = (GATE, GATE_TEST, TRANSPORT, TRANSPORT_TEST)
PINS = {
    GATE: "fc59cf11a8b851f1a39973250ddfa316eb3e9c8e861c61c49cebe35d635ceb5d",
    GATE_TEST: "56057420e7f611dc73e6af8256dc497561ab61c5bf997a0565d90712b0d57a66",
    TRANSPORT: "33856a270a5efc2d54997049d340b94d4f47ee10181a6e4b749ea92f2e66c3d2",
    TRANSPORT_TEST: "82a93cf05b3d0d7587e925435de5f0cef23dbf3cc953bd3d2daa44ed38c26dd3",
    CUSTODY: "2003b9051f172f084db5091839ceb24dbbba16215884e115fe107574ee308262",
    CUSTODY_TEST: "d2520aa86ed54cbcd8d3bf4f3caad40c7d152d44ce4f70db34e81cff2be1dd5c",
    ARCHIVE: "b07a932563b8ed45ea75f8f6ecd5cd3b5f1e1b80cdaedcccc60ec76b1df47ae0",
    ARCHIVE_TEST: "87ab3532f214c65c9d136931fedce2e088e7f78be0af05d1bffdae3c82f2b297",
    ADAPTER: "d8040fbcc1cad92c61d33f38c50cce0c82469d4c5e0715a6cb6b6bb1d47115f2",
    ADAPTER_TEST: "6ec3ee9992eca58b86d4f0e205af974b87bc1bfd4d02bb44a9cd528850a66a13",
    RENDER: "d91447acee7c513f0f725b221888f63f13e42b2b4afe6e080722c66723188e0b",
    OLD_YAML: "d7f03f6cb4f2c014b404caa367e6c0337e930e352f0d64344993fcc17d92a83d",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def replace(raw, old, new, count=1):
    old, new = old.encode("ascii"), new.encode("ascii")
    require(raw.count(old) == count, "unexpected migration source")
    return raw.replace(old, new)


def derive(baseline):
    require(type(baseline) is dict and set(baseline) == set(PINS), "baseline scope")
    for name, pin in PINS.items():
        require(type(baseline[name]) is bytes and sha(baseline[name]) == pin,
                "baseline drift")
    out = {n: b for n, b in baseline.items() if n != OLD_YAML}
    # These are exact strings within hash-pinned known source files.
    for name, count in ((GATE, 1), (GATE_TEST, 1), (TRANSPORT, 2),
                        (TRANSPORT_TEST, 1), (CUSTODY, 2), (ADAPTER, 2),
                        (ADAPTER_TEST, 1)):
        out[name] = replace(out[name], "1.66.0", "1.66.1", count)
    out[TRANSPORT] = replace(out[TRANSPORT], PINS[GATE], sha(out[GATE]))
    for name in (CUSTODY, ADAPTER):
        for source in SOURCES:
            require(len(out[source]) == len(baseline[source]), "source size drift")
            out[name] = replace(out[name], PINS[source], sha(out[source]))
    # Separate identities: an old invocation or old receipt cannot promote the
    # new candidate, and the previous consumed workflow history is untouched.
    out[CUSTODY] = replace(out[CUSTODY], "pm035-consolidated-metadata-01.yml",
                           "pm035-consolidated-metadata-1661-01.yml")
    out[CUSTODY] = replace(out[CUSTODY], "refs/heads/ci/pm035-consolidated-metadata-01",
                           "refs/heads/ci/pm035-consolidated-metadata-1661-01")
    out[CUSTODY] = replace(out[CUSTODY], "pm035-private-synthetic-custody-v1",
                           "pm035-private-synthetic-custody-1661-v1")
    out[CUSTODY] = replace(out[CUSTODY], "pm035-private-wrapper-proposal-v1",
                           "pm035-private-wrapper-proposal-1661-v1")
    out[ARCHIVE] = replace(out[ARCHIVE], PINS[CUSTODY], sha(out[CUSTODY]))
    out[ARCHIVE] = replace(out[ARCHIVE], "pm035-private-synthetic-archive-v1",
                           "pm035-private-synthetic-archive-1661-v1")
    out[ADAPTER] = replace(out[ADAPTER], "pm035-consolidated-metadata-01.yml",
                           "pm035-consolidated-metadata-1661-01.yml")
    out[ADAPTER] = replace(out[ADAPTER], "pm035-private-metadata-01.zip",
                           "pm035-private-metadata-1661-01.zip")
    out[ADAPTER] = replace(out[ADAPTER], "pm035-private-metadata-custody-01",
                           "pm035-private-metadata-custody-1661-01")
    out[RENDER] = replace(out[RENDER], "PM035 private metadata 01 (one-shot candidate)",
                          "PM035 private metadata 1.66.1 01 (one-shot candidate)")
    return out


@contextmanager
def temporary_candidate(root=ROOT):
    """Derive and render only inside a fresh temporary directory.

    Only previously pinned project code is executed, to construct inert YAML;
    the YAML bootstrap itself is not executed. No automatic test or dispatch.
    """
    sources = derive({n: (root / n).read_bytes() for n in PINS})
    with tempfile.TemporaryDirectory(prefix="pm035-1661-review-") as directory:
        target = Path(directory)
        for name, raw in sources.items():
            with (target / name).open("xb") as stream:
                stream.write(raw)
        render = runpy.run_path(str(target / RENDER))["render"]
        yaml = render().encode("utf-8")
        with (target / OLD_YAML).open("xb") as stream:
            stream.write(yaml)
        yield target
