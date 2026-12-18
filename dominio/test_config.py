import unittest
from dominio import hostname, rules, render

class DomainConfig(unittest.TestCase):
    def test_bad_hosts(self):
        for value in ["localhost","a..es","1.2.3.4","*.centro.es","https://a.centro.es","a.centro.es:443","a.centro.es/ruta","a.centro.es\nfoo"]:
            with self.assertRaises(ValueError):
                hostname(value)

    def test_bad_rules(self):
        for value in ["","::/0","0.0.0.0/0","10.0.0.8/24","staff.invalid","127.0.0.1\nrespond"]:
            with self.assertRaises(ValueError):
                rules(value)

    def test_names_and_modes(self):
        for pair in [("a.centro.es","A.centro.es"),("a.centro.es","b.cole.es"),("a.x.test","b.x.test")]:
            with self.assertRaises(ValueError):
                render(pair,("192.0.2.1","198.51.100.1"),"automatico")

    def test_routing(self):
        for mode in ("interno","automatico"):
            cfg=render(("gestion.centro.es","prueba.centro.es"),("192.0.2.1","198.51.100.0/24"),mode)
            a,b=cfg.split("https://prueba.centro.es {")
            for part,port,network in ((a,8443,"192.0.2.1/32"),(b,8444,"198.51.100.0/24")):
                self.assertIn(f"https://127.0.0.1:{port}",part)
                self.assertIn(f"tls_trust_pool file ca-{port}.crt",part)
                self.assertIn(f"not remote_ip {network}",part)
                self.assertEqual("tls internal" in part,mode=="interno")

if __name__=="__main__":
    unittest.main()
