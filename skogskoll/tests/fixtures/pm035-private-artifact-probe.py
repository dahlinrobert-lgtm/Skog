"""Inert future workflow candidate; deterministic synthetic bytes only.

This generator makes strings and in-memory bytes. It does not activate or run
Actions, contact a network, write artifacts, or assert runtime authority.
"""
import base64
import hashlib
import io
import stat
import zipfile

TARGET = 'dahlinrobert-lgtm/skogssikt-beta-qualification'
OWNER = 'dahlinrobert-lgtm'
FILENAME = 'pm035-synthetic-custody-01.zip'
UPLOAD_PIN = 'bbbca2ddaa5d8feaa63e36b76fdaad77386f024f'  # v7.0.0, exact action.yml read
ARCHIVE_PIN = 'b07a932563b8ed45ea75f8f6ecd5cd3b5f1e1b80cdaedcccc60ec76b1df47ae0'
CUSTODY_PIN = '2003b9051f172f084db5091839ceb24dbbba16215884e115fe107574ee308262'
NAMES = ('attempt-started.json', 'index.json', 'tag-receipt.json', 'manifest.json',
         'playwright.json', 'playwright-core.json', 'release.json', 'summary.json')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def members():
    # Deliberately invalid as provider records: these are opaque test bytes.
    return {name: ('SYNTHETIC-ONLY:' + name + '\n').encode('ascii') for name in NAMES}


def archive_bytes():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, body in members().items():
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(info, body)
    return buffer.getvalue()


def verify_bytes(custody, archive, raw):
    expected = archive_bytes()
    if type(raw) is not bytes or raw != expected:
        raise ValueError('not the fixed synthetic archive')
    packet = {'schema': custody.SCHEMA, 'kind': 'SYNTHETIC_ONLY',
              'visibility': 'PRIVATE_DECLARED', 'transport_decision': 'HOLD',
              'files': {n: {'bytes': len(v), 'sha256': sha(v)} for n, v in members().items()}}
    declaration = {'schema': archive.SCHEMA, 'kind': 'SYNTHETIC_ONLY',
                   'visibility': 'PRIVATE_DECLARED', 'archive_bytes': len(expected),
                   'archive_sha256': sha(expected), 'artifact_id': 'SYNTHETIC-ARTIFACT-001',
                   'run_id': 'SYNTHETIC-RUN-001'}
    return archive.review_archive(custody, raw, declaration, packet)


def worker_script():
    data = archive_bytes()
    return '''set -euo pipefail
umask 077
[[ "$REPO" == "TARGET" && "$REF" == "refs/heads/main" && "$IS_PRIVATE" == "true" ]]
[[ "$ACTOR" == "OWNER" && "$TRIGGER" == "OWNER" && "$EVENT" == "workflow_dispatch" ]]
[[ "$RUN_NUMBER" == "1" && "$RUN_ATTEMPT" == "1" && "$CONFIRM" == "RUN-SYNTHETIC-CUSTODY-01" ]]
[[ "$REVIEWED_SHA" =~ ^[0-9a-f]{40}$ && "$HEAD_SHA" == "$REVIEWED_SHA" && "$WORKFLOW_SHA" == "$REVIEWED_SHA" ]]
[[ -d "$RUNNER_TEMP" && -n "$GITHUB_OUTPUT" ]]
out=$(mktemp -d "$RUNNER_TEMP/pm035-custody-XXXXXXXX")
file="$out/FILENAME"
printf '%s' 'BASE64' | base64 --decode > "$file"
[[ $(wc -c < "$file") -eq SIZE ]]
printf '%s  %s\\n' 'DIGEST' "$file" | sha256sum --check --status
printf 'path=%s\\n' "$file" >> "$GITHUB_OUTPUT"
printf '%s\\n' 'SYNTHETIC_BYTES_PREPARED_ONLY'
'''.replace('TARGET', TARGET).replace('OWNER', OWNER).replace('FILENAME', FILENAME).replace('BASE64', base64.b64encode(data).decode('ascii')).replace('SIZE', str(len(data))).replace('DIGEST', sha(data))


def workflow_text():
    lines = '''# INERT REVIEW FIXTURE ONLY. Not installed or authorized as a workflow.
name: PM035 synthetic custody 01 (one-shot candidate)
on:
  workflow_dispatch:
    inputs:
      confirm:
        description: Explicit approved synthetic custody challenge
        required: true
        type: string
        default: DO-NOT-RUN
      reviewed_sha:
        description: Reviewed exact main commit SHA
        required: true
        type: string
        default: DO-NOT-RUN
permissions: {}
jobs:
  synthetic-custody:
    runs-on: ubuntu-24.04
    timeout-minutes: 3
    steps:
      - name: Validate scope and prepare fixed synthetic bytes
        id: prepare
        shell: bash
        env:
          REPO: ${{ github.repository }}
          REF: ${{ github.ref }}
          IS_PRIVATE: ${{ github.event.repository.private }}
          ACTOR: ${{ github.actor }}
          TRIGGER: ${{ github.triggering_actor }}
          EVENT: ${{ github.event_name }}
          RUN_NUMBER: ${{ github.run_number }}
          RUN_ATTEMPT: ${{ github.run_attempt }}
          CONFIRM: ${{ inputs.confirm }}
          REVIEWED_SHA: ${{ inputs.reviewed_sha }}
          HEAD_SHA: ${{ github.sha }}
          WORKFLOW_SHA: ${{ github.workflow_sha }}
        run: |
'''
    lines += ''.join('          ' + line + '\n' for line in worker_script().splitlines())
    lines += '''      - name: Upload single exact synthetic ZIP without re-archiving
        id: upload
        uses: actions/upload-artifact@PIN
        with:
          path: ${{ steps.prepare.outputs.path }}
          archive: false
          if-no-files-found: error
          retention-days: 3
          overwrite: false
          include-hidden-files: false
'''.replace('PIN', UPLOAD_PIN)
    return lines
