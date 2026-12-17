import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from jcx.consultas import baixar, proposta, sugestoes
from tests import test_web
from tests.test_etapa2 import END

CNPJ = "00000001000136"
DADOS = dict(cnpj=CNPJ, razao_social="CEC DA EM Árvore", logradouro="Rua Sol",
             descricao_tipo_de_logradouro="RUA", codigo_municipio="1234",
             codigo_municipio_ibge=3304557, qsa=[{"nome": "NÃO EXPOR"}])


class Consultas(unittest.TestCase):
    setUp = test_web.Web.setUp
    abrir = test_web.Web.abrir
    post = test_web.Web.post

    @patch("jcx.consultas.baixar", return_value=DADOS)
    def test_cnpj(self, http):
        for valor in (CNPJ, "00.000.001/0001-36"):
            r = self.post("/consulta/cnpj", valor=valor)
            self.assertEqual(r["campos"], dict(nome="CEC DA EM Árvore", logradouro="Rua Sol", ibge="3304557"))
            http.assert_called_with("https://minhareceita.org/"+CNPJ)
        self.assertNotIn("Árvore", self.web.get("/?area=cadastros").text)

    @patch("jcx.consultas.baixar", return_value=DADOS)
    def test_local(self, http):
        id = self.post("/cadastro/cliente", nome="Original", natureza="PJ", ativo=False,
                       documento=CNPJ, **END)["id"]
        self.assertFalse(self.post("/consulta/cnpj", valor=CNPJ)["existente"]["ativo"])
        for valor in ("01234567890", "12ABC34501DE35", "00000001000137"):
            self.assertEqual(self.web.post("/consulta/cnpj", json={"valor": valor}).status_code, 422)
        http.assert_not_called()
        self.post("/consulta/cnpj", valor=CNPJ, id=id)
        http.assert_called_once()

    @patch("jcx.consultas.baixar")
    def test_cep(self, http):
        http.return_value = dict(cep="01234-567", localidade="Vila", complemento="Ignorar")
        self.assertEqual(self.post("/consulta/cep", valor="01234-567")["campos"], {"municipio":"Vila"})
        http.assert_called_with("https://viacep.com.br/ws/01234567/json/")
        for erro in (True, "true"):
            http.return_value = dict(erro=erro)
            self.assertEqual(self.web.post("/consulta/cep", json={"valor":"01234567"}).status_code, 422)

    def test_erros(self):
        for falha in [TimeoutError(), OSError()] + [HTTPError("", n, "", {}, None) for n in (400,404,429,500)]:
            with patch("jcx.consultas.build_opener") as criar:
                criar.return_value.open.side_effect = falha
                with self.assertRaises(ValueError):
                    baixar("https://viacep.com.br/ws/01234567/json/")
        for dados in ([], {"cnpj":"00000002000180"}):
            with self.assertRaises(ValueError):
                sugestoes("cnpj", CNPJ, dados)

    def test_vinculo(self):
        mun = self.post("/cadastro/cliente", nome="Mun", natureza="PJ", papel="MUNICIPIO",
                        documento="00000002000180", **END)["id"]
        cec = self.post("/cadastro/cliente", nome="CEC DA EM Árvore", natureza="PJ", papel="CEC",
                        documento=CNPJ, **END)["id"]
        url = f"/?area=cadastros&ficha=cliente&id={cec}"
        self.assertIn("Cadastrar escola vinculada", self.web.get(url).text)
        self.assertIn('value="EM Árvore"', self.web.get(f"/?area=cadastros&ficha=escola&cec={cec}").text)
        self.post("/cadastro/escola", municipio_id=mun, cec_id=cec, nome="Exemplo", designacao="0001234", **END)
        self.assertIn("Abrir escola", self.web.get(url).text)

    def test_offline(self):
        with patch.dict("os.environ", JCX_OFFLINE="1"), patch("jcx.consultas.build_opener") as criar:
            self.assertEqual(self.web.post("/consulta/cnpj", json={"valor":CNPJ}).status_code, 422)
            criar.assert_not_called()
            self.post("/cadastro/cliente", nome="Manual", natureza="PJ", documento=CNPJ, **END)

    def test_dados_minimos(self):
        from jcx import modelos as m
        from sqlalchemy import select
        from jcx.rascunhos import historico
        with self.assertNoLogs("jcx", level="INFO"), patch("jcx.consultas.baixar", return_value=DADOS):
            r = self.post("/consulta/cnpj", valor=CNPJ)
            self.post("/cadastro/cliente", documento=CNPJ, natureza="PJ", **dict(END, **r["campos"]))
            self.post("/novo")
        with self.engine.connect() as db:
            self.assertNotIn("NÃO EXPOR", str(db.execute(select(m.cliente)).all()))
            self.assertNotIn("NÃO EXPOR", str(historico(db, 1)))

    def test_tamanho_e_json(self):
        with patch("jcx.consultas.build_opener") as criar:
            mock = criar.return_value.open.return_value.__enter__.return_value
            for corpo in (b"x"*524289, b"{invalido"):
                mock.read.return_value = corpo
                with self.assertRaises(ValueError):
                    baixar("https://viacep.com.br/ws/01234567/json/")

    @patch("jcx.consultas.build_opener")
    def test_identificacao_http(self, criar):
        abrir = criar.return_value.open
        abrir.return_value.__enter__.return_value.read.return_value = b'{"ok":true}'
        url = "https://minhareceita.org/"+CNPJ
        self.assertEqual(baixar(url), {"ok": True})
        pedido = abrir.call_args.args[0]
        self.assertEqual(pedido.full_url, url)
        self.assertEqual(pedido.get_header("Accept"), "application/json")
        self.assertEqual(pedido.get_header("User-agent"), "JCX-Local/3.1")
        abrir.side_effect = HTTPError(url, 403, "", {}, None)
        with self.assertRaisesRegex(ValueError, "HTTP 403"):
            baixar(url)
