"""Compiler harness with fake headers; not actual SDK evidence."""
import pathlib
import shutil
import subprocess
import tempfile
import unittest

PROBE = pathlib.Path(__file__).with_name("authenticode_sdk_probe.c")
WINDOWS = """typedef unsigned int DWORD;
typedef int LONG;
typedef unsigned short WCHAR;
typedef void *HANDLE;
typedef struct { DWORD Data1; unsigned short Data2, Data3; unsigned char Data4[8]; } GUID;
"""
TRUST = """typedef struct { DWORD cbStruct; const WCHAR *pcwszFilePath; HANDLE hFile; GUID *pgKnownSubject; } WINTRUST_FILE_INFO;
typedef struct { DWORD cbStruct, dwIndex, dwFlags, cSecondarySigs, dwVerifiedSigIndex; void *pCryptoPolicy; } WINTRUST_SIGNATURE_SETTINGS;
typedef struct {
 DWORD cbStruct; void *pPolicyCallbackData, *pSIPClientData;
 DWORD dwUIChoice, fdwRevocationChecks, dwUnionChoice;
 union { WINTRUST_FILE_INFO *pFile; void *pCatalog; };
 DWORD dwStateAction; HANDLE hWVTStateData; WCHAR *pwszURLReference;
 DWORD dwProvFlags, dwUIContext; WINTRUST_SIGNATURE_SETTINGS *pSignatureSettings;
} WINTRUST_DATA;
#define WTD_UI_NONE 2
#define WTD_REVOKE_WHOLECHAIN 1
#define WTD_CHOICE_FILE 1
#define WTD_STATEACTION_VERIFY 1
#define WTD_STATEACTION_CLOSE 2
#define WTD_CACHE_ONLY_URL_RETRIEVAL 0x1000
#define WTD_REVOCATION_CHECK_CHAIN 0x40
#define WSS_VERIFY_SPECIFIC 1
#define WSS_GET_SECONDARY_SIG_COUNT 2
"""
SOFTPUB = "#define WINTRUST_ACTION_GENERIC_VERIFY_V2 {0,0,0,{0}}\n"


class SDKProbeHarnessTests(unittest.TestCase):
    def compile(self, bits, *, windows=WINDOWS, trust=TRUST, arch=True, width=None):
        cc = shutil.which("cc")
        self.assertIsNotNone(cc, "compiler required for explicit Linux fixture")
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root/"stddef.h").write_text("#define offsetof(t,m) __builtin_offsetof(t,m)\n", encoding="ascii")
            (root/"windows.h").write_text(windows, encoding="ascii")
            (root/"wintrust.h").write_text(trust, encoding="ascii")
            (root/"softpub.h").write_text(SOFTPUB, encoding="ascii")
            args = [cc, "-std=c11", "-m"+str(width or bits), "-fsyntax-only",
                    "-nostdinc", "-I", str(root), "-D_WIN32=1"]
            if arch:
                args += ["-D_M_IX86=600"] if bits == 32 else ["-D_WIN64=1", "-D_M_X64=100"]
            args.append(str(PROBE.resolve()))
            before = set(root.iterdir())
            result = subprocess.run(args, cwd=root, capture_output=True, timeout=15, check=False)
            self.assertEqual(set(root.iterdir()), before, "syntax-only must create no outputs")
            return result.returncode

    def test_x86_fixture(self):
        self.assertEqual(self.compile(32), 0)

    def test_x64_fixture(self):
        self.assertEqual(self.compile(64), 0)

    def test_wrong_width(self):
        self.assertNotEqual(self.compile(64, width=32), 0)

    def test_unknown_arch(self):
        self.assertNotEqual(self.compile(64, arch=False), 0)

    def test_wrong_flag(self):
        self.assertNotEqual(self.compile(64, trust=TRUST.replace("0x1000","0x2000")), 0)

    def test_wrong_order(self):
        self.assertNotEqual(self.compile(32, trust=TRUST.replace("dwIndex, dwFlags","dwFlags, dwIndex")), 0)

    def test_missing_field(self):
        self.assertNotEqual(self.compile(64, trust=TRUST.replace("WINTRUST_SIGNATURE_SETTINGS *pSignatureSettings;","")), 0)

    def test_wrong_long(self):
        self.assertNotEqual(self.compile(64, windows=WINDOWS.replace("typedef int LONG;","typedef long LONG;")), 0)

    def test_unsigned_long(self):
        self.assertNotEqual(self.compile(32, windows=WINDOWS.replace("typedef int LONG;","typedef unsigned int LONG;")), 0)


if __name__ == "__main__":
    unittest.main()
