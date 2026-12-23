"""Regressões de tempo e retomada da voz sem usar gravações privadas."""
import hashlib
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/caso-narrado-gpt/scripts"))
import voz


def token(txt, t):
    return dict(text=txt, id=1, p=0.91, t_dtw=t)


class TestVoz(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.pasta = Path(temp.name)
        self.wav = self.pasta / "voz.wav"

    def gravar(self, valor):
        with wave.open(str(self.wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            w.writeframes(np.full(32000, valor, dtype=np.int16).tobytes())

    def test_fragmentos_pausa_e_pontuacao(self):
        itens = [token(" Co", 15), token("mo", 30), token("?", 132),
                 token(" Ol", 156), token("heira", 190), token(".", 200)]
        resultado = voz.alinhadas([dict(tokens=itens)], 9.0, 2.0)
        self.assertEqual([(j["w"],j["s"],j["e"]) for j in resultado],
                         [("Como?",9.0,9.3),("Olheira.",10.32,10.9)])

    def test_sem_alinhamento(self):
        with self.assertRaises(voz.FalhaVoz):
            voz.alinhadas([dict(tokens=[token(" eu", -1)])], 0, 1.0)

    def test_colisao_de_tempo_sinalizada(self):
        resultado = voz.alinhadas([dict(tokens=[token(" de", 20),token(" um", 20)])], 0, 1.0)
        self.assertEqual(resultado, [dict(w="de um", s=0.0, e=0.2, p=0.0)])

    def test_integridade(self):
        item = self.pasta / "item"
        chave = hashlib.sha256(b"integral").hexdigest()
        with self.assertRaises(voz.FalhaVoz):
            voz.verificar(item, chave)
        item.write_bytes(b"incompleto")
        with self.assertRaises(voz.FalhaVoz):
            voz.verificar(item, chave)
        item.write_bytes(b"integral")
        voz.verificar(item, chave)

    def test_partes_contiguas_limitadas(self):
        pcm = np.full(16000 * 89, 15, dtype=np.int16)
        blocos = voz.dividir(pcm, lambda _: None)
        self.assertTrue(all(0 < b-a <= 28*voz.SR for a, b in blocos))
        self.assertEqual([0]+[b for _,b in blocos], [a for a,_ in blocos]+[len(pcm)])

    def processar(self, termos=""):
        with patch.object(voz.time, "monotonic", side_effect=iter(range(20))):
            return voz.transcrever(self.wav, termos, lambda _: [(0, 16000), (16000, 32000)])

    @patch.dict(os.environ, CN_TEMPO="0.00001")
    @patch.object(voz, "executavel", return_value=None)
    @patch.object(voz, "inferir")
    def test_retomada_e_invalida_audio_e_termos(self, inferir, executavel):
        def saida(txt):
            return [dict(tokens=[token(txt, 50)])]
        inferir.side_effect = [saida("Antiga"), saida("Outra"), saida("Um"), saida("Dois")]
        self.gravar(31)
        with self.assertRaises(SystemExit):
            self.processar()
        self.gravar(64)
        with self.assertRaises(SystemExit):
            self.processar()
        with self.assertRaises(SystemExit):
            self.processar("Termo")
        palavras, _ = self.processar("Termo")
        self.assertEqual([(w["w"],w["s"]) for w in palavras], [("Um",0.0),("Dois",1.0)])
        self.assertEqual(inferir.call_count, 4)
        self.assertFalse(self.wav.with_suffix(".voz.json").exists())

    @patch.object(voz, "executavel", return_value=None)
    @patch.object(voz, "inferir")
    def test_silencio_nao_gera_legendas(self, inferir, executavel):
        self.gravar(0)
        self.assertEqual(self.processar()[0], [])
        inferir.assert_not_called()
