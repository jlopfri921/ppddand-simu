import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import red

BASE=dict(domain="centro.test",staff="profes",pupil="pruebas")
ACL=dict(rg="192.168.10.0/24",ra="192.168.20.0/24")
IP="192.168.10.6"
INTERNAL=dict(BASE,**ACL,ip=IP,mode="interno",dns="coredns")
PRIVATE=dict(INTERNAL,domain="centro.es",mode="privado",provider="manual",email="tic@centro.es")
del PRIVATE["dns"]

class Profiles(unittest.TestCase):
    def test_six(self):
        for p in ({"mode":"local"},INTERNAL,PRIVATE,dict(BASE,domain="centro.es",mode="vps",**ACL),
                  dict(mode="ip",ip=IP,ra=ACL["ra"]),dict(BASE,mode="tunel",domain="centro.es",uuid="00000000-0000-0000-0000-000000000001")):
            red.validate(p)
            if p["mode"]=="tunel":
                a,b,last=red.tunnel(p,Path("."))["ingress"]
                self.assertEqual(last["service"],"http_status:404")
                self.assertTrue(a["service"].endswith(":8443") and b["service"].endswith(":8444"))
            elif p["mode"]!="local":
                cfg=red.config(p)
                self.assertIn("tls_trust_pool file ca-8444.crt",cfg)
                self.assertEqual("ca-8443.crt" in cfg,p["mode"]!="ip")
        self.assertIn("tls cadena.crt privada.key",red.config(PRIVATE))
        self.assertEqual(red.core(INTERNAL).count(IP),2)

    def test_reject(self):
        for change in (dict(staff="pruebas"),dict(domain="bad/name"),dict(port="8444"),
                       dict(port="99999"),dict(ip="0.0.0.0"),dict(rg="192.168.20.1"),
                       dict(ra="0.0.0.0/0"),dict(unexpected=True),dict(ra="10.0.0.1\nrespond 200")):
            with self.assertRaises(ValueError):red.validate(dict(INTERNAL,**change))

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d,patch.object(red,"HOME",Path(d)):
            red.persist(INTERNAL)
            red.persist(PRIVATE)
            red.persist(PRIVATE)
            self.assertEqual(red.read(Path(d)/"anterior.json"),INTERNAL)
            self.assertEqual(red.read(Path(d)/"actual.json"),PRIVATE)
            with patch.object(red,"run") as call,patch.object(red.shutil,"which",return_value="lego"),patch.object(red.subprocess,"check_output",return_value="lego version 4.25.0"):
                red.issue(PRIVATE)
                self.assertIn("--dns",call.call_args.args)
                self.assertEqual(call.call_args.args[-1],"run")
if __name__=="__main__":unittest.main()
