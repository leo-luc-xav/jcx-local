import os
from unittest import TestCase
from unittest.mock import patch
from decimal import Decimal

from jcx import acervo,backup,cadastros as c,historico as h,rascunhos as r,modelos as m
from tests import test_web
from tests.test_etapa2 import END, ESC, ITEM
from tests.test_orcamentos import xml
from tests.test_servicos import xml as servico


class Historico(TestCase):
    abrir=test_web.Web.abrir
    post=test_web.Web.post

    def setUp(self):
        test_web.Web.setUp(self)
        self.enterContext(patch.dict(os.environ,JCX_BANCO=str(self.path),JCX_BACKUPS=str(self.path.parent/"b"),
                                    JCX_EXPORTACOES=str(self.path.parent/"saida"),JCX_ORIGINAIS=str(self.path.parent/"xml")))
        with self.engine.begin() as db:
            self.mun=c.salvar_cliente(db,nome="Cidade",natureza="PJ",papel="MUNICIPIO",documento="00000001000136",**END)
            self.cec=c.salvar_cliente(db,nome="Conselho",natureza="PJ",papel="CEC",documento="00000002000180",**END)
            self.pf=c.salvar_cliente(db,nome="José",natureza="PF",documento="01234567890",**END)
            self.a=c.salvar_escola(db,municipio_id=self.mun,cec_id=self.cec,**dict(ESC,designacao="0000087",nome="Árvore"))
            self.b=c.salvar_escola(db,municipio_id=self.mun,**dict(ESC,designacao="0000088"))

    def enviar(self,b,opcoes="?confirmar=true&preservar=true"):
        return self.web.post("/acervo/xml"+opcoes,content=b)

    def test_origem(self):
        b=xml(87)
        self.assertEqual(self.enviar(b,"").json()["estado"],"Novo")
        self.assertEqual(self.web.get("/notas").json(),[])
        self.assertEqual(self.enviar(b,"?confirmar=true").json()["id"],1)
        self.assertEqual(backup.conferir()[0]["sem_original"],1)
        self.assertEqual(self.enviar(b).json()["estado"],"Original preservado")
        self.assertEqual(self.enviar(b).json()["id"],1)
        self.assertEqual(len(self.web.get("/notas").json()),1)
        self.assertEqual(self.web.post("/acervo/venda/1/baixar",json={}).content,b)
        self.assertEqual(self.enviar(xml(88),"?confirmar=true&tipo=venda&id=1&preservar=true").status_code,422)
        self.assertEqual(self.enviar(b"<").status_code,422)
        self.assertEqual(self.enviar(servico()).status_code,200)
        self.assertEqual(self.enviar(servico(bruto="999")).status_code,422)
        self.assertEqual(self.enviar(servico(prestador="456")).status_code,200)
        self.assertEqual(self.web.post("/acervo/servico/1/baixar",json={}).content,servico())

    def test_falha(self):
        with patch("jcx.acervo.exp.gravar",side_effect=OSError("disco")):
            self.assertEqual(self.enviar(xml(87)).status_code,503)
        self.assertEqual(self.web.get("/notas").json(),[])
        self.enviar(xml(87))
        p=next(backup.originais().glob("*.xml"))
        p.write_bytes(b"alterado")
        (p.parent/"extra.xml").write_bytes(b"teste")
        rel,_=backup.conferir()
        self.assertEqual(len(rel["orfaos"]),1)
        self.assertIn("Alterado",rel["erros"][0])
        self.assertEqual(self.web.post("/acervo/venda/1/baixar",json={}).status_code,422)
        with self.assertRaises(ValueError):
            backup.criar()
        p.rename(p.parent/"fora")
        self.assertIn("Ausente",backup.conferir()[0]["erros"][0])

    def test_totais(self):
        self.enviar(xml(87).replace(b"2026-01-01",b"2025-12-31"))
        self.enviar(xml(88))
        self.enviar(servico())
        for _ in range(2):
            self.post("/notas/1/orcamento",confirmar=True)
        self.post("/acervo/venda/1/resolver",cliente_id=self.cec,escola_id=self.a,modalidade="CEC")
        self.post("/acervo/venda/2/resolver",cliente_id=self.mun,escola_id=self.b,modalidade="MUNICIPAL")
        with self.engine.begin() as db:
            r.criar(db,"NFE",modalidade="PF",cliente_id=self.pf)
            dados=h.pesquisar(db,{})
            self.assertEqual(sum(dados["totais"].values()),246664+199895+150000)
            self.assertEqual(sum(h.pesquisar(db,dict(q="arvore"))["totais"].values()),246664)
            self.assertEqual(sum(h.pesquisar(db,dict(inicio="2026-01-01",tipo="venda"))["totais"].values()),199895)
            self.assertEqual(h.pesquisar(db,dict(livre="1",modalidade="PF",cliente_id=str(self.pf)))["quantidade"],1)
            self.assertEqual(sum(h.pesquisar(db,dict(q="0000087",modalidade="CEC"))["totais"].values()),246664)
        for situacao in ("Cancelada","Substituída"):
            self.post("/acervo/venda/1/resolver",situacao=situacao,evidencia="Teste")
            with self.engine.connect() as db:
                self.assertEqual(sum(h.pesquisar(db,dict(tipo="venda"))["totais"].values()),199895)

    def test_alerta(self):
        linhas=[ITEM,ITEM,dict(ITEM,descricao="Lápis",unitario=Decimal("2.00"))]
        with self.engine.begin() as db:
            r.criar(db,escola_id=self.a,itens=linhas)
            id=r.criar(db,escola_id=self.a,itens=linhas[::-1])
            r.criar(db,escola_id=self.b,itens=linhas)
            r.criar(db,escola_id=self.a,itens=linhas[1:])
        url=f"/conferir/{id}"
        res=self.web.get(url).json()
        self.assertEqual(len(res["similares"]),1)
        self.post(f"/distinta/{id}",confirmar=True,versao=res["versao"],alerta=res["alerta"])
        self.assertFalse(self.web.get(url).json()["alerta"])
        with self.engine.begin() as db:
            r.salvar(db,id,adicionais="Outra revisão")
        self.assertTrue(self.web.get(url).json()["alerta"])

    def test_chave_forte(self):
        prefixo="33"+"2612"+"00000001000136"+"55"+"001"+"000000087"+"1"+"00000001"
        soma=sum(int(v)*(2+i%8) for i,v in enumerate(reversed(prefixo)))
        chave=prefixo+str((11-soma%11)%11%10)
        b=xml(87).replace(b"0"*42+b"87",chave.encode())
        self.assertFalse(self.enviar(b).json()["fraca"])
        self.assertEqual(self.enviar(b.replace(b"CEC FICTICIO",b"OUTRO")).status_code,422)
        self.assertEqual(len(self.web.get("/notas").json()),1)

    def test_virada_brasilia(self):
        dados = xml(87).replace(b"12:00:00-03:00", b"01:00:00+00:00")
        self.assertEqual(acervo.ler(dados)[1]["data"], "2025-12-31")
