"""Synthetic in-memory designation candidate index; no production data or transport."""
import sqlite3
import unicodedata
from scripts.resolve_lantmateriet_property import COMPONENT_FIELDS, LAYERS

def normalize(value):
    if type(value) is not str or not value.strip() or len(value)>200:
        raise ValueError("invalid text")
    return " ".join(unicodedata.normalize("NFC",value).casefold().split())

def build_index(rows):
    db=sqlite3.connect(":memory:")
    try:
        db.execute("""CREATE TABLE candidates (
          package TEXT, archive TEXT, layer TEXT, fid INTEGER,
          municipality TEXT, tract TEXT, block TEXT, unit INTEGER,
          reference TEXT, original_tract TEXT, original_block TEXT,
          PRIMARY KEY(package,archive,layer,fid))""")
        db.execute("CREATE INDEX designation_idx ON candidates(municipality,tract,block,unit)")
        for row in rows:
            if row.get("synthetic") is not True:
                raise ValueError("synthetic fixture required")
            s=row["source"]
            code=row["kommunkod"]
            if type(code) is not str or len(code)!=4 or not code.isascii() or not code.isdigit():
                raise ValueError("invalid municipality")
            if type(row["enhet"]) is not int or type(s["fid"]) is not int or s["layer"] not in LAYERS:
                raise ValueError("invalid source fields")
            if s["package_municipality_code"]!=code or s["archive_sha256"]!="0"*64:
                raise ValueError("synthetic provenance required")
            ref=row["registerenhetsreferens"]
            if ref is not None and (type(ref) is not str or not ref.startswith("SYNTHETIC-")):
                raise ValueError("synthetic reference required")
            db.execute("INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (code,s["archive_sha256"],s["layer"],s["fid"],code,
                 normalize(row["trakt"]),normalize(row["block"]),row["enhet"],
                 ref,row["trakt"],row["block"]))
        db.commit()
        return db
    except Exception:
        db.close()
        raise

def search(db, designation):
    if type(designation) is not dict or set(designation)!=set(COMPONENT_FIELDS):
        raise ValueError("invalid designation")
    code=designation["kommunkod"]
    if type(code) is not str or len(code)!=4 or not code.isascii() or not code.isdigit() or type(designation["enhet"]) is not int:
        raise ValueError("invalid designation")
    rows=db.execute("""SELECT reference,original_tract,original_block,package,archive,layer,fid
        FROM candidates WHERE municipality=? AND tract=? AND block=? AND unit=?
        ORDER BY reference,package,layer,fid LIMIT 101""",
        (code,normalize(designation["trakt"]),normalize(designation["block"]),designation["enhet"])).fetchall()
    result={"customer_publication":False,"synthetic":True,"national_coverage":False}
    if len(rows)>100:
        return {**result,"status":"too_many_candidates","matches":[]}
    refs={r[0] for r in rows if r[0]}
    signatures={(r[1],r[2]) for r in rows}
    status=("no_match_in_fixture" if not rows else "missing_reference" if not refs else
            "ambiguous" if len(refs)>1 or any(not r[0] for r in rows) or len(signatures)>1
            else "candidate")
    return {**result,"status":status,"matches":[dict(zip(
        ("reference","original_tract","original_block","package","archive","layer","fid"),r)) for r in rows]}
