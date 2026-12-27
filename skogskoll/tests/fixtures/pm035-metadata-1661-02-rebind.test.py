"""Rebind exact existing synthetic tests and exercise 01/02 separation offline."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).parent
DERIVE = "pm035-metadata-1661-02-rebind.py"
READBACK_TEST = "pm035-metadata-1661-readback.test.py"
BINDING_TEST = "pm035-metadata-1661-binding.test.py"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(name, digest):
    raw = (ROOT / name).read_bytes()
    if sha(raw) != digest:
        raise ValueError("fixture drift")
    return raw


def namespace(raw, name, extra=None):
    out = {"__name__": "pm035_offline_" + name, "__file__": str(ROOT / name)}
    out.update(extra or {})
    exec(compile(raw, name, "exec"), out)
    return out


# Local reviewed fixture; runs only as synthetic tests.
D = namespace((ROOT / DERIVE).read_bytes(), DERIVE)
PATCH = namespace(pinned("pm035-metadata-patch-review.py",
    "9974d270d8864b92948c2caed7efe834492804cf0780a410fd95c1573cf90c15"),
    "pm035-metadata-patch-review.py")
REVIEW = namespace(pinned("pm035-metadata-1661-02-review.py",
    "cad3f6237357b0e17b67a1ce9b1ce7bfb247ceaa6e684d35328eac5c6df1e58f"),
    "pm035-metadata-1661-02-review.py")
BASE = {n: pinned(n, pin) for n, (_, pin) in D["PINS"].items()}
NEW = D["derive"](BASE)
for name, raw in NEW.items():
    if (ROOT / name).read_bytes() != raw:
        raise ValueError("derived file drift")
ADAPTER02, PAYLOAD02 = REVIEW["bootstrap"](BASE[D["WORKFLOW_02"]])
if sha(ADAPTER02) != D["ADAPTER_02"]:
    raise ValueError("adapter drift")
R01 = namespace(BASE[D["READBACK_01"]], D["READBACK_01"])
B01 = namespace(BASE[D["BINDING_01"]], D["BINDING_01"])
R02 = namespace(NEW[D["READBACK_02"]], D["READBACK_02"])
B02 = namespace(NEW[D["BINDING_02"]], D["BINDING_02"])
WF01 = pinned("pm035-private-metadata-runner-v1661.yml.txt", D["WORKFLOW_PIN_01"])
WF02 = BASE[D["WORKFLOW_02"]]
RB01, RB02 = BASE[D["READBACK_01"]], NEW[D["READBACK_02"]]
OLD_TEST_R = pinned(READBACK_TEST,
    "fd200076a406c0988ad4701fa79a821c55097558838796ed0d3e427bc57adbd0")
OLD_TEST_B = pinned(BINDING_TEST,
    "5af0cf5daa3e037a784d91189a8b45e0f697605cd1201a82a336fa2b90fb49d0")


@contextmanager
def synthetic_candidate02():
    # The existing 01 generator verifies all of its baseline pins; replace
    # only the adapter inside its fresh disposable directory, never in ROOT.
    with PATCH["temporary_candidate"](ROOT) as temp:
        expected = namespace(ADAPTER02, "sealed-02-test")["decode_sources"](PAYLOAD02)
        for name, body in expected.items():
            if (temp / name).read_bytes() != body:
                raise ValueError("unchanged source drift")
        (temp / PATCH["ADAPTER"]).write_bytes(ADAPTER02)
        yield temp


SUPPORT = {**PATCH, "temporary_candidate": synthetic_candidate02}
replace = D["replace_once"]
# Reuse every existing test method. Replace only injected module/file inputs
# and the fictional invocation identity (not judgments or expected outcomes).
r_source = OLD_TEST_R
for before, after in (
    ('M = runpy.run_path(str(ROOT / "pm035-metadata-patch-review.py"))',
     "M = supplied_support"),
    ('R = runpy.run_path(str(ROOT / "pm035-metadata-1661-readback.py"))',
     "R = supplied_readback"),
    ("SYNTHETIC-RUN-1661-01", "SYNTHETIC-RUN-1661-02"),
    ("SYNTHETIC-ARTIFACT-1661-01", "SYNTHETIC-ARTIFACT-1661-02"),
):
    r_source = replace(r_source, before, after)
F02 = namespace(r_source, "readback-02-replayed.test.py",
                {"supplied_support": SUPPORT, "supplied_readback": R02})
b_source = OLD_TEST_B
for before, after in (
    ('B = runpy.run_path(str(ROOT / "pm035-metadata-1661-binding.py"))',
     "B = supplied_binding"),
    ('F = runpy.run_path(str(ROOT / "pm035-metadata-1661-readback.test.py"))',
     "F = supplied_fixture"),
    ('RB = (ROOT / "pm035-metadata-1661-readback.py").read_bytes()',
     "RB = supplied_readback_bytes"),
    ('WF = (ROOT / "pm035-private-metadata-runner-v1661.yml.txt").read_bytes()',
     "WF = supplied_workflow_bytes"),
):
    b_source = replace(b_source, before, after)
T02 = namespace(b_source, "binding-02-replayed.test.py",
                {"supplied_binding": B02, "supplied_fixture": F02,
                 "supplied_readback_bytes": RB02, "supplied_workflow_bytes": WF02})
ReplayedReadback02 = F02["Readback"]
ReplayedBinding02 = T02["TestBinding"]


class RebindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with PATCH["temporary_candidate"](ROOT) as temp:
            cls.gate = (temp / PATCH["GATE"]).read_bytes()
            cls.adapter01 = (temp / PATCH["ADAPTER"]).read_bytes()
        cls.valid = F02["valid"]()
        cls.raw01, _ = namespace(cls.adapter01, "sealed-01-test")["pack"](cls.valid, 0)
        cls.raw02, _ = namespace(ADAPTER02, "sealed-02-test")["pack"](cls.valid, 0)
        cls.old_decl = staticmethod(namespace(OLD_TEST_B, BINDING_TEST)["declaration"])

    def call02(self, raw, d, rb=RB02,wf=WF02,runner=ADAPTER02):
        result = B02["review_fixture"](raw,B02["canonical"](d),rb,wf,self.gate,runner)
        self.assertEqual(result["decision"],"HOLD")
        for key in result:
            if key not in ("decision","state","synthetic_binding_match","synthetic_semantic_replay_consistent"):
                self.assertIs(result[key],False)
        return result

    def test_exact_derivation(self):
        self.assertEqual(D["derive"](BASE),NEW)
        self.assertEqual(sha(NEW[D["READBACK_02"]]),
                         "1ab966276029e7ae997af408219ea6d4480c505629194adca3f8f3b52a37aa9a")
        self.assertEqual(sha(NEW[D["BINDING_02"]]),
                         "e6c776342005fcb0d9e8f194cb808794e0fc36b1d7224a7fef9a78ed959b42a4")
        self.assertEqual(R02["GATE_PIN"],R01["GATE_PIN"])
        self.assertEqual(R02["RUNNER_PIN"],D["ADAPTER_02"])
        self.assertEqual(B02["PINS"]["workflow"],sha(WF02))
        self.assertEqual(B02["PINS"]["readback"],sha(RB02))
        for key in ("MAX_ZIP","MAX_TOTAL","MAX_RAW","LIMITS","MARKER","PREFIX"):
            self.assertEqual(R02[key],R01[key])

    def test_input_drift_denied(self):
        for name, raw in BASE.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                D["derive"]({**BASE,name:raw+b" "})
        with self.assertRaises(ValueError):
            D["derive"]({**BASE,"extra":b"x"})
        with self.assertRaises(ValueError):
            D["derive"]({n:v for n,v in BASE.items() if n!=D["WORKFLOW_02"]})

    def test_new_and_old_valid_controls(self):
        self.assertNotEqual(self.raw01,self.raw02)
        self.assertEqual(self.call02(self.raw02,T02["declaration"](self.raw02)),
                         B02["hold"]("SYNTHETIC_BOUND_COMPLETE_CONSISTENT",True,True))
        old = B01["review_fixture"](self.raw01,B01["canonical"](self.old_decl(self.raw01)),
                                    RB01,WF01,self.gate,self.adapter01)
        self.assertEqual(old,B01["hold"]("SYNTHETIC_BOUND_COMPLETE_CONSISTENT",True,True))

    def test_cross_identity_and_byte_relabel_denied_both_directions(self):
        self.assertEqual(self.call02(self.raw01,T02["declaration"](self.raw01)), B02["hold"]())
        self.assertEqual(self.call02(self.raw02,self.old_decl(self.raw02)), B02["hold"]())
        for raw, declaration in ((self.raw02,self.old_decl(self.raw02)),
                                 (self.raw01,T02["declaration"](self.raw01))):
            self.assertEqual(B01["review_fixture"](raw,B01["canonical"](declaration),
                             RB01,WF01,self.gate,self.adapter01),B01["hold"]())

    def test_old_pins_cannot_be_substituted(self):
        d = T02["declaration"](self.raw02)
        for kwargs in ({"rb":RB01},{"wf":WF01},{"runner":self.adapter01}):
            self.assertEqual(self.call02(self.raw02,d,**kwargs),B02["hold"]())

    def test_pure_guard_mismatch_and_authority_denial(self):
        d = T02["declaration"](self.raw02)
        for section,k,v in (("review","pre_run_count",1),("run","number",2),
                             ("run","attempt",2),("delivery","rearchived",True),
                             ("before","expired",True)):
            bad = T02["declaration"](self.raw02)
            bad[section][k] = v
            self.assertEqual(self.call02(self.raw02,bad),B02["hold"]())
        d["kind"] = "ACTUAL"
        self.assertEqual(self.call02(self.raw02,d),B02["hold"]())


if __name__ == "__main__":
    unittest.main(verbosity=2)
