"""Offline validation of the 2004–2025 Satmosaik metadata delivery."""
import argparse
import collections
import csv
import datetime
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

YEARS = set(range(2004, 2026))
HEADER = "Mosaic_index,ImageID,Mission,Instrument,Mode,Imaging_DateTime,Grid_Reference,Scene_Ulc_N,Scene_Ulc_E,Scene_Urc_N,Scene_Urc_E,Scene_Llc_N,Scene_Llc_E,Scene_Lrc_N,Scene_Lrc_E,WKID".split(",")
LIMIT = 32 * 1024 * 1024


def members(raw, prefix, nested=False):
    if len(raw) > LIMIT:
        raise ValueError("archive size limit")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos = z.infolist()
        if len(infos) > 64 or sum(i.file_size for i in infos) > LIMIT:
            raise ValueError("expanded archive limit")
        if len({i.filename for i in infos}) != len(infos):
            raise ValueError("duplicate archive member")
        result = {}
        inner = None
        for i in infos:
            if i.is_dir():
                if i.filename not in ("Satmosaik_2_0/", prefix):
                    raise ValueError("unexpected directory")
                continue
            match = re.fullmatch(re.escape(prefix) + r"mosaik([0-9]{4})\.txt", i.filename)
            if match:
                year = int(match[1])
                result[year] = z.read(i)
            elif not nested and i.filename == prefix + "mosaik2025.zip":
                inner = z.read(i)
            else:
                raise ValueError("unexpected archive member")
        if set(result) != YEARS:
            raise ValueError("unexpected year coverage")
        if not nested:
            if inner is None or members(inner, "", True) != result:
                raise ValueError("nested archive mismatch")
        return result


def validate(raw):
    files = members(raw, "Satmosaik_2_0/Metadata/")
    report = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
              "nested_identical": True, "years": {}, "rows": 0,
              "index_gaps_from_one": 0, "missing_wkid": 0,
              "timezone": "unspecified; no UTC inference"}
    for year, data in sorted(files.items()):
        reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        if next(reader, None) != HEADER:
            raise ValueError(f"{year}: schema mismatch")
        indices = set()
        missions = collections.Counter()
        wkids = collections.Counter()
        for row in reader:
            if len(row) != len(HEADER):
                raise ValueError(f"{year}: row width")
            if not re.fullmatch(r"[1-9][0-9]{0,8}", row[0]):
                raise ValueError(f"{year}: invalid index")
            index = int(row[0])
            if index in indices:
                raise ValueError(f"{year}: duplicate index")
            indices.add(index)
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?", row[5]):
                raise ValueError(f"{year}: invalid timestamp")
            date = datetime.datetime.fromisoformat(row[5])
            if date.year != year:
                raise ValueError(f"{year}: timestamp year mismatch")
            missions[row[2]] += 1
            wkids[row[15]] += 1
        if not indices:
            raise ValueError(f"{year}: empty metadata")
        gaps = max(indices) - len(indices)
        report["years"][str(year)] = {"rows": len(indices), "min_index": min(indices),
            "max_index": max(indices), "index_gaps_from_one": gaps,
            "missions": dict(missions), "wkids": dict(wkids)}
        report["rows"] += len(indices)
        report["index_gaps_from_one"] += gaps
        report["missing_wkid"] += wkids[""]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with args.archive.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    print(json.dumps(validate(raw), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
