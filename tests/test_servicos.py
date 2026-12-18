import os
import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from alembic import command
from alembic.config import Config
from docx import Document
from jcx import banco, documentos, nfse, rascunhos, servicos
from jcx.config import RAIZ
from tests import test_web
from tests.test_etapa2 import END, ESC


def xml(namespace=True, bruto="1500.00", descricao="Revisão &amp; pintura &lt;A&gt;\nPCRJ / E / CRE ( 0515020 ) E.M. Teste", prestador="123"):
    ns='xmlns="http://www.sped.fazenda.gov.br/nfse"' if namespace else ""
    return f"""<NFSe {ns}><infNFSe Id="NFS{prestador}"><nNFSe>001</nNFSe><dhProc>2026-01-20</dhProc>
    <valores><vBC>1200.00</vBC><vLiq>1425.00</vLiq><vTotalRet>75.00</vTotalRet></valores>
    <DPS><infDPS><dhEmi>2026-01-19</dhEmi><prest><CNPJ>{prestador}</CNPJ><xNome>Prestador TESTE</xNome></prest>
    <toma><CPF>00000000191</CPF><xNome>Cliente fictício</xNome><end><xLgr>Rua Teste</xLgr></end></toma>
    <serv><cServ><xDescServ>{descricao}</xDescServ></cServ></serv>
    <valores><vServPrest><vServ>{bruto}</vServ></vServPrest></valores></infDPS></DPS></infNFSe></NFSe>""".encode()


class Servico(unittest.TestCase):
    abrir=test_web.Web.abrir
    post=test_web.Web.post

    def setUp(self):
        test_web.Web.setUp(self)
        pasta=self.enterContext(TemporaryDirectory())
        self.modelo=self.path.parent/"JCX.docx"
        doc=Document()
        doc.add_heading("JCX TESTE")
        doc.add_paragraph("{{ nome }} {{ endereco }} {{ data }}")
        p=doc.add_table(rows=1,cols=1).cell(0,0).paragraphs[0]
        p.add_run("{{ descr")
        p.add_run("icao }}")
        doc.add_paragraph("R$ {{ valor }}")
        doc.save(self.modelo)
        self.enterContext(patch.dict(os.environ,JCX_EXPORTACOES=pasta,JCX_TEMPLATE_SERVICO=str(self.modelo)))

    def test_nacional(self):
        n=nfse.ler(xml())
        self.assertEqual(n,nfse.ler(xml(False)))
        self.assertEqual(n["valor"],150000)
        self.assertEqual(n["valores"]["vBC"],"1200.00")
        self.assertEqual(n["valores"]["vLiq"],"1425.00")
        self.assertEqual(n["designacao"],"0515020")
        self.assertEqual(n["emissao"],"")
        self.assertEqual(n["emissao_dps"],"2026-01-19")
        self.assertIn("& pintura <A>",n["descricao"])
        for valor in ("","1.001","0","-1","invalido"):
            self.assertIsNone(nfse.ler(xml(bruto=valor))["valor"])
        for texto in ("Livre","PCRJ/E/CRE (0000001) PCRJ/E/CRE (0000002)"):
            nota=nfse.ler(xml(descricao=texto))
            self.assertEqual(nota["designacao"],"")
            self.assertEqual(nota["descricao"],texto)

    def test_inseguros(self):
        for dados in (b"<",b"<NFe/>",b"<DPS/>",b"<!DOCTYPE NFSe>"+xml(),b"x"*4200000):
            with self.assertRaises(ValueError):
                nfse.ler(dados)

    def test_acervo(self):
        self.assertEqual(self.web.post("/nfse/previa",content=xml()).json()["valor"],150000)
        self.assertEqual(self.web.get("/nfse").json(),[])
        for p in ("123","123","456"):
            res=self.web.post("/nfse/importar?confirmar=true",content=xml(prestador=p))
            self.assertEqual(res.status_code,200,res.text)
        self.assertEqual(len(self.web.get("/nfse").json()),2)
        self.assertEqual(self.web.post("/nfse/importar?confirmar=true",content=xml(bruto="3")).status_code,422)
        id=self.post("/nfse/1/orcamento",confirmar=True)["id"]
        with self.engine.connect() as db:
            d=rascunhos.carregar(db,id)
            self.assertEqual(d["modalidade"],"PF")
            self.assertIsNone(d["escola_id"])
            self.assertEqual(servicos.ficha(db,d)["valor"],150000)

    def test_exportacao(self):
        mun=self.post("/cadastro/cliente",nome="Município",natureza="PJ",papel="MUNICIPIO",
                      documento="00000002000180",**END)["id"]
        escola=self.post("/cadastro/escola",municipio_id=mun,**dict(ESC,designacao="0515020"))["id"]
        res=self.web.post("/nfse/importar?confirmar=true",content=xml()).json()
        id=res["id"]
        with self.engine.connect() as db:
            d=rascunhos.carregar(db,id)
            self.assertEqual(d["escola_id"],escola)
        url=f"/orcamentos/{id}/"
        args=dict(versao=d["versao"],confirmar=True)
        args["assinatura"]=self.post(url+"revisao",**args)["assinatura"]
        txt=self.web.post(url+"txt",json=args).content
        self.assertIn("Cliente fictício",txt.decode())
        with patch.object(documentos,"converter_pdf",side_effect=ValueError("simulação")):
            v=self.post(url+"exportar",**args)
        self.assertFalse(v["pdf"])
        base=f'/versoes/{v["id"]}/'
        doc=self.web.post(base+"baixar/docx",json={}).content
        leitura=Document(BytesIO(doc))
        self.assertIn("pintura <A>",leitura.tables[0].cell(0,0).text)
        self.assertIn("15 dias",leitura.paragraphs[-1].text)
        self.post("/cadastro/escola",id=escola,nome="Nome posterior")
        self.assertEqual(self.web.post(url+"exportar",json=args).status_code,422)
        self.assertEqual(self.web.post(base+"baixar/txt",json={}).content,txt)
        with patch.object(documentos,"converter_pdf",return_value=b"%PDF-TESTE%%EOF"):
            self.post(base+"converter")
        with ZipFile(BytesIO(self.web.post("/lotes/1/zip",json={}).content)) as z:
            self.assertEqual(len(z.namelist()),2)
            self.assertIn(doc,[z.read(n) for n in z.namelist()])

    def test_manual(self):
        id=self.post("/novo",tipo="ORC_SERVICO")["id"]
        url=f"/documento/{id}/salvar"
        data=dict(nome="Teste",endereco="Rua",descricao="Linha 1\nLinha 2",valor="1.500,00")
        with self.engine.connect() as db:
            data["data"]=servicos.ficha(db,rascunhos.carregar(db,id))["data"]
        args=dict(versao=1,servico=data,adicionais="Observação")
        self.assertEqual(self.post(url,**args)["versao"],2)
        self.assertEqual(self.web.post(url,json=args).status_code,409)
        self.assertEqual(self.web.post(url,json=dict(versao=2,servico=dict(data,valor="1,001"))).status_code,422)
        self.abrir()
        self.assertIn("Linha 2",self.web.get(f"/?id={id}").text)
        novo=self.post(f"/documento/{id}/duplicar",versao=2)["id"]
        self.assertIn("Linha 2",self.web.get(f"/?id={novo}").text)

    def test_migracao(self):
        engine=banco.conectar(self.path.parent/"antigo.db")
        self.addCleanup(engine.dispose)
        cfg=Config(str(RAIZ/"alembic.ini"))
        with engine.begin() as db:
            cfg.attributes["connection"]=db
            command.upgrade(cfg,"0004")
            id=rascunhos.criar(db,"ORC_SERVICO",itens=[dict(descricao="Antigo",quantidade=2,unitario=servicos.dinheiro(123))])
        banco.migrar(engine)
        with engine.connect() as db:
            f=servicos.ficha(db,rascunhos.carregar(db,id))
            self.assertEqual((f["descricao"],f["valor"]),("Antigo",246))
