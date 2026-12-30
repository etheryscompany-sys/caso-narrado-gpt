"""Regressões sem voz, fotos ou legendas de casos reais."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/caso-narrado-gpt/scripts"))
import fidelidade as f
import conferencia as conf
from comum import gravar_json


class Fidelidade(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.d = dict(cortado=True, palavras=[dict(w=t, s=i/2, e=(i+1)/2)
                                              for i,t in enumerate("Um olhar mais leve.".split())])
        gravar_json(self.p / "segmentos.json", dict(fala_sha256=f.chave(self.d)))
        self.m = dict(tracos=[dict(area="olheira", fase="queixa", em=1, palavra="olhar")])
    def testar(self):
        f.verificar(self.p,self.d,self.m)

    def test_textos_originais_em_todos(self):
        for tipo in ("cartao","par","simetria","lousa","perfil","dividido","canto"):
            with self.subTest(tipo=tipo):
                self.m.update(tipo=tipo, corrige=[dict(de=1, texto="Olhar!")])
                self.testar()
                self.m["corrige"][0]["texto"] = "sorriso"
                with self.assertRaises(SystemExit): self.testar()

    def test_corrigir_apos_ouvir(self):
        self.m["corrige"]=[dict(de=1, texto="sorriso")]
        f.registrar_escuta(self.p, self.d, 3.0, [dict(w="sorriso",s=0,e=.5)])
        with self.assertRaises(SystemExit): self.testar()
        f.registrar_escuta(self.p, self.d, .27, [dict(w="sorriso",s=.2,e=.65)])
        self.testar()

    def test_correcao_indicada(self):
        self.m["corrige"] = [dict(de=1, texto="sorriso", solicitado=True)]
        self.testar()
        for x in (dict(de=1,texto=""),dict(de=-1, texto="um"),dict(de=0,ate=1,texto="um olhar")):
            self.m["corrige"] = self.m["corrige"][:1]+[x]
            with self.assertRaises(SystemExit): self.testar()

    def test_titulo(self):
        self.m["titulo"] = dict(em=0,em2=2,texto="Um olhar",texto2="mais leve")
        self.testar()
        self.m["titulo"]["texto2"]="sem defeitos"
        with self.assertRaises(SystemExit): self.testar()
        self.m["titulo"]["solicitado"]=True
        self.testar()

    def test_fala_adulterada(self):
        for k,v in [("w","Outro"),("s",.5)]:
            with self.subTest(k=k):
                dados=copy.deepcopy(self.d)
                dados["palavras"][0][k]=v
                with self.assertRaises(SystemExit): f.verificar(self.p,dados,self.m)

    def test_ancora(self):
        for campo in [dict(t=.5),dict(fase="incerta"),dict(antes_s=2),dict(palavra="")]:
            m=copy.deepcopy(self.m)
            m["tracos"][0].update(campo)
            with self.assertRaises(SystemExit): f.verificar(self.p, self.d, m)

    def test_previa_obsoleta(self):
        with self.assertRaises(SystemExit): f.previa(self.p,self.m,"versao")
        (self.p/"previa.jpg").write_bytes(b"teste")
        f.previa(self.p,self.m,"versao",salvar=True)
        f.previa(self.p,self.m,"versao")
        with self.assertRaises(SystemExit): f.previa(self.p,self.m,"outra")
        for campo in ["titulo","tracos","cenas","corrige"]:
            with self.assertRaises(SystemExit): f.previa(self.p,dict(self.m,**{campo:1}),"versao")
        (self.p/"previa.jpg").write_bytes(b"outra")
        with self.assertRaises(SystemExit): f.previa(self.p,self.m,"versao")
