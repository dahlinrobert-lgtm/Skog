"""Offline synthetic C1c.0 identity experiment; not a provider transport."""
import hashlib
import re
import tempfile
import unittest
from pathlib import Path

SIZE = 362038
GIT = "07f45655bcaace7607f27a69ee2585019f27e63e"
SHA256 = "afb714ff115e92ec81f8dcb12595f738a14eb6e84bd84721622d7485577b110c"
MAX_CHUNK = 65536
MAX_BYTES = 400000
MAX_CHUNKS = 1024


def fixture():
    return (b"SKOGSSIKT SYNTHETIC C1c.0\n\x00\xff\r\n" * 20000)[:SIZE]


def chunks(data, step=MAX_CHUNK):
    return (data[i:i + step] for i in range(0, len(data), step))


def check_stream(parts, size, git_blob, sha256):
    """Bound acceptance of local chunks only; no network/time guarantees."""
    if (type(size) is not int or not 0 < size <= MAX_BYTES
            or not isinstance(git_blob, str)
            or not re.fullmatch(r"[a-f0-9]{40}", git_blob)
            or not isinstance(sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", sha256)):
        raise ValueError("invalid pins")
    git = hashlib.sha1(f"blob {size}\0".encode("ascii"))
    digest = hashlib.sha256()
    total = 0
    for count, part in enumerate(parts, 1):
        if (count > MAX_CHUNKS or type(part) is not bytes
                or not 0 < len(part) <= MAX_CHUNK
                or total + len(part) > size):
            raise ValueError("chunk envelope")
        total += len(part)
        git.update(part)
        digest.update(part)
    if total != size or git.hexdigest() != git_blob or digest.hexdigest() != sha256:
        raise ValueError("identity mismatch")
    return total, git.hexdigest(), digest.hexdigest()


class SyntheticCustody(unittest.TestCase):
    def verify(self, parts, size=SIZE, git_blob=GIT, sha256=SHA256):
        return check_stream(parts, size, git_blob, sha256)

    def test_exact_bytes(self):
        self.assertEqual(self.verify(chunks(fixture())), (SIZE, GIT, SHA256))

    def test_different_chunk_boundaries(self):
        self.assertEqual(self.verify(chunks(fixture(), 1000)), (SIZE, GIT, SHA256))

    def test_truncated(self):
        with self.assertRaises(ValueError):
            self.verify(chunks(fixture()[:-1]))

    def test_trailing_byte(self):
        with self.assertRaises(ValueError):
            self.verify(chunks(fixture() + b"x"))

    def test_same_size_corruption(self):
        with self.assertRaises(ValueError):
            self.verify(chunks(b"x" + fixture()[1:]))

    def test_git_pin_mismatch(self):
        with self.assertRaises(ValueError):
            self.verify(chunks(fixture()), git_blob="0" * 40)

    def test_sha256_pin_mismatch(self):
        with self.assertRaises(ValueError):
            self.verify(chunks(fixture()), sha256="0" * 64)

    def test_invalid_pins_before_iteration(self):
        def forbidden():
            self.fail("invalid pins must stop before reading")
            yield b"x"
        for size in (True, 0, MAX_BYTES + 1):
            with self.subTest(size=size), self.assertRaises(ValueError):
                self.verify(forbidden(), size=size)
        with self.assertRaises(ValueError):
            self.verify(forbidden(), git_blob="invalid")

    def test_large_chunk(self):
        with self.assertRaises(ValueError):
            self.verify([fixture()])

    def test_chunk_count(self):
        with self.assertRaises(ValueError):
            self.verify([b"x"] * (MAX_CHUNKS + 1))

    def test_invalid_chunk_type_or_empty(self):
        for part in ("text", bytearray(b"x"), b""):
            with self.subTest(part=part), self.assertRaises(ValueError):
                self.verify([part])

    def test_iterator_failure(self):
        def broken():
            yield b"x"
            raise OSError("synthetic read failure")
        with self.assertRaises(OSError):
            self.verify(broken())

    def test_disposable_local_create_only_and_readback(self):
        data = fixture()
        expected = self.verify(chunks(data))
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "synthetic.bin"
            with target.open("xb") as file:
                file.write(data)
            with self.assertRaises(FileExistsError):
                with target.open("xb"):
                    self.fail("overwrite")
            with target.open("rb") as file:
                readback = self.verify(iter(lambda: file.read(MAX_CHUNK), b""))
            self.assertEqual(readback, expected)
            target.write_bytes(b"x" + data[1:])
            with target.open("rb") as file, self.assertRaises(ValueError):
                self.verify(iter(lambda: file.read(MAX_CHUNK), b""))


if __name__ == "__main__":
    unittest.main()
