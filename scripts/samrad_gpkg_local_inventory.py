#!/usr/bin/env python3
"""Inspect an explicitly authorised, already downloaded Samråd ZIP locally.

No network, source acquisition, import, history observation or publication.
Reuses the existing harvest GeoPackage inspector for aggregate schema checks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import os
import sqlite3
import stat
import subprocess
import sys
import tempfile
import uuid
import zipfile

from scripts.download_skogsstyrelsen_harvest_backups import (
    inspect_geopackage, quote_identifier, sha256_file,
)

NAME = 'sksSamrad_gpkg.zip'
ZIP_LIMIT = 256 * 1024**2
EXPANDED_LIMIT = 1024**3
MEMBER_LIMIT = 64
ROW_LIMIT = 1_000_000
DEADLINE = 180
SHA = re.compile(r'[0-9a-f]{64}')
UUID = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')
FAMILY = {'POINT': 'point', 'MULTIPOINT': 'point', 'LINESTRING': 'line',
          'MULTILINESTRING': 'line', 'POLYGON': 'polygon', 'MULTIPOLYGON': 'polygon'}


class Hold(ValueError):
    pass


def require(ok, code):
    if not ok:
        raise Hold(code)


def regular(path):
    # Reject known symlinks/reparse points in every path component; do not resolve
    # an untrusted link. Operator must still select a trusted, hydrated fixed disk.
    for p in (path, *path.parents):
        s = p.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not (getattr(s, 'st_file_attributes', 0) & 0x400), 'linked_input')
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode), 'not_regular_file')
    return s


def identity(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def copy_pinned(path, dest, expected):
    path = path.absolute()
    require(path.name == NAME and SHA.fullmatch(expected) is not None, 'filename_or_digest')
    if sys.platform == 'win32':
        import ctypes
        require(bool(path.drive) and ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == 3, 'not_fixed_drive')
    before = regular(path)
    require(0 < before.st_size <= ZIP_LIMIT, 'compressed_limit')
    h = hashlib.sha256()
    count = 0
    with path.open('rb') as src, dest.open('xb') as dst:
        require(identity(before) == identity(os.fstat(src.fileno())), 'input_changed')
        while True:
            part = src.read(1024**2)
            if not part:
                break
            count += len(part)
            require(count <= ZIP_LIMIT, 'compressed_limit')
            h.update(part)
            dst.write(part)
        require(identity(before) == identity(os.fstat(src.fileno())), 'input_changed')
    require(identity(before) == identity(regular(path)) and count == before.st_size, 'input_changed')
    require(h.hexdigest() == expected and sha256_file(dest) == expected, 'digest_mismatch')
    return count


def unpack(archive_path, destination):
    with zipfile.ZipFile(archive_path) as z:
        members = z.infolist()
        require(0 < len(members) <= MEMBER_LIMIT, 'member_limit')
        require(sum(m.file_size for m in members) <= EXPANDED_LIMIT, 'expanded_limit')
        names = set()
        for m in members:
            p = PurePosixPath(m.filename)
            require(not p.is_absolute() and '..' not in p.parts and '\\' not in m.filename
                    and not re.match(r'^[A-Za-z]:', m.filename) and '\x00' not in m.filename
                    and m.filename not in names and not (m.flag_bits & 1)
                    and not stat.S_ISLNK(m.external_attr >> 16), 'invalid_zip_member')
            names.add(m.filename)
        gpkg = [m for m in members if not m.is_dir() and m.filename.lower().endswith('.gpkg')]
        require(len(gpkg) == 1 and 0 < gpkg[0].file_size <= EXPANDED_LIMIT, 'gpkg_count_or_size')
        require(z.testzip() is None, 'crc_failure')
        count = 0
        with z.open(gpkg[0]) as src, destination.open('xb') as dst:
            while True:
                part = src.read(1024**2)
                if not part:
                    break
                count += len(part)
                require(count <= gpkg[0].file_size and count <= EXPANDED_LIMIT, 'expanded_limit')
                dst.write(part)
        require(count == gpkg[0].file_size, 'expanded_length')
        return len(members), count


def readonly(path):
    conn = sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)
    try:
        conn.execute('PRAGMA trusted_schema=OFF')
        conn.execute('PRAGMA query_only=ON')
        tables = {r[1]: r[2] for r in conn.execute('PRAGMA main.table_list') if r[0] == 'main'}
        require(all(tables.get(n) == 'table' for n in ('gpkg_contents', 'gpkg_geometry_columns', 'gpkg_spatial_ref_sys')), 'gpkg_core_tables')
        require(conn.execute('PRAGMA application_id').fetchone()[0] == 0x47504B47, 'gpkg_application_id')
        contents = conn.execute("SELECT table_name FROM gpkg_contents WHERE lower(data_type)='features'").fetchall()
        require(0 < len(contents) <= 16 and len({r[0] for r in contents}) == len(contents)
                and all(tables.get(r[0]) == 'table' for r in contents), 'unexpected_feature_tables')
        return conn
    except BaseException:
        conn.close()
        raise


def normal_uuid(value):
    if not isinstance(value, str):
        return None
    if value.startswith('{') and value.endswith('}'):
        value = value[1:-1]
    if not UUID.fullmatch(value):
        return None
    u = uuid.UUID(value)
    return str(u) if u.int else None


def layer_counts(conn, layer):
    count = layer['feature_count']
    require(type(count) is int and 0 < count <= ROW_LIMIT, 'feature_count_limit')
    table = layer['table_name']
    fields = layer['field_names']
    lookup = {name.casefold(): name for name in fields}
    require(len(lookup) == len(fields), 'ambiguous_field_names')
    uid = lookup.get('uuid')
    geom = layer['geometry_column']
    require(geom in fields, 'geometry_column_missing')
    family = FAMILY.get(layer['geometry_type'].upper(), 'other')
    result = {'family': family, 'feature_count': count,
              'uuid_field_present': uid is not None,
              'case_reference_field_present': 'beteckn' in lookup,
              'status_field_present': 'status' in lookup,
              'received_date_field_present': 'inkomdatum' in lookup,
              'missing_or_invalid_uuid': 0, 'duplicate_normalized_uuid': 0, 'null_or_empty_geometry': 0}
    seen = set()
    # Only UUID and geometry presence are evaluated; never emit UUID or geometry.
    expression = quote_identifier(uid) if uid else 'NULL'
    g = quote_identifier(geom)
    query = f'SELECT {expression}, ({g} IS NULL OR length({g})=0) FROM {quote_identifier(table)}'
    actual = 0
    for value, missing in conn.execute(query):
        actual += 1
        require(actual <= ROW_LIMIT, 'feature_count_limit')
        key = normal_uuid(value)
        if key is None:
            result['missing_or_invalid_uuid'] += 1
        elif key in seen:
            result['duplicate_normalized_uuid'] += 1
        else:
            seen.add(key)
        result['null_or_empty_geometry'] += int(bool(missing))
    require(actual == count, 'feature_count_mismatch')
    return result


def inspect(zip_path, expected):
    with tempfile.TemporaryDirectory(prefix='sks-samrad-inventory-') as tmp:
        root = Path(tmp)
        original = root / 'original.zip'
        size = copy_pinned(zip_path, original, expected)
        gpkg = root / 'package.gpkg'
        member_count, expanded = unpack(original, gpkg)
        conn = readonly(gpkg)
        try:
            # Existing read-only aggregate inspector; no network invocation.
            meta = inspect_geopackage(gpkg, sha256_file(gpkg), member_count, 'package.gpkg')
            layers = meta['feature_layers']
            require(sum(r['feature_count'] for r in layers) <= ROW_LIMIT, 'total_feature_count_limit')
            results = [layer_counts(conn, r) for r in layers]
        finally:
            conn.close()
        require(sha256_file(original) == expected, 'working_copy_digest_changed')
        families = sorted(r['family'] for r in results)
        shape_ok = families == ['line', 'point', 'polygon']
        identity_ok = all(r['uuid_field_present'] and not r['missing_or_invalid_uuid'] and not r['duplicate_normalized_uuid'] for r in results)
        presence_ok = all(not r['null_or_empty_geometry'] for r in results)
        status = 'PASS_LOCAL_INVENTORY_ONLY' if shape_ok and identity_ok and presence_ok else 'HOLD'
        return {'status': status, 'zip_bytes': size, 'zip_sha256': expected,
                'gpkg_bytes': expanded, 'gpkg_sha256': meta['geopackage_sha256'],
                'zip_crc': 'ok', 'sqlite_integrity': 'ok', 'crs': 'EPSG:3006',
                'three_geometry_families_confirmed': shape_ok,
                'layer_scoped_uuid_valid_unique': identity_ok,
                'geometry_presence_only_confirmed': presence_ok,
                'layers': sorted(results, key=lambda x: x['family']),
                'source_authenticity_proven': False, 'national_completeness_proven': False,
                'rest_parity_proven': False, 'snapshot_written': False, 'production_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', type=Path, required=True)
    parser.add_argument('--expected-sha256', required=True)
    parser.add_argument('--confirm-local-inspection', action='store_true')
    parser.add_argument('--_worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.confirm_local_inspection:
        parser.error('Explicit --confirm-local-inspection required; no file read')
    if not args._worker:
        try:
            return subprocess.run([sys.executable, '-B', '-m', 'scripts.samrad_gpkg_local_inventory',
                                   '--zip', str(args.zip), '--expected-sha256', args.expected_sha256,
                                   '--confirm-local-inspection', '--_worker'], timeout=DEADLINE).returncode
        except subprocess.TimeoutExpired:
            print(json.dumps({'status': 'HOLD', 'reason': 'overall_deadline', 'temporary_cleanup_may_be_needed': True}))
            return 2
    try:
        result = inspect(args.zip, args.expected_sha256)
    except Hold as exc:
        result = {'status': 'HOLD', 'reason': str(exc)}
    except Exception:
        # Never publish local paths, table names, source identifiers, or exception text.
        result = {'status': 'HOLD', 'reason': 'local_file_or_package_inspection_error'}
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_LOCAL_INVENTORY_ONLY' else 2


if __name__ == '__main__':
    sys.exit(main())
