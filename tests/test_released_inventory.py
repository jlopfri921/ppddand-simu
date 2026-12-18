import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from inventory_released import inventory
from store_released import import_archive
from recover_released_zip import recover

class ReleasedInventoryTests(unittest.TestCase):
    def test_nested_and_unsafe(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            nested=io.BytesIO()
            with zipfile.ZipFile(nested,"w") as archive:
                archive.writestr("guide.pdf",b"synthetic fixture")
            source=root/"source.zip"
            with zipfile.ZipFile(source,"w") as archive:
                archive.writestr("nested.zip",nested.getvalue())
                archive.writestr("duplicate.pdf",b"synthetic fixture")
                archive.writestr("../escape.pdf",b"unsafe")
                archive.writestr("damaged.zip",b"not a zip")
            manifest=import_archive(source,root/"private")
            data=json.loads(manifest.read_text())
            self.assertFalse(data["publication_allowed"])
            self.assertTrue(all(not r["publishable"] for r in data["entries"]))
            rows={r["path"]:r for r in data["entries"]}
            self.assertEqual(rows["../escape.pdf"]["status"],"quarantined")
            self.assertEqual(rows["damaged.zip"]["status"],"quarantined")
            digest=hashlib.sha256(b"synthetic fixture").hexdigest()
            self.assertEqual(rows["guide.pdf"]["object_id"],digest)
            self.assertEqual(rows["duplicate.pdf"]["object_id"],digest)
            self.assertEqual((root/"private"/"objects"/digest).read_bytes(),b"synthetic fixture")
            self.assertEqual(len(list((root/"private"/"objects").iterdir())),1)
            self.assertFalse((root/"escape.pdf").exists())
            with self.assertRaises(FileExistsError):
                import_archive(source,root/"private")

    def test_damaged_nested_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            nested=io.BytesIO()
            with zipfile.ZipFile(nested,"w",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("guide.pdf",b"complete synthetic guide")
                z.writestr("../escape.pdf",b"unsafe")
                z.writestr("tail.pdf",b"truncated synthetic tail")
            raw=nested.getvalue()
            central=raw.index(b"PK\x01\x02")
            damaged=raw[:central-5]
            recovered,issues=recover(damaged)
            self.assertEqual([r["path"] for r in recovered],["guide.pdf"])
            self.assertTrue(issues)
            source=root/"source.zip"
            with zipfile.ZipFile(source,"w") as z:
                z.writestr("damaged.zip",damaged)
            manifest=import_archive(source,root/"private")
            rows={r["path"]:r for r in json.loads(manifest.read_text())["entries"]}
            self.assertEqual(rows["damaged.zip"]["status"],"quarantined")
            self.assertEqual(rows["damaged.zip"]["recovered_count"],1)
            entry=rows["guide.pdf"]
            self.assertEqual(entry["recovery"],"local_header_crc_verified")
            self.assertEqual(entry["rights"],"unverified")
            self.assertFalse(entry["publishable"])
            self.assertEqual((manifest.parent/"objects"/entry["object_id"]).read_bytes(),b"complete synthetic guide")
            self.assertNotIn("tail.pdf",rows)
            self.assertNotIn("../escape.pdf",rows)
            self.assertEqual(len(recover(damaged,max_total=0)[0]),0)
            with self.assertRaises(ValueError):recover(damaged,max_entries=0)

    def test_crc_rejection(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:z.writestr("file.pdf",b"fixture")
        raw=bytearray(buf.getvalue())
        raw[14]^=1
        recovered,issues=recover(bytes(raw))
        self.assertEqual(recovered,[])
        self.assertEqual(issues[0]["reason"],"size_or_crc_mismatch")

    def test_repository_storage_rejected(self):
        with self.assertRaises(ValueError):
            import_archive(Path("unused.zip"),Path(__file__).resolve().parents[1]/"private")

if __name__=="__main__":
    unittest.main()
