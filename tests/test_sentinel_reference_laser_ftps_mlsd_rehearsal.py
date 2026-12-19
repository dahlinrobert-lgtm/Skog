import json
import subprocess
import sys
import unittest

from scripts import sentinel_reference_laser_ftps_mlsd_rehearsal as m
from scripts import sentinel_reference_laser_ftps_transport_rehearsal as t
from scripts import sentinel_reference_laser_ftps_inventory_contract as i


def transcript(chunks):
    values = (220, 234, True, 230, 200, 200, 150, True, chunks, 226, 221)
    return [{"phase": phase, "value": v, "elapsed_ms": n*100}
            for n, ((phase, _), v) in enumerate(zip(t.PHASES, values))]


class Wire(unittest.TestCase):
    def result(self, chunks, reason, census=None):
        r=m.rehearse_wire_transcript(transcript(chunks))
        self.assertEqual(r,t._report(reason,census))
        self.assertFalse(r["actual_listing_complete"])
        self.assertFalse(r["download_authorized"])
        self.assertFalse(r["storage_write_authorized"])
        self.assertEqual(r["network_requests"],0)
        self.assertEqual(r["source_bytes_downloaded"],0)
        self.assertNotIn("sample.zip",str(r))
        return r

    def test_valid_file_directory_and_spaces(self):
        raw=b"type=file;size=123;modify=20261219010101; sample.zip\r\ntype=dir; sample folder\r\n"
        census=dict(entries=2,files=1,directories=1,declared_file_bytes=123,
                    largest_declared_file_bytes=123,entries_with_modify=1,
                    suffix_counts=dict(archive=1,raster_extension=0,other=0))
        self.result([raw],"synthetic_mlsd_census_complete",census)

    def test_chunk_boundary_inside_crlf_and_fact(self):
        raw=b"TYPE=FILE;SiZe=0; sample.zip\r\n"
        census=dict(entries=1,files=1,directories=0,declared_file_bytes=0,
                    largest_declared_file_bytes=0,entries_with_modify=0,
                    suffix_counts=dict(archive=1,raster_extension=0,other=0))
        self.result([raw[:7],raw[7:-1],raw[-1:]],"synthetic_mlsd_census_complete",census)

    def test_missing_terminator(self):
        self.result([b"type=file;size=1; sample.zip"],"wire_incomplete_line")

    def test_lf_only(self):
        self.result([b"type=file;size=1; sample.zip\n"],"wire_incomplete_line")

    def test_embedded_control(self):
        for v in (b"\x00",b"\t",b"\n",b"\x7f",b"\xc3\xa5"):
            self.result([b"type=file;size=1; sample"+v+b".zip\r\n"],"wire_encoding")

    def test_empty_line(self):
        self.result([b"type=dir; folder\r\n\r\n"],"wire_line_budget")

    def test_empty_wire_is_held(self):
        self.result([],"synthetic_data_invalid")

    def test_malformed_line(self):
        for raw in (b"type=file;size=1 sample.zip\r\n",b"type=file;size=1;sample.zip\r\n"):
            self.result([raw],"wire_line_shape")

    def test_malformed_fact(self):
        for raw in (b"type=file;;size=1; sample.zip\r\n",b"type=file;size=; sample.zip\r\n"):
            self.result([raw],"wire_fact_shape")

    def test_duplicate_fact_casefold(self):
        self.result([b"type=file;TYPE=file;size=1; sample.zip\r\n"],"wire_duplicate_fact")

    def test_unknown_fact(self):
        self.result([b"type=file;size=1;unique=x; sample.zip\r\n"],"unexpected_fact")

    def test_unsupported_type(self):
        for kind in (b"cdir",b"pdir",b"OS.unix=slink"):
            self.result([b"type="+kind+b"; sample.zip\r\n"],"unsupported_type")

    def test_unsafe_names(self):
        for name in (b"../sample.zip",b"CON.zip",b" sample.zip",b"sample.zip ",b"a/b"):
            self.result([b"type=file;size=1; "+name+b"\r\n"],"unsafe_name")

    def test_case_collision(self):
        self.result([b"type=file;size=1; sample.zip\r\ntype=file;size=2; SAMPLE.ZIP\r\n"],"duplicate_name")

    def test_size_checks(self):
        for value in (b"01",b"-1",b"1.0",b""):
            self.result([b"type=file;size="+value+b"; sample.zip\r\n"],
                        "wire_fact_shape" if not value else "invalid_size")
        self.result([b"type=dir;size=1; folder\r\n"],"invalid_size")

    def test_fraction_or_invalid_modify(self):
        for value in (b"20261219010101.123",b"20260230000000"):
            self.result([b"type=file;size=1;modify="+value+b"; sample.zip\r\n"],"invalid_modify")

    def test_row_budget(self):
        self.result([b"type=dir; folder\r\n"*257],"row_budget")

    def test_line_budget(self):
        self.result([b"type=dir; "+b"a"*513+b"\r\n"],"wire_line_budget")

    def test_total_wire_budget(self):
        self.result([b"a"*65536,b"b"],"synthetic_data_invalid")

    def test_incomplete_terminal_before_parsing(self):
        for index,value,reason in ((9,426,"synthetic_inventory_incomplete"),(10,421,"synthetic_cleanup_unverified")):
            a=transcript([b"not even valid wire"])
            a[index]["value"]=value
            self.assertEqual(m.rehearse_wire_transcript(a),t._report(reason))

    def test_no_partial_census(self):
        self.result([b"type=file;size=1; sample.zip\r\ntype=file;size=x; second.zip\r\n"],"invalid_size")

    def test_cli_inert(self):
        p=subprocess.run([sys.executable,"-I","-S","-B",m.__file__,"--live"],capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stderr,"")
        self.assertEqual(json.loads(p.stdout),{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0})
