from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

from jcx.banco import conectar, migrar
from jcx.web import criar_app
from tests.test_etapa2 import END, ESC

URL = "http://127.0.0.1:8000"


class Web(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.path = Path(pasta.name) / "local.db"
        self.abrir()

    def abrir(self):
        self.engine = conectar(self.path)
        migrar(self.engine)
        self.addCleanup(self.engine.dispose)
        self.web = TestClient(criar_app(self.engine), base_url=URL)
        self.addCleanup(self.web.close)
        token = re.search('name="csrf" content="(.*?)"', self.web.get("/").text)[1]
        self.web.headers.update({"Origin": URL, "X-CSRF": token})

    def post(self, url, **dados):
        r = self.web.post(url, json=dados)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_protecao(self):
        for k, status in (("Host", 400), ("Origin", 403), ("X-CSRF", 403)):
            self.assertEqual(self.web.post("/novo", headers={k: "externo"}, json={}).status_code, status)
        self.assertEqual(self.web.post("/novo", content=b"x"*4200000).status_code, 413)

    def test_cadastros(self):
        cliente = self.post("/cadastro/cliente", nome="<script>x</script>", natureza="PJ",
                            papel="MUNICIPIO", documento="00000001000136", **END)["id"]
        escola = self.post("/cadastro/escola", municipio_id=cliente, **ESC)["id"]
        for ficha in ("empresa", "cliente", "escola"):
            self.assertEqual(self.web.get("/?area=cadastros&ficha="+ficha).status_code, 200)
        self.assertIn("&lt;script&gt;", self.web.get("/?area=cadastros").text)
        self.post("/novo")
        res = self.post("/documento/1/salvar", versao=1, escola_id=escola)
        self.assertEqual(res["cliente_id"], cliente)
        self.assertIn("0515020", res["informacoes"])
        falha = self.web.post("/documento/1/salvar", json=dict(versao=2, modalidade="CEC"))
        self.assertIn("sem CEC", falha.text)
        self.post("/documento/1/salvar", versao=2, modalidade="PF")

    def test_conflito_reinicio(self):
        self.post("/novo")
        url = "/documento/1/salvar"
        self.post(url, versao=1, adicionais="Gravado")
        self.assertEqual(self.web.post(url, json=dict(versao=1, adicionais="Perdido")).status_code, 409)
        self.engine.dispose()
        self.abrir()
        self.assertIn("Gravado", self.web.get("/?id=1").text)
        self.assertEqual(self.post(url, versao=2, adicionais="Gravado")["versao"], 2)

    def test_orcamentos(self):
        for tipo in ("ORC_VENDA", "ORC_SERVICO"):
            id = self.post("/novo", tipo=tipo)["id"]
            url = f"/documento/{id}/"
            self.post(url+"salvar", versao=1, modalidade="DIRETA")
            self.post(url+"duplicar", versao=2)
            self.assertEqual(self.web.post(url+"arquivar", json={"versao": 2}).status_code, 400)
            self.post(url+"arquivar", versao=2, confirmar=True)
        self.assertIn("Orçamento de serviço", self.web.get("/?area=orcamentos").text)

    def test_importacao(self):
        from tests.test_importacao import CSV
        self.post("/novo")
        tabela = self.web.post("/tabela/csv", content=CSV.encode()).json()
        self.assertEqual(self.post("/revisar", **tabela)["quantidade"], 1)
        dados = dict(tabela, confirmar=True, modo="somar", versao=1)
        url = "/documento/1/importar"
        self.assertEqual(self.post(url, **dados)["itens"][0]["total"], "3997.90")
        self.assertEqual(self.web.post(url, json=dados).status_code, 409)
        dados.update(versao=2, modo="trocar")
        dados["linhas"][1][1][0] = "1"
        self.assertEqual(self.web.post(url, json=dados).status_code, 422)
        self.assertEqual(self.post("/documento/1/salvar", versao=2)["itens"][0]["ncm"], "00112233")

    def test_editor(self):
        self.post("/novo")
        url = "/documento/1/salvar"
        itens = [dict(descricao=str(i), quantidade="2", unitario="1,25") for i in range(50)]
        d = self.post(url, versao=1, itens=itens)
        self.assertEqual(d["itens"][49]["total"], "2.50")
        itens[5]["quantidade"] = "0"
        self.assertIn("Linha 6", self.web.post(url, json=dict(versao=2, itens=itens)).text)
        self.assertEqual(len(self.post(url, versao=2)["itens"]), 50)

    def test_ajuste_persistente(self):
        self.post("/novo")
        url = "/documento/1/"
        itens = [dict(quantidade=str(q), unitario="1,00") for q in (2, 3)]
        self.post(url+"salvar", versao=1, itens=itens)
        argumentos = dict(versao=2, alvo="5,01")
        self.assertEqual(self.post(url+"simular", **argumentos)["precos"], ["0.99", "1.01"])
        self.assertEqual(self.web.post(url+"ajustar", json=argumentos).status_code, 422)
        self.post(url+"ajustar", **argumentos, confirmar=True, revisado=True)
        self.engine.dispose()
        self.abrir()
        d = self.post(url+"desfazer", confirmar=True, versao=3)
        self.assertEqual([x["unitario"] for x in d["itens"]], ["1.00", "1.00"])
        from jcx.rascunhos import historico
        with self.engine.connect() as db:
            self.assertEqual([e["tipo"] for e in historico(db, 1)][-4:],
                             ["valores", "ajuste", "valores", "reversao"])

    def test_previa(self):
        self.post("/novo")
        self.post("/documento/1/salvar", versao=1, itens=[{"descricao": "<x>"}])
        r = self.web.get("/conferir/1").json()
        self.assertIn("#ncm-1", str(r["erros"]))
        self.assertTrue(r["avisos"])
        url = "/previa/1/"+r["chave"]
        self.assertIn("RASCUNHO — SEM VALIDADE FISCAL", self.web.get(url).text)
        self.assertIn("&lt;x&gt;", self.web.get(url).text)
        self.post("/documento/1/salvar", versao=2, adicionais="Teste")
        self.assertEqual(self.web.get(url).status_code, 409)
