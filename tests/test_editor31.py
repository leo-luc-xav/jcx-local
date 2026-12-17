import unittest
from datetime import datetime, timezone

from jcx.listagem import brasilia
from jcx.rascunhos import historico
from tests import test_web


class Editor31(unittest.TestCase):
    setUp = test_web.Web.setUp
    abrir = test_web.Web.abrir
    post = test_web.Web.post

    def test_hora(self):
        self.assertEqual(brasilia(datetime(2026,12,16,22,35)), "16/12/2026 19:35")
        self.assertEqual(brasilia(datetime(2026,12,17,1,20, tzinfo=timezone.utc)), "16/12/2026 22:20")

    def test_lista(self):
        for tipo, pagina in (("NFE", "/"), ("ORC_VENDA", "/?area=orcamentos")):
            id = self.post("/novo", tipo=tipo)["id"]
            self.assertIn('class="numero">—', self.web.get(pagina).text)
            url = f"/documento/{id}/"
            self.post(url+"salvar", versao=1, itens=[dict(quantidade="2", unitario="0")])
            self.assertIn("R$ 0,00", self.web.get(pagina).text)
            self.post(url+"salvar", versao=2, itens=[dict(quantidade="2", unitario="1998,95")])
            self.assertIn("R$ 3.997,90", self.web.get(pagina).text)
            self.post(url+"arquivar", versao=3, confirmar=True)
        self.assertNotIn("3.997,90", self.web.get("/?situacao=todas").text)
        self.assertNotIn("Canceladas", self.web.get("/?area=orcamentos").text)

    def test_ordem(self):
        self.post("/novo")
        url = "/documento/1/salvar"
        item = dict(quantidade="2", unitario="10,00", descricao="Repetido")
        dados = dict(itens=[item]*50, ordem=[None]*50)
        d = self.post(url, versao=1, **dados)
        ids = [x["id"] for x in d["itens"]]
        dados["ordem"] = ids[-1:]+ids[:-1]
        d = self.post(url, versao=2, **dados)
        self.assertEqual([x["id"] for x in d["itens"]], dados["ordem"])
        self.assertEqual(self.post(url, versao=3, **dados)["versao"], 3)
        self.assertEqual(self.web.post(url, json=dict(dados, versao=2)).status_code, 409)
        dados["ordem"][0] = ids[0]
        self.assertEqual(self.web.post(url, json=dict(dados, versao=3)).status_code, 422)
        with self.engine.connect() as db:
            self.assertEqual([e["tipo"] for e in historico(db,1)],["criacao","valores","itens"])

    def test_ordem_ajuste(self):
        self.post("/novo")
        url = "/documento/1/"
        self.post(url+"salvar", versao=1, itens=[dict(quantidade="1", unitario="1")]*2)
        d = self.post(url+"ajustar", versao=2, alvo="4", revisado=True, confirmar=True)
        chave = self.web.get("/conferir/1").json()["chave"]
        self.post(url+"salvar", versao=3, ordem=[x["id"] for x in reversed(d["itens"])], itens=d["itens"])
        self.assertEqual(self.web.get("/previa/1/"+chave).status_code, 409)
        self.assertEqual(self.web.post(url+"desfazer", json=dict(versao=4, confirmar=True)).status_code, 422)

    def test_rapido(self):
        self.assertIn('value="PF" selected', self.web.get("/rapido/cliente?contexto=PF").text)
        self.assertIn('value="CEC" selected', self.web.get("/rapido/cliente?contexto=CEC").text)
        self.assertIn('name="designacao"', self.web.get("/rapido/escola").text)
