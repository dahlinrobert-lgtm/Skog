import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_control_reader as r


class Fake:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.timeouts = []
        self.reads = 0

    def settimeout(self, seconds):
        self.timeouts.append(seconds)

    def recv(self, cap):
        self.reads += 1
        value = self.chunks.pop(0)
        if isinstance(value, Exception):
            raise value
        return value


class ReaderTests(unittest.TestCase):
    def assert_stop(self, reason, fn, *args):
        with self.assertRaises(r.Stop) as ctx:
            fn(*args)
        self.assertEqual(str(ctx.exception), reason)

    def reader(self, chunks, clock=lambda: 0):
        stream = Fake(chunks)
        return r.ControlReader(stream, clock), stream

    def test_numeric_only(self):
        self.assertEqual(r.parse_complete_reply(b"220 private text\r\n"), (220, None))

    def test_multiline(self):
        self.assertEqual(r.parse_complete_reply(b"220-first\r\n second\r\n220 done\r\n"), (220, None))

    def test_split_reply(self):
        reader, stream = self.reader([b"22", b"0 hello\r", b"\n"])
        self.assertEqual(reader.receive(), (220, None))
        self.assertEqual(stream.reads, 3)

    def test_split_multiline(self):
        reader, _ = self.reader([b"220-a\r\n220", b" done\r\n"])
        self.assertEqual(reader.receive(), (220, None))

    def test_epsv(self):
        self.assertEqual(r.parse_complete_reply(b"229 passive (|||49152|)\r\n"), (229, 49152))

    def test_epsv_bounds(self):
        for port in (1024, 65535):
            self.assertEqual(r.parse_complete_reply(f"229 (|||{port}|)\r\n".encode()), (229, port))
        for port in (1, 1023, 65536):
            self.assert_stop("epsv_port", r.parse_complete_reply, f"229 (|||{port}|)\r\n".encode())

    def test_epsv_no_address_or_fallback(self):
        for body in (b"(||127.0.0.1|1234|)", b"(!!!1234!)", b"(|||01234|)", b"(|||1234|) (|||1235|)", b"(|||1234|) trailing"):
            self.assert_stop("epsv_shape", r.parse_complete_reply, b"229 "+body+b"\r\n")
        self.assertEqual(r.parse_complete_reply(b"227 passive\r\n"), (227, None))

    def test_epsv_multiline(self):
        self.assert_stop("epsv_multiline", r.parse_complete_reply, b"229-a\r\n229 (|||1234|)\r\n")

    def test_header(self):
        for line in (b"999 hi", b"22 hi", b"220X", b"abc hi"):
            self.assert_stop("control_header", r.parse_complete_reply, line+b"\r\n")

    def test_non_ascii_control(self):
        for line in (b"220 x\x00", b"220 x\xff", b"220 x\t", b"220 x\n"):
            self.assert_stop("control_line_invalid", r.parse_complete_reply, line+b"\r\n")

    def test_missing_terminator(self):
        self.assert_stop("control_incomplete", r.parse_complete_reply, b"220 hi\r")

    def test_missing_multiline_end(self):
        self.assert_stop("control_incomplete", r.parse_complete_reply, b"220-start\r\n another\r\n")

    def test_wrong_nested_code(self):
        self.assert_stop("control_nested_reply", r.parse_complete_reply, b"220-start\r\n331 other\r\n220 end\r\n")

    def test_trailing(self):
        for raw in (b"220 hi\r\n331 next\r\n", b"220-a\r\n220 end\r\nx"):
            self.assert_stop("control_trailing_bytes", r.parse_complete_reply, raw)

    def test_line_count_budget(self):
        self.assert_stop("control_line_budget", r.parse_complete_reply, b"220-a\r\n"+b"x\r\n"*32+b"220 end\r\n")

    def test_line_length(self):
        self.assert_stop("control_line_invalid", r.parse_complete_reply, b"220 "+b"x"*509+b"\r\n")

    def test_byte_budget(self):
        self.assert_stop("control_byte_budget", r.parse_complete_reply, b"x"*8193)

    def test_read_budget(self):
        reader, stream = self.reader([b"x"]*65)
        self.assert_stop("control_read_budget", reader.receive)
        self.assertEqual(stream.reads, 64)

    def test_bad_read_latches(self):
        for value in (b"", "not bytes", b"x"*1025):
            reader, stream = self.reader([value, b"220 ok\r\n"])
            self.assert_stop("control_read_invalid", reader.receive)
            self.assert_stop("control_latched", reader.receive)
            self.assertEqual(stream.reads, 1)

    def test_stream_error_redacted(self):
        reader, _ = self.reader([OSError("private detail")])
        self.assert_stop("control_stream_failed", reader.receive)

    def test_absolute_deadline_after_read(self):
        times = iter([0, 1, 10])
        reader, stream = self.reader([b"220 ok\r\n"], lambda: next(times))
        self.assert_stop("control_deadline", reader.receive)
        self.assertEqual(stream.timeouts, [9])

    def test_clock_regression(self):
        times = iter([2, 1])
        reader, stream = self.reader([b"220 ok\r\n"], lambda: next(times))
        self.assert_stop("control_clock", reader.receive)
        self.assertEqual(stream.reads, 0)

    def test_session_reply_limit(self):
        reader, stream = self.reader([b"220 ok\r\n"]*12)
        for _ in range(11):
            self.assertEqual(reader.receive(), (220, None))
        self.assert_stop("control_reply_budget", reader.receive)
        self.assertEqual(stream.reads, 11)

    def test_session_byte_limit(self):
        raw = b"220-a\r\n"+(b"x"*500+b"\r\n")*15+b"220 end\r\n"
        chunks = [raw[i:i+1024] for i in range(0,len(raw),1024)]
        reader, _ = self.reader(chunks*11)
        for _ in range(8):
            self.assertEqual(reader.receive(), (220, None))
        # Last read of ninth reply is clipped to remaining total capacity.
        self.assert_stop("control_read_invalid", reader.receive)
        self.assert_stop("control_latched", reader.receive)


    def test_listing_after_preliminary(self):
        reader, _ = self.reader([b"150 opening\r\n", b"226 complete\r\n"])
        self.assertEqual(reader.receive(), (150, None))
        self.assertEqual(reader.receive_listing_bytes(Fake([b"test\r\n", b""])), b"test\r\n")
        self.assertEqual(reader.receive(), (226, None))

    def test_listing_before_preliminary(self):
        reader, _ = self.reader([b"220 hello\r\n"])
        stream = Fake([b""])
        self.assert_stop("data_phase", reader.receive_listing_bytes, stream)
        self.assertEqual(stream.reads, 0)
        self.assert_stop("control_latched", reader.receive)

    def test_listing_replay(self):
        reader, _ = self.reader([b"125 opening\r\n"])
        reader.receive()
        reader.receive_listing_bytes(Fake([b""]))
        self.assert_stop("data_phase", reader.receive_listing_bytes, Fake([b""]))

    def test_listing_exact_budget_and_overflow(self):
        for extra in (False, True):
            reader, _ = self.reader([b"150 opening\r\n"])
            reader.receive()
            chunks = [b"x"*4096]*16 + ([b"x"] if extra else [b""])
            if extra:
                self.assert_stop("data_byte_budget", reader.receive_listing_bytes, Fake(chunks))
            else:
                self.assertEqual(len(reader.receive_listing_bytes(Fake(chunks))), 65536)

    def test_listing_read_budget(self):
        reader, _ = self.reader([b"150 opening\r\n"])
        reader.receive()
        self.assert_stop("data_read_budget", reader.receive_listing_bytes, Fake([b"x"]*65))

    def test_listing_shared_deadline(self):
        times = iter([0, 1, 2, 9, 10])
        reader, _ = self.reader([b"150 opening\r\n"], lambda: next(times))
        reader.receive()
        stream = Fake([b"x"])
        self.assert_stop("control_deadline", reader.receive_listing_bytes, stream)
        self.assertEqual(stream.timeouts, [1])

    def test_listing_redacted_stream_failure(self):
        reader, _ = self.reader([b"150 opening\r\n"])
        reader.receive()
        self.assert_stop("data_stream_failed", reader.receive_listing_bytes, Fake([OSError("private text")]))

    def test_cli_inert(self):
        p = subprocess.run([sys.executable, "-I", "-S", "-B", r.__file__, "--live"], capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stderr, "")
        self.assertEqual(json.loads(p.stdout), {"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0})
