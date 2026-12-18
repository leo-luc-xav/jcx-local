from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from alembic import command
from alembic.config import Config
from docx import Document
from sqlalchemy import select

from jcx import cadastros, banco, documentos, exportacoes as exp, lotes, modelos as m, rascunhos as r
from jcx.config import RAIZ
from tests import test_exportacoes as anterior


class Lotes(unittest.TestCase):
    abrir = anterior.Exportar.abrir
    post = anterior.Exportar.post
    pedido = anterior.Exportar.pedido

    def setUp(self):
        anterior.Exportar.setUp(self)
        self.pdf = b"%PDF-1.7\nFicticio\n%%EOF"
        self.converter = self.enterContext(patch.object(documentos,"converter_pdf",return_value=self.pdf))

    def reservar(self, *modelos, versao=2):
        numero = self.post(self.url+"lotes",**self.pedido(versao),modelos=modelos)["id"]
        return f"/lotes/{numero}/"

    def zip(self, url, **dados):
        res = self.web.post(url+"zip",json=dados)
        self.assertEqual(res.status_code,200)
        z = ZipFile(BytesIO(res.content))
        self.addCleanup(z.close)
        self.assertIsNone(z.testzip())
        return {nome:z.read(nome) for nome in z.namelist()}

    def test_parcial_repeticao_e_conflito(self):
        pedido = self.pedido()
        url = self.reservar("classico")
        self.assertEqual(url,self.reservar("classico"))
        self.post(self.salvar,versao=2,itens=[dict(self.item,descricao="Versão seguinte")])
        self.assertEqual(self.web.post(self.url+"lotes",json=dict(pedido,modelos=["classico"])).status_code,409)
        self.assertEqual(self.web.post(url+"gerar/externo",json={}).status_code,422)
        self.converter.side_effect = ValueError("Falha simulada")
        self.assertFalse(self.post(url+"gerar/classico")["pdf"])
        self.assertEqual(self.web.post(url+"zip",json={}).status_code,422)
        doc, = self.zip(url,parcial=True).values()
        self.assertEqual(Document(BytesIO(doc)).tables[1].cell(1,1).text,"Item TESTE")
        self.converter.side_effect = None
        for _ in range(2):
            self.assertTrue(self.post(url+"gerar/classico")["pdf"])
        self.assertEqual(self.converter.call_count,2)
        self.assertEqual(len(self.zip(url)),2)
        self.assertEqual(len(self.zip(url,formato="pdf")),1)

    def test_historico_sem_recriar_modelo(self):
        url = self.reservar("classico")
        self.post(url+"gerar/classico")
        with self.engine.begin() as db:
            v = dict(db.execute(select(m.lote)).mappings().one())
            v.pop("id")
            v["modelos"] = "classico,antigo,ausente"
            numero = db.execute(m.lote.insert().values(**v)).inserted_primary_key[0]
            a = dict(db.execute(select(m.exportacao)).mappings().one())
            a.pop("id")
            a.update(assinatura=v["assinatura"]+"-antigo",pasta="legado",hash_pdf=None)
            original=self.modelo.read_bytes()
            exp.gravar(exp.caminho("legado","docx"),original)
            a["hash_docx"]=exp.resumo(original)
            id = db.execute(m.exportacao.insert().values(**a)).inserted_primary_key[0]
        base=f"/lotes/{numero}/"
        self.assertEqual(self.web.post(base+"gerar/ausente",json={}).status_code,422)
        self.assertIn("Histórico · antigo",self.web.get(f"/?id={self.id}").text)
        self.assertEqual(self.web.post(f"/versoes/{id}/baixar/docx",json={}).content,original)
        self.post(base+"gerar/antigo")
        self.converter.assert_called_with(original)
        pacote=self.zip(base,parcial=True)
        self.assertEqual(len(pacote),4)
        self.assertIn(original,pacote.values())

    def test_selecao_e_versoes(self):
        for selecao in [None, [], "externo", ["antigo"], ["../fora"], [False]]:
            args = dict(self.pedido(),modelos=selecao)
            self.assertEqual(self.web.post(self.url+"lotes",json=args).status_code,422)
        url = self.reservar("classico")
        self.post(url+"gerar/classico")
        antigo = self.zip(url)
        self.assertEqual(len(antigo),2)
        self.assertTrue(all(x.endswith((".pdf",".docx")) and "-v2-" in x for x in antigo))
        self.post(self.salvar,versao=2,adicionais="Nova revisão")
        novo = self.reservar("classico",versao=3)
        self.post(novo+"gerar/classico")
        self.assertTrue(all("-v3-" in x for x in self.zip(novo)))
        self.assertEqual(self.zip(url),antigo)
        self.assertEqual(self.converter.call_count,2)
        with self.engine.connect() as db:
            tipos = [x["tipo"] for x in r.historico(db,self.id)]
            self.assertEqual(tipos.count("download_zip"),3)
            self.assertEqual(tipos.count("geracao_docx"),2)

    def test_anexos(self):
        url = self.reservar("classico")
        self.post(url+"gerar/classico")
        for nome,conteudo in [("../x.pdf",self.pdf),("x.xml",self.pdf),("x.docx",self.pdf),
                              ("x.pdf",b"invalido"),("x.pdf",b"x"*4200000)]:
            res = self.web.post(url+"anexos",params={"nome":nome},content=conteudo)
            self.assertIn(res.status_code,(422,413))
        for nome,conteudo in [("Original.pdf",self.pdf),("Documento.docx",self.modelo.read_bytes())]:
            res = self.web.post(url+"anexos",params={"nome":nome},content=conteudo)
            self.assertEqual(res.status_code,200)
        self.assertEqual(len(self.zip(url)),2)
        pacote = self.zip(url,anexos=[2])
        self.assertEqual(len(pacote),3)
        self.assertEqual(pacote["Anexos externos/2-Documento.docx"],self.modelo.read_bytes())
        self.post(self.salvar,versao=2,adicionais="Outra revisão")
        outro = self.reservar("classico",versao=3)
        self.post(outro+"gerar/classico")
        self.assertEqual(self.web.post(outro+"zip",json={"anexos":[1],"parcial":True}).status_code,422)

    def test_migracao_0002(self):
        engine = banco.conectar(self.dir/"anterior.db")
        self.addCleanup(engine.dispose)
        cfg = Config(str(RAIZ/"alembic.ini"))
        with engine.begin() as db:
            cfg.attributes["connection"] = db
            command.upgrade(cfg,"0002")
            id = r.criar(db,"ORC_VENDA")
            dados = dict(orcamento=id,versao=1,data="2026-12-17",nome="Teste")
            exp.gravar(exp.caminho("antiga","docx"),self.modelo.read_bytes())
            db.execute(m.exportacao.insert().values(orcamento_id=id,versao=1,assinatura="teste",
                pasta="antiga",criada_em=cadastros.agora(),dados=dados,hash_docx=exp.resumo(self.modelo.read_bytes())))
        banco.migrar(engine)
        with engine.connect() as db:
            lote, = lotes.historico(db,id)
            self.assertEqual(exp.ler(lote["linhas"]["classico"],"docx"),self.modelo.read_bytes())
            self.assertEqual(db.scalar(select(m.lote.c.dados)),dados)

    def test_csv_revisao_e_historico(self):
        import csv
        from io import StringIO
        self.avulso["nome"]='Escola "Teste"; São José'
        pedido = self.pedido()
        res = self.web.post(self.url+"csv",json=pedido)
        self.assertEqual(res.status_code,200)
        self.assertIn("text/csv",res.headers["content-type"])
        linhas = list(csv.reader(StringIO(res.content.decode("utf-8-sig")),delimiter=";"))
        self.assertEqual(linhas[1][2:4],[self.avulso["nome"],self.avulso["endereco"]])
        self.assertEqual(linhas[1][5:9],["30,75","1",self.item["codigo"],self.item["descricao"]])
        self.assertEqual(linhas[1][-3:],["3","10,25","30,75"])
        self.converter.assert_not_called()
        id = self.post(self.url+"exportar",**pedido)["id"]
        self.post(self.salvar,versao=2,itens=[])
        self.assertEqual(self.web.post(self.url+"csv",json=pedido).status_code,409)
        self.assertEqual(self.web.post(f"/versoes/{id}/baixar/csv",json={}).content,res.content)

    def test_csv_formulas_e_ordem(self):
        self.post(self.salvar,versao=2,itens=[dict(self.item,descricao="=1+1"),self.item])
        res=self.web.post(self.url+"csv",json=self.pedido(3))
        self.assertEqual(res.status_code,200)
        linhas=res.content.decode("utf-8-sig").splitlines()
        self.assertIn(";61,50;1;0000000000001;'=1+1;",linhas[1])
        self.assertIn(";61,50;2;0000000000001;Item TESTE;",linhas[2])
