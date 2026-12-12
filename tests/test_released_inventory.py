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

    def test_repository_storage_rejected(self):
        with self.assertRaises(ValueError):
            import_archive(Path("unused.zip"),Path(__file__).resolve().parents[1]/"private")

if __name__=="__main__":
    unittest.main()
