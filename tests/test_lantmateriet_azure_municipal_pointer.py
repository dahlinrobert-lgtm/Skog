from __future__ import annotations
import hashlib, json, unittest
from types import SimpleNamespace
from azure.core import MatchConditions
from scripts.lantmateriet_azure_municipal_pointer import publish_active_municipal_version

class Exists(Exception): status_code = 409
class Modified(Exception): status_code = 412
class Downloader:
    def __init__(self, value): self.value = value
    def readall(self): return self.value
class Blob:
    def __init__(self, container, name): self.container, self.name = container, name
    def upload_blob(self, data, *, overwrite, metadata, content_settings, etag=None, match_condition=None):
        value = data.read() if hasattr(data, "read") else bytes(data)
        existing = self.container.store.get(self.name)
        if existing and not overwrite: raise Exists()
        if existing and overwrite:
            if match_condition != MatchConditions.IfNotModified or etag != existing["etag"]: raise Modified()
            if self.container.fail_next_conditional:
                self.container.fail_next_conditional = False
                raise Modified()
            if self.container.race_next_conditional is not None:
                self.container.store[self.name] = self.container.race_next_conditional
                self.container.race_next_conditional = None
                raise Modified()
        if not existing and overwrite: raise Modified()
        self.container.revision += 1
        self.container.store[self.name] = {"data":value,"metadata":dict(metadata),"etag":f"etag-{self.container.revision}"}
    def get_blob_properties(self):
        value=self.container.store[self.name]
        return SimpleNamespace(metadata=value["metadata"],etag=value["etag"])
    def download_blob(self): return Downloader(self.container.store[self.name]["data"])
class Container:
    def __init__(self):
        self.store={}; self.revision=0; self.fail_next_conditional=False; self.race_next_conditional=None
    def get_blob_client(self,name): return Blob(self,name)

class AzureMunicipalPointerTests(unittest.TestCase):
    def setUp(self):
        self.container=Container(); self.delivery_id="run-20261210-2580"
        payload=b"synthetic municipality zip"; digest=hashlib.sha256(payload).hexdigest()
        manifest={"delivery_id":self.delivery_id,"status":"complete","complete":True,
          "packages":[{"file":"packages/2580.zip","bytes":len(payload),"sha256":digest}]}
        raw=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()
        self.container.store[f"deliveries/{self.delivery_id}/packages/2580.zip"]={"data":payload,"metadata":{"sha256":digest,"bytes":str(len(payload))},"etag":"package"}
        self.container.store[f"deliveries/{self.delivery_id}/manifest.json"]={"data":raw,"metadata":{"sha256":hashlib.sha256(raw).hexdigest(),"bytes":str(len(raw))},"etag":"manifest"}
    def publish(self):
        return publish_active_municipal_version(self.container,municipality_code="2580",delivery_id=self.delivery_id)
    def pointer(self): return self.container.get_blob_client("municipalities/2580/active.json")
    def test_create_only_initial_pointer_and_retry(self):
        first=self.publish(); second=self.publish()
        self.assertEqual(first,second); self.assertEqual(json.loads(self.pointer().download_blob().readall()),first)
    def test_conditional_write_failure_preserves_existing_pointer(self):
        self.publish(); before=self.pointer().download_blob().readall()
        self.container.fail_next_conditional=True
        with self.assertRaisesRegex(RuntimeError,"concurrently"): self.publish()
        self.assertEqual(self.pointer().download_blob().readall(),before)
    def test_concurrent_writer_wins_and_is_not_overwritten(self):
        self.publish(); competitor=b'{"concurrent_writer":"winner"}'
        self.container.race_next_conditional={"data":competitor,"metadata":{"sha256":hashlib.sha256(competitor).hexdigest(),"bytes":str(len(competitor))},"etag":"competitor"}
        with self.assertRaisesRegex(RuntimeError,"concurrently"): self.publish()
        self.assertEqual(self.pointer().download_blob().readall(),competitor)
    def test_rejects_incomplete_delivery_without_pointer(self):
        key=f"deliveries/{self.delivery_id}/manifest.json"; blob=self.container.store[key]
        manifest=json.loads(blob["data"]); manifest["complete"]=False
        raw=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()
        blob["data"]=raw; blob["metadata"]={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":str(len(raw))}
        with self.assertRaisesRegex(RuntimeError,"complete"): self.publish()
        self.assertNotIn("municipalities/2580/active.json",self.container.store)
    def test_rejects_missing_municipal_package(self):
        with self.assertRaisesRegex(RuntimeError,"exactly one package"):
            publish_active_municipal_version(self.container,municipality_code="2582",delivery_id=self.delivery_id)
    def test_rejects_corrupt_package_readback(self):
        self.container.store[f"deliveries/{self.delivery_id}/packages/2580.zip"]["data"]=b"tampered"
        with self.assertRaisesRegex(RuntimeError,"checksum"): self.publish()
    def test_rejects_unsafe_municipality_code(self):
        with self.assertRaisesRegex(ValueError,"four-digit"):
            publish_active_municipal_version(self.container,municipality_code="../",delivery_id=self.delivery_id)
if __name__=="__main__": unittest.main()
