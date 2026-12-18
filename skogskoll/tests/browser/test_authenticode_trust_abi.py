import ctypes as c
import struct
import unittest
from authenticode_trust_abi import (
    build, model_types, assess, prepare_close, UNKNOWN, VERIFY, CLOSE, STATE_TOKEN)
from authenticode_trust_lifecycle import FLAGS


# Independent explicit Windows-width layout expectations, including padding.
LAYOUT = {
    32: ((16, (0,4,8,12)), (24, (0,4,8,12,16,20)),
         (52, (0,4,8,12,16,20,24,28,32,36,40,44,48))),
    64: ((32, (0,8,16,24)), (32, (0,4,8,12,16,24)),
         (88, (0,8,16,24,28,32,40,48,56,64,72,76,80))),
}


class ABITests(unittest.TestCase):
    def ready(self, bits=64):
        f = build(bits)
        f.signatures.cSecondarySigs = 0
        f.signatures.dwVerifiedSigIndex = 0
        f.trust_data.hWVTStateData = STATE_TOKEN
        return f

    def result(self, f, status=0):
        r = assess(f, status)
        self.assertEqual(r["decision"], "HOLD")
        for key in FLAGS:
            self.assertIs(r[key], False)
        return r

    def test_sizes_and_offsets_32(self):
        for cls, (size, offsets) in zip(model_types(32), LAYOUT[32]):
            self.assertEqual(c.sizeof(cls), size)
            self.assertEqual(tuple(getattr(cls, n).offset for n,_ in cls._fields_), offsets)

    def test_sizes_and_offsets_64(self):
        for cls, (size, offsets) in zip(model_types(64), LAYOUT[64]):
            self.assertEqual(c.sizeof(cls), size)
            self.assertEqual(tuple(getattr(cls, n).offset for n,_ in cls._fields_), offsets)

    def test_invalid_width(self):
        for bits in (0, 16, 128, True, "64"):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                build(bits)

    def test_file_bytes(self):
        for bits in (32,64):
            f = build(bits)
            expected = (struct.pack("<4I",16,0x1100,0x2200,0) if bits==32
                        else struct.pack("<I4xQQQ",32,0x1100,0x2200,0))
            self.assertEqual(bytes(f.file_info), expected)

    def test_signature_bytes(self):
        for bits in (32,64):
            f = build(bits)
            expected = (struct.pack("<6I",24,0,3,UNKNOWN,UNKNOWN,0) if bits==32
                        else struct.pack("<5I4xQ",32,0,3,UNKNOWN,UNKNOWN,0))
            self.assertEqual(bytes(f.signatures), expected)

    def test_data_bytes(self):
        for bits in (32,64):
            f = build(bits)
            expected = (struct.pack("<13I",52,0,0,2,1,1,0x3300,1,0,0,0x1040,0,0x4400)
                        if bits==32 else
                        struct.pack("<I4xQQIII4xQI4xQQIIQ",88,0,0,2,1,1,0x3300,1,0,0,0x1040,0,0x4400))
            self.assertEqual(bytes(f.trust_data), expected)

    def test_initial_unknown(self):
        self.assertFalse(self.result(build(64))["model_ready"])

    def test_ready_both_widths(self):
        for bits in (32,64):
            self.assertTrue(self.result(self.ready(bits))["model_ready"])

    def test_zero_only(self):
        for status in (False, None, "0", 1, -1, 0x800B0100):
            self.assertFalse(self.result(self.ready(), status)["model_ready"])

    def test_secondary(self):
        f = self.ready()
        f.signatures.cSecondarySigs = 1
        self.assertFalse(self.result(f)["model_ready"])

    def test_unwritten_secondary(self):
        f = self.ready()
        f.signatures.cSecondarySigs = UNKNOWN
        self.assertFalse(self.result(f)["model_ready"])

    def test_wrong_index(self):
        f = self.ready()
        f.signatures.dwVerifiedSigIndex = 1
        self.assertFalse(self.result(f)["model_ready"])

    def test_missing_state(self):
        f = self.ready()
        f.trust_data.hWVTStateData = 0
        self.assertFalse(self.result(f)["model_ready"])

    def test_flags_mutated(self):
        for field,value in (("dwProvFlags",0x40), ("dwUIChoice",1),
                            ("fdwRevocationChecks",0), ("dwUnionChoice",2)):
            f = self.ready()
            setattr(f.trust_data,field,value)
            self.assertFalse(self.result(f)["model_ready"])

    def test_token_mutated(self):
        f = self.ready()
        f.file_info.hFile = 0
        self.assertFalse(self.result(f)["model_ready"])

    def test_size_mutated(self):
        f = self.ready()
        f.signatures.cbStruct = 0
        self.assertFalse(self.result(f)["model_ready"])

    def test_close_only_action_same_buffer(self):
        for bits in (32,64):
            f = self.ready(bits)
            data = f.trust_data
            expected = bytearray(bytes(data))
            offset = type(data).dwStateAction.offset
            struct.pack_into("<I",expected,offset,CLOSE)
            self.assertIs(prepare_close(f),data)
            self.assertEqual(bytes(data),bytes(expected))
            self.assertFalse(self.result(f)["model_ready"])

    def test_close_after_failure(self):
        f = build(64)
        self.assertFalse(self.result(f,-1)["model_ready"])
        self.assertEqual(prepare_close(f).dwStateAction,CLOSE)
        self.assertEqual(f.trust_data.hWVTStateData,0)

    def test_close_once(self):
        f = self.ready()
        prepare_close(f)
        with self.assertRaises(ValueError):
            prepare_close(f)

    def test_nonfixture(self):
        self.assertFalse(self.result(object())["model_ready"])


if __name__ == "__main__":
    unittest.main()
