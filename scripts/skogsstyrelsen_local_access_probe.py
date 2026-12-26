"""Owner-run, metadata-only check of official SKS delivery routes (no imports to install)."""
import argparse
import http.client
import json
import re
import socket
import ssl
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urlsplit

HOST = 'geodpags.skogsstyrelsen.se'
BASE = '/arcgis/rest/services/Geodataportal/'
TARGETS = (
    ('samrad_atom', 'atom', '/geodataport/feeds/Samrad.xml'),
    ('planned_atom', 'atom', '/geodataport/feeds/AvverkAnm.xml'),
    ('completed_atom', 'atom', '/geodataport/feeds/UtfordAvverk.xml'),
    ('samrad_rest', 'service', BASE + 'GeodataportalVisaSamrad/MapServer?f=json'),
    ('planned_rest', '0', BASE + 'GeodataportalVisaAvverkningsanmalan/MapServer/0?f=json'),
    ('completed_rest', '1', BASE + 'GeodataportalVisaUtfordavverkning/MapServer/1?f=json'),
    ('planned_zip', 'range', '/geodataport/data/sksAvverkAnm_gpkg.zip'),
    ('completed_zip', 'range', '/geodataport/data/sksUtfordAvverk_gpkg.zip'),
)
SCOPES = {
    'all': ('samrad', 'planned', 'completed'),
    'priority': ('samrad', 'planned'),
    'samrad': ('samrad',),
    'planned': ('planned',),
    'completed': ('completed',),
}
MAX_BYTES = 256 * 1024
TIMEOUT = 8
ATOM = '{http://www.w3.org/2005/Atom}'
ZIP_PATH = re.compile(r'/geodataport/data/[A-Za-z0-9_.-]+[.]zip', re.ASCII | re.IGNORECASE)
DATE = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})')


def clean_metadata(kind, raw):
    if kind == 'atom':
        # Only UTF-8 XML; no DTD/ENTITY (including UTF-16/NUL tricks).
        source = raw.decode('utf-8-sig', 'strict')
        if '\x00' in source or re.search(r'<!\s*(?:DOCTYPE|ENTITY)', source, re.I):
            raise ValueError('unsafe_xml')
        root = ET.fromstring(source)
        if root.tag != ATOM + 'feed':
            raise ValueError('not_atom_feed')
        links = set()
        for link in root.iter(ATOM + 'link'):
            u = urlsplit(link.get('href', ''))
            if (u.scheme == 'https' and u.netloc == HOST and not u.query and not u.fragment
                    and ZIP_PATH.fullmatch(u.path)):
                links.add(u.path.rsplit('/', 1)[-1])
        stamp = root.findtext(ATOM + 'updated')
        return {'entry_count': len(root.findall(ATOM + 'entry')),
                'feed_updated': stamp if stamp and DATE.fullmatch(stamp) else None,
                'direct_zip_filenames': sorted(links)[:50],
                'direct_zip_count': len(links)}
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError('duplicate_json_key')
            value[key] = item
        return value
    def invalid(_):
        raise ValueError('nonfinite_json')
    data = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
    if not isinstance(data, dict) or 'error' in data:
        raise ValueError('service_error')
    if kind == 'service':
        layers = data.get('layers')
        if not isinstance(layers, list):
            raise ValueError('missing_layers')
        ids = [x.get('id') for x in layers if isinstance(x, dict)]
        if len(ids) != len(layers) or any(type(x) is not int for x in ids) or sorted(ids) != [0, 1, 2]:
            raise ValueError('unexpected_samrad_layers')
        return {'layer_ids': sorted(ids)}
    caps = data.get('capabilities')
    if (type(data.get('id')) is not int or data['id'] != int(kind)
            or data.get('type') != 'Feature Layer' or data.get('geometryType') != 'esriGeometryPolygon'
            or not isinstance(caps, str) or 'query' not in {x.strip().lower() for x in caps.split(',')}):
        raise ValueError('unexpected_harvest_layer')
    return {'layer_id': data['id'], 'query_capability': True}


def probe(target):
    name, kind, path = target
    result = {'route': name, 'status': 'HOLD', 'http_status': None}
    conn = None
    started = time.monotonic()
    stage = 'connect'
    try:
        conn = http.client.HTTPSConnection(HOST, timeout=TIMEOUT, context=ssl.create_default_context())
        conn.connect()
        stage = 'headers'
        headers = {'Accept-Encoding': 'identity', 'Connection': 'close', 'User-Agent': 'Skogssikt-Delivery-Metadata/1.0'}
        if kind == 'range':
            headers['Range'] = 'bytes=0-0'
        conn.request('GET', path, headers=headers)
        response = conn.getresponse()
        result['http_status'] = response.status
        if kind == 'range':
            # Never read ZIP response body, including a server that ignores Range.
            match = re.fullmatch(r'bytes 0-0/([1-9][0-9]{0,15})', response.getheader('Content-Range') or '')
            if response.status == 206 and match and response.getheader('Content-Length') == '1':
                result.update(status='PASS', reason='range_headers_only', declared_zip_bytes=int(match[1]))
            else:
                result['reason'] = 'range_not_confirmed'
        elif response.status != 200:
            result['reason'] = 'non_200'
        elif (response.getheader('Content-Encoding') or 'identity').lower() != 'identity':
            result['reason'] = 'unexpected_encoding'
        else:
            length = response.getheader('Content-Length')
            if length is not None and (not length.isascii() or not length.isdecimal() or len(length) > 10 or int(length) > MAX_BYTES):
                result['reason'] = 'length_limit_or_invalid'
            else:
                stage = 'metadata_body'
                raw = response.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES:
                    result['reason'] = 'metadata_limit'
                else:
                    result.update(clean_metadata(kind, raw))
                    result.update(status='PASS', reason='metadata_shape_verified', metadata_bytes=len(raw))
    except (ValueError, UnicodeError, ET.ParseError, RecursionError):
        result['reason'] = 'invalid_or_unexpected_metadata'
    except socket.gaierror:
        result['reason'] = 'dns_failure'
    except ssl.SSLError:
        result['reason'] = 'tls_failure'
    except (TimeoutError, socket.timeout):
        result['reason'] = 'timeout'
    except (OSError, http.client.HTTPException):
        result['reason'] = 'transport_or_http_failure'
    finally:
        if conn is not None:
            conn.close()
    result.update(stage=stage, elapsed_ms=round((time.monotonic() - started)*1000))
    return result


def run(scope='all'):
    streams = SCOPES[scope]
    targets = tuple(t for t in TARGETS if t[0].split('_', 1)[0] in streams)
    excluded = [t[0] for t in TARGETS if t not in targets]
    reports = []
    stop = False
    for target in targets:
        if stop:
            reports.append({'route': target[0], 'status': 'NOT_ATTEMPTED', 'reason': 'shared_host_connect_failed_or_access_denied'})
            continue
        result = probe(target)
        reports.append(result)
        # Same host: don't repeat failures or explicit access-denial/rate-limit responses.
        stop = ((result['stage'] == 'connect' and result['status'] != 'PASS')
                or result['http_status'] in (401, 403, 429))
    all_pass = all(r['status'] == 'PASS' for r in reports)
    stream_status = {}
    for stream in SCOPES['all']:
        selected = [r for r in reports if r['route'].split('_', 1)[0] == stream]
        stream_status[stream] = ('NOT_SELECTED' if not selected else
                                 'PASS_METADATA_ONLY' if all(r['status'] == 'PASS' for r in selected)
                                 else 'HOLD')
    print(json.dumps({'status': 'PASS_METADATA_ONLY' if all_pass else 'HOLD',
                      'scope': scope, 'excluded_routes': excluded,
                      'stream_status': stream_status,
                      'observed_at_utc': datetime.now(timezone.utc).isoformat(),
                      'routes': reports, 'source_query_or_collection': False,
                      'zip_body_read': False, 'files_written': False}, indent=2))
    return 0 if all_pass else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirm-metadata-only', action='store_true')
    parser.add_argument('--scope', choices=tuple(SCOPES), default='all')
    parser.add_argument('--_worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.confirm_metadata_only:
        parser.error('Explicit --confirm-metadata-only required; no requests made')
    if args._worker:
        return run(args.scope)
    try:
        return subprocess.run([sys.executable, '-B', __file__, '--confirm-metadata-only', '--scope', args.scope, '--_worker'], timeout=100).returncode
    except subprocess.TimeoutExpired:
        print(json.dumps({'status': 'HOLD', 'reason': 'overall_100s_deadline', 'scope': args.scope, 'source_query_or_collection': False}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
