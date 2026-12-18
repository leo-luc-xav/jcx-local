from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from docx import Document
from sqlalchemy import select, func

from jcx import modelos as m, rascunhos as r, documentos, exportacoes as exp
from tests import test_web
from tests.test_etapa2 import END, ESC
from tests.test_orcamentos import xml


def sintetico(arquivo):
    doc = Document()
    doc.add_heading("JCX • TESTE")
    p = doc.add_table(rows=1,cols=1).cell(0,0).paragraphs[0]
    for texto in ("{{ no","me }} · {{ endereco }} · {{ da","ta }}"):
        p.add_run(texto)
    tabela = doc.add_table(rows=1,cols=5)
    for cell,nome in zip(tabela.rows[0].cells,("Código","Descrição","Qtd","Unitário","Total")):
        cell.text = nome
    doc.add_paragraph("R$ {{ valor }}")
    doc.save(arquivo)


class Exportar(unittest.TestCase):
    abrir = test_web.Web.abrir
    post = test_web.Web.post

    def setUp(self):
        test_web.Web.setUp(self)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.modelo = self.dir/"JCX.docx"
        sintetico(self.modelo)
        env = patch.dict(os.environ,JCX_EXPORTACOES=str(self.dir/"arquivos"),
                         JCX_TEMPLATE_VENDA=str(self.modelo))
        env.start()
        self.addCleanup(env.stop)
        self.id = self.post("/novo",tipo="ORC_VENDA")["id"]
        self.salvar = f"/documento/{self.id}/salvar"
        self.url = f"/orcamentos/{self.id}/"
        self.item = dict(descricao="Item TESTE", quantidade="3", unitario="10,25", codigo="0000000000001")
        self.post(self.salvar, versao=1, itens=[self.item])
        self.avulso = dict(nome="TESTE",endereco="Rua Fictícia, 1")

    def pedido(self,v=2):
        args = dict(versao=v,avulso=self.avulso)
        detalhe = self.post(self.url+"revisao",**args)
        return dict(args,assinatura=detalhe["assinatura"],confirmar=True)

    def test_docx_e_falha(self):
        args = self.pedido()
        with patch.object(documentos,"converter_pdf",side_effect=ValueError("Falha simulada")):
            res = self.post(self.url+"exportar",**args)
        self.assertFalse(res["pdf"])
        base = f'/versoes/{res["id"]}/'
        doc = self.web.post(base+"baixar/docx",json={}).content
        d = Document(BytesIO(doc))
        self.assertIn("Rua Fictícia",d.tables[0].cell(0,0).text)
        self.assertEqual(d.tables[1].cell(1,0).text,"0000000000001")
        self.assertEqual(d.tables[1].cell(1,4).text,"R$ 30,75")
        self.assertIn("15 dias",d.paragraphs[-1].text)
        self.assertEqual(self.web.post(base+"baixar/pdf",json={}).status_code,422)
        self.assertEqual(self.web.post(base+"baixar/xml",json={}).status_code,422)
        self.post(self.salvar,versao=2,itens=[])
        self.modelo.unlink()
        with patch.object(documentos,"converter_pdf",return_value=b"%PDF-TESTE%%EOF") as converter:
            self.assertTrue(self.post(base+"converter")["pdf"])
            converter.assert_called_once_with(doc)
        self.assertEqual(self.web.post(base+"baixar/docx",json={}).content,doc)
        with self.engine.connect() as db:
            eventos = [x["tipo"] for x in r.historico(db,self.id)]
            for tipo in ("geracao_docx","falha_pdf","geracao_pdf","download"):
                self.assertIn(tipo,eventos)

    def test_validacao(self):
        args = self.pedido()
        self.modelo.write_bytes(b"quebrado")
        self.assertEqual(self.web.post(self.url+"exportar",json=args).status_code,422)
        self.assertEqual(self.web.post(self.url+"exportar",json=self.pedido()).status_code,422)
        self.modelo.unlink()
        self.assertIn("JCX_TEMPLATE_VENDA",self.web.post(self.url+"revisao",json=args).text)
        self.post(self.salvar,versao=2,adicionais="Outra aba")
        self.assertEqual(self.web.post(self.url+"exportar",json=args).status_code,409)
        with self.engine.connect() as db:
            self.assertFalse(db.scalar(select(func.count()).select_from(m.exportacao)))

    def test_concorrencia(self):
        iniciou, liberar = Event(), Event()
        def lento(_):
            iniciou.set()
            liberar.wait(5)
            return b"%PDF-TESTE%%EOF"
        args = self.pedido()
        with patch.object(documentos,"converter_pdf",side_effect=lento), ThreadPoolExecutor(2) as pool:
            futuro = pool.submit(self.post,self.url+"exportar",**args)
            try:
                self.assertTrue(iniciou.wait(5))
                outra = self.web.post(self.url+"exportar",json=args)
                self.assertEqual(outra.status_code,422)
            finally:
                liberar.set()
            id = futuro.result()["id"]
            self.assertEqual(self.post(self.url+"exportar",**args)["id"],id)
        with self.engine.connect() as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(m.exportacao)),1)

    def test_cadastro_e_confinamento(self):
        mun = self.post("/cadastro/cliente", nome="Mun", natureza="PJ", papel="MUNICIPIO",
                        documento="00000002000180", **END)["id"]
        escola = self.post("/cadastro/escola", municipio_id=mun, **dict(ESC,nome="../../Escola TESTE"))["id"]
        self.post(self.salvar,versao=2,escola_id=escola)
        args = self.pedido(3)
        with patch.object(documentos,"converter_pdf",return_value=b"%PDF-TESTE%%EOF"):
            self.post(self.url+"exportar",**args)
            self.post("/cadastro/escola",id=escola,nome="Novo nome")
            self.assertEqual(self.web.post(self.url+"exportar",json=args).status_code,422)
            self.post(self.url+"exportar",**self.pedido(3))
        with self.engine.connect() as db:
            registros = db.execute(select(m.exportacao).order_by(m.exportacao.c.id)).mappings().all()
            self.assertEqual(len(registros),2)
            self.assertEqual(registros[0]["dados"]["escola"]["nome"],"../../Escola TESTE")
            self.assertNotIn("..",registros[0]["pasta"])
            self.assertNotEqual(registros[0]["pasta"],registros[1]["pasta"])
            self.assertIn("Escola TESTE",Document(BytesIO(exp.ler(registros[0],"docx"))).tables[0].cell(0,0).text)
        with self.assertRaises(ValueError):
            exp.caminho("../fora","docx")

    def test_importar_e_vincular(self):
        self.assertEqual(self.web.get("/notas").json(),[])
        for _ in range(2):
            self.assertEqual(self.web.post("/notas/importar",content=xml(87)).json()["id"],1)
        self.assertEqual(len(self.web.get("/notas").json()),1)
        self.assertTrue(self.web.get("/notas/1").json()["avisos"])
        id = self.post("/notas/1/orcamento",confirmar=True)["id"]
        self.assertIn("0000087",self.web.get(f"/?id={id}").text)
        self.assertEqual(self.web.post("/notas/importar",content=b"<!DOCTYPE NFe><NFe/>").status_code,422)

    def test_servico_e_planilha(self):
        id = self.post("/novo",tipo="ORC_SERVICO")["id"]
        self.assertEqual(self.web.post(f"/orcamentos/{id}/revisao",json={"versao":1}).status_code,422)
        tabela = self.web.post("/tabela/csv",content=b"Produto;Qtd;Preco\nTeste;3;10,00").json()
        self.assertEqual(self.post("/revisar",tipo="ORC_VENDA",**tabela)["quantidade"],1)
        self.assertEqual(self.web.post("/revisar",json=tabela).status_code,422)

    def test_imutabilidade(self):
        from sqlalchemy.exc import IntegrityError
        with patch.object(documentos,"converter_pdf",return_value=b"%PDF-TESTE%%EOF"):
            self.post(self.url+"exportar",**self.pedido())
        for stmt in (m.exportacao.update().values(dados={}),m.exportacao.delete()):
            with self.assertRaises(IntegrityError),self.engine.begin() as db:
                db.execute(stmt)
        arquivo = next(self.dir.glob("arquivos/**/*.pdf"))
        arquivo.write_bytes(b"alterado")
        self.assertEqual(self.web.post("/versoes/1/baixar/pdf",json={}).status_code,422)
