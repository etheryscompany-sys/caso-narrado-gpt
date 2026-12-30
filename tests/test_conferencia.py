"""Testes sem mídias de pacientes. Execute python -m unittest discover -s tests."""
from pathlib import Path
from types import SimpleNamespace
import copy
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/caso-narrado-gpt/scripts"))
import biblioteca
import conferencia as conf


class Marcas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Path(self.tmp.name)
        self.pal = [dict(w="Falta",s=1.40,e=1.60), dict(w="de",s=1.60,e=1.78),
                    dict(w="contorno.",s=1.80,e=2.24)]
        self.cena = dict(midia="antes.jpg", tipo="foto", t0=0.0, t1=2.6)
        self.item = dict(area="mandibula", em=2, desde=0, palavra="contorno")
        self.tr = dict(origem=self.item, t0=1.8, dur=1.05, foto="antes.jpg", fora={}, cenas={0},
                       area="mandibula", caminhos=[([1,2],1.)])
        self.mapa = {"cenas":[{"em":0, "midia":"antes.jpg"}], "tracos":[self.item]}
        self.m = SimpleNamespace(pal=self.pal, tracos=[self.tr], cenas=[self.cena], dur=2.6,
                                 cartao=False, par=False, somem=None, tipo="perfil", trab=self.t)
    def check(self):
        return conf.conferir(self.m, self.mapa, dict(cortado=True,velocidade=1.1))
    def test_todos_estilos(self):
        for tipo in ("perfil","lousa","dividido","canto","cartao","simetria","par"):
            base=copy.deepcopy(self.m)
            base.tipo=tipo
            base.par=tipo=="par"
            base.cartao=tipo in ("cartao","simetria","par")
            if base.par: base.tracos[0]["fim"]=1e9
            conf.planejar(base,self.mapa)
            q=conf.conferir(base,self.mapa,dict(cortado=True,velocidade=1.1))
            self.assertGreaterEqual(q["tracos"][0]["quadros_completos"],4,tipo)
            self.assertEqual(q["tracos"][0]["duracao"],1.05)
            self.assertGreaterEqual(q["tracos"][0]["inicio"],1.40)
    def test_troca_de_foto(self):
        self.tr["foto"]="outra.jpg"
        with self.assertRaises(SystemExit):conf.planejar(self.m,self.mapa)
    def test_reindexacao(self):
        conf.validar(self.mapa,self.pal,2.6,{})
        self.item["em"]=1
        with self.assertRaises(SystemExit):conf.validar(self.mapa,self.pal,2.6,{})
    def test_sem_autorizacao_nao_antecipa(self):
        self.item.pop("desde")
        conf.planejar(self.m,self.mapa)
        self.assertEqual(self.tr["t0"],1.8)
        with self.assertRaises(SystemExit):self.check()
    def test_saida_precoce(self):
        conf.planejar(self.m,self.mapa)
        for curva in ("somem","fora","troca"):
            m=copy.deepcopy(self.m)
            if curva=="somem":m.somem=(2.0,0)
            if curva=="fora":m.tracos[0]["fora"]={0:2.0}
            if curva=="troca":m.cenas[0]["t1"]=2.0
            with self.assertRaises(SystemExit):conf.conferir(m,self.mapa,{"cortado":True})
    def test_respeita_inicio_escolhido(self):
        self.item["antes_s"]=.2
        conf.planejar(self.m,self.mapa)
        self.assertEqual(self.tr["t0"],1.8)
    def test_par_invertido(self):
        self.mapa["cenas"][0]={"em":0,"cartao":["depois.jpg","antes.jpg"]}
        with self.assertRaises(SystemExit):conf.validar(self.mapa,self.pal,2.6,{"depois.jpg":{},"antes.jpg":{}})
    def test_canto_quadro_zero(self):
        self.mapa.update(tipo="canto",profissional=[dict(em=0,modo="grande")])
        self.assertEqual(biblioteca.aplicar(self.mapa,self.pal,{})["profissional"][0]["t"],0)
        self.mapa["profissional"][0]["t"]=1.2
        self.assertEqual(biblioteca.aplicar(self.mapa,self.pal,{})["profissional"][0]["t"],1.2)
    def test_camara_duracao_e_descarte(self):
        conf.planejar(self.m,self.mapa)
        self.cena["camera"]=dict(zoom=[1.0,1.1])
        with self.assertRaises(SystemExit):self.check()
        self.cena.pop("camera")
        self.tr["dur_padrao"]=self.tr["dur"]
        self.tr["dur"]=.01
        with self.assertRaises(SystemExit):self.check()
        self.m.tracos=[]
        with self.assertRaises(SystemExit):self.check()

    def test_cache(self):
        pasta=self.t/"_cn"
        pasta.mkdir()
        chave=conf.identidade(pasta,self.t)
        (pasta/"conferencia.json").write_text("{}",encoding="utf8")
        self.assertEqual(chave,conf.identidade(pasta,self.t))
        (pasta/"palavras.json").write_text("{}",encoding="utf8")
        self.assertNotEqual(chave,conf.identidade(pasta,self.t))

if __name__=="__main__":
    unittest.main()
