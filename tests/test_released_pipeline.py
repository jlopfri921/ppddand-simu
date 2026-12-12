import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import wave
import zipfile
import shutil

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from store_released import import_archive
from extract_released import extract
from link_released import link
from review_released_scoring import review
from extract_released_images import extract_images
from index_released_audio import index_audio
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from PIL import Image

def pdf(text):
    writer=PdfWriter()
    page=writer.add_blank_page(300,300)
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
    page[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):writer._add_object(font)})})
    content=DecodedStreamObject()
    content.set_data(("BT /F1 12 Tf 20 250 Td ("+text+") Tj ET").encode("ascii"))
    page[NameObject("/Contents")]=writer._add_object(content)
    out=io.BytesIO()
    writer.write(out)
    return out.getvalue()

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        image=io.BytesIO()
        Image.new("RGB",(16,16),"red").save(image,format="PDF")
        audio=io.BytesIO()
        with wave.open(audio,"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
            w.writeframes(b"\x00\x00"*24000)
        archive=self.root/"fixture.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr("ordinario/Cuadernillo.pdf",pdf("RE_2S_LEI_08_03 pregunta ficticia"))
            z.writestr("ordinario/Guia de codificacion.pdf",pdf("RE_2S_LEI_08_03 Codigo 0 Codigo 1 Codigo 9 rubrica"))
            z.writestr("imagen.pdf",image.getvalue())
            z.writestr("audio.wav",audio.getvalue())
            z.writestr("audio.mp3",audio.getvalue())
            z.writestr("corrupto.wav",b"bad audio")
        self.manifest=import_archive(archive,self.root/"private")

    def test_text_link_scoring(self):
        pages=extract(self.manifest)
        links=link(pages)
        self.assertEqual(len(links["records"]),1)
        item=links["records"][0]
        self.assertEqual(item["status"],"candidate_pair")
        self.assertEqual(item["variant"],"ordinary")
        score=review(pages,links)["records"][0]
        self.assertEqual(score["evidence"][0]["candidate_codes"],["0","1","9"])
        self.assertIsNone(score["approved_code_mapping"])
        self.assertIsNone(score["approved_rubric"])
        self.assertFalse(score["publishable"])
        # A conflicting variant cannot silently become an approved match.
        guide=next(d for d in pages["documents"] if "Guia" in d["path"])
        guide["path"]="adaptado/Guia de codificacion.pdf"
        split=link(pages)["records"]
        self.assertEqual(len(split),2)
        self.assertEqual({r["variant"] for r in split},{"ordinary","adapted"})
        self.assertEqual(len({r["id"] for r in split}),2)
        self.assertTrue(all(r["status"]=="missing_counterpart" for r in split))
        self.assertTrue(all(not r["publishable"] and r["review_required"] for r in split))
        self.assertTrue(all(len(r["references"])==1 for r in split))

    def test_image_and_tamper(self):
        result=extract_images(self.manifest)
        doc=next(d for d in result["documents"] if d["path"]=="imagen.pdf")
        self.assertEqual(doc["status"],"needs_review")
        image=doc["pages"][0]["images"][0]
        self.assertEqual((image["width"],image["height"]),(16,16))
        self.assertFalse(image["publishable"])
        self.assertTrue((self.manifest.parent/"derived_images"/image["object_id"]).is_file())
        (self.manifest.parent/"objects"/doc["document_sha256"]).write_bytes(b"tampered")
        result=extract_images(self.manifest)
        self.assertEqual(next(d for d in result["documents"] if d["path"]=="imagen.pdf")["status"],"quarantined")

    @unittest.skipUnless(shutil.which("ffmpeg"),"ffmpeg required")
    def test_audio_signature(self):
        rows={r["path"]:r for r in index_audio(self.manifest)["audio"]}
        self.assertEqual(rows["audio.wav"]["duration_seconds"],1)
        self.assertEqual(rows["audio.mp3"]["detected_format"],"wav")
        self.assertTrue(rows["audio.mp3"]["extension_mismatch"])
        self.assertEqual(rows["audio.wav"]["pcm_sha256"],rows["audio.mp3"]["pcm_sha256"])
        self.assertEqual(rows["corrupto.wav"]["status"],"quarantined")
        self.assertTrue(all(not r["publishable"] for r in rows.values()))

if __name__=="__main__":
    unittest.main()
