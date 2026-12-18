"""Inert Windows ABI byte models, not callable WinTrust declarations.

All pointer-shaped fields are integer tokens, never actual pointers/handles.
No DLL loading, ctypes pointer conversion, native call or external I/O.
"""
import ctypes as c
from dataclasses import dataclass
from authenticode_trust_lifecycle import FLAGS, zero_long

DWORD = c.c_uint32
UNKNOWN = 0xffffffff
VERIFY, CLOSE = 1, 2
PATH_TOKEN, FILE_TOKEN, INFO_TOKEN, SETTINGS_TOKEN, STATE_TOKEN = (
    0x1100, 0x2200, 0x3300, 0x4400, 0x5500)


def model_types(bits):
    if type(bits) is not int or bits not in (32, 64):
        raise ValueError("model_width")
    word = c.c_uint32 if bits == 32 else c.c_uint64

    class FileInfo(c.LittleEndianStructure):
        _fields_ = [("cbStruct", DWORD), ("pcwszFilePath", word),
                    ("hFile", word), ("pgKnownSubject", word)]

    class SignatureSettings(c.LittleEndianStructure):
        _fields_ = [("cbStruct", DWORD), ("dwIndex", DWORD), ("dwFlags", DWORD),
                    ("cSecondarySigs", DWORD), ("dwVerifiedSigIndex", DWORD),
                    ("pCryptoPolicy", word)]

    class TrustData(c.LittleEndianStructure):
        _fields_ = [("cbStruct", DWORD), ("pPolicyCallbackData", word),
                    ("pSIPClientData", word), ("dwUIChoice", DWORD),
                    ("fdwRevocationChecks", DWORD), ("dwUnionChoice", DWORD),
                    ("pFile", word), ("dwStateAction", DWORD),
                    ("hWVTStateData", word), ("pwszURLReference", word),
                    ("dwProvFlags", DWORD), ("dwUIContext", DWORD),
                    ("pSignatureSettings", word)]

    return FileInfo, SignatureSettings, TrustData


@dataclass
class Fixture:
    bits: int
    file_info: object
    signatures: object
    trust_data: object
    close_prepared: bool = False


def build(bits):
    file_cls, sig_cls, data_cls = model_types(bits)
    file = file_cls()
    file.cbStruct = c.sizeof(file)
    file.pcwszFilePath, file.hFile = PATH_TOKEN, FILE_TOKEN
    sig = sig_cls()
    sig.cbStruct = c.sizeof(sig)
    sig.dwIndex = 0
    sig.dwFlags = 0x1 | 0x2  # explicit primary and request secondary count
    sig.cSecondarySigs = sig.dwVerifiedSigIndex = UNKNOWN
    data = data_cls()
    data.cbStruct = c.sizeof(data)
    data.dwUIChoice, data.fdwRevocationChecks, data.dwUnionChoice = 2, 1, 1
    data.pFile, data.pSignatureSettings = INFO_TOKEN, SETTINGS_TOKEN
    data.dwStateAction = VERIFY
    data.dwProvFlags = 0x1000 | 0x40  # cache-only and whole-chain checking
    return Fixture(bits, file, sig, data)


def assess(fixture, status):
    """Model output shape only. No statement about actual trust or OS behavior."""
    result = dict(decision="HOLD", scope="inert_trust_abi_only",
                  model_ready=False, **dict.fromkeys(FLAGS, False))
    if type(fixture) is not Fixture or fixture.close_prepared:
        result["reason"] = "model_scope"
        return result
    try:
        want = build(fixture.bits)
        want.signatures.cSecondarySigs = 0
        want.signatures.dwVerifiedSigIndex = 0
        want.trust_data.hWVTStateData = STATE_TOKEN
        if not zero_long(status):
            result["reason"] = "mock_status"
        elif (bytes(fixture.file_info), bytes(fixture.signatures), bytes(fixture.trust_data)) != (
                bytes(want.file_info), bytes(want.signatures), bytes(want.trust_data)):
            result["reason"] = "model_output_or_binding"
        else:
            result.update(model_ready=True, reason="model_matches_no_authority")
    except (TypeError, ValueError, AttributeError):
        result["reason"] = "model_scope"
    return result


def prepare_close(fixture):
    """Change only action in the SAME inert buffer after an attempted VERIFY.

    Even a failed status or unknown signature outputs need a close attempt in
    the later native design. This does not close or confirm any actual state.
    """
    if type(fixture) is not Fixture or fixture.close_prepared or fixture.trust_data.dwStateAction != VERIFY:
        raise ValueError("model_close_scope")
    fixture.trust_data.dwStateAction = CLOSE
    fixture.close_prepared = True
    return fixture.trust_data
