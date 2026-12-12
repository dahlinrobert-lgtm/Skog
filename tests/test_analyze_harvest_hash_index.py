import sys
import struct
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from analyze_harvest_hash_index import hashes, encode
from shapely.geometry import Polygon
from shapely import to_wkb

def blob(coords):
    return b"GP\x00\x01" + struct.pack("<i", 3006) + to_wkb(Polygon(coords))

class HashTests(unittest.TestCase):
    def test_ring_order(self):
        a = blob([(0,0),(1,0),(1,1),(0,0)])
        b = blob([(1,0),(1,1),(0,0),(1,0)])
        x, y = hashes(a, []), hashes(b, [])
        self.assertNotEqual(x[0], y[0])
        self.assertEqual(x[1], y[1])
        self.assertEqual(x[4], y[4])
    def test_attributes(self):
        a = blob([(0,0),(1,0),(1,1),(0,0)])
        self.assertNotEqual(hashes(a,[encode(1)])[4], hashes(a,[encode("1")])[4])
        self.assertEqual(hashes(a,[]), hashes(a,[]))
    def test_invalid(self):
        with self.assertRaises(ValueError):
            hashes(b"bad", [])

if __name__ == "__main__":
    unittest.main()
