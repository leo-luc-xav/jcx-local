from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from alembic.config import Config
from alembic import command
from sqlalchemy import select, func

from jcx import modelos as m, orcamentos as o, rascunhos as r
from jcx.banco import conectar, migrar
from jcx.config import RAIZ


def xml(n):
    return (RAIZ / f"amostras/teste-{n}.xml").read_bytes()


class Orcamento(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.engine = conectar(Path(pasta.name)/"orc.db")
        self.addCleanup(self.engine.dispose)

    def test_migracao(self):
        cfg = Config(str(RAIZ/"alembic.ini"))
        with self.engine.begin() as db:
            cfg.attributes["connection"] = db
            command.upgrade(cfg, "0001")
            id = r.criar(db, "ORC_VENDA", adicionais="Preservar")
        migrar(self.engine)
        with self.engine.begin() as db:
            self.assertEqual(r.carregar(db, id)["adicionais"], "Preservar")
            self.assertFalse(o.vinculo(db, id))

    def test_amostras(self):
        migrar(self.engine)
        with self.engine.begin() as db:
            for num, n, qtd, total in ((87,9,73,246664),(88,1,1,199895)):
                origem = o.resumo_xml(xml(num))
                ref = o.guardar(db, origem)
                self.assertEqual(o.guardar(db, origem), ref)
                self.assertEqual(origem["designacao"], str(num).zfill(7))
                id = o.criar_da_nota(db, ref)
                itens = r._itens(db, id)
                self.assertEqual(len(itens), n)
                self.assertEqual(sum(x["quantidade"] for x in itens), qtd)
                self.assertEqual(sum(x["total"] for x in itens), total)
                self.assertEqual(itens[0]["codigo"], "0000000000001")
                self.assertEqual(itens[0]["ncm"], "01234567")
                self.assertIsNone(r.carregar(db,id)["cliente_id"])
                with self.assertRaises(ValueError):
                    o.converter(db,r.carregar(db,id))
            self.assertEqual(db.scalar(select(func.count()).select_from(m.nota_local)), 2)

    def test_conversao(self):
        migrar(self.engine)
        with self.engine.begin() as db:
            id = r.criar(db,"ORC_VENDA",itens=[dict(descricao="Papel")])
            d = r.carregar(db,id)
            venda = o.converter(db,d)
            self.assertEqual(o.converter(db,d),venda)
            r.salvar(db, venda, itens=[])
            self.assertEqual(len(r.carregar(db,id)["itens"]),1)
            self.assertEqual(o.vinculo(db,id)["venda_id"],venda)

    def test_xml(self):
        for conteudo in (b'<!DOCTYPE NFe><NFe/>',b'<NFSe/>',b'x'*4200000):
            with self.assertRaises(ValueError):
                o.resumo_xml(conteudo)

    def test_fracao_e_frete(self):
        migrar(self.engine)
        conteudo = xml(88).replace(b"1998.9500",b"1998.9510").replace(
            b"<vNF>1998.95",b"<vFrete>5.00</vFrete><vNF>2003.95")
        nota = o.resumo_xml(conteudo)
        self.assertIn("vFrete",str(nota["avisos"]))
        self.assertIn("fração de centavo",str(nota["avisos"]))
        self.assertEqual(nota["itens"][0]["subtotal"],"1998.95")
        with self.engine.begin() as db:
            id = o.criar_da_nota(db,o.guardar(db,nota))
            d = r.carregar(db,id)
            self.assertIsNone(d["itens"][0]["unitario"])
            with self.assertRaises(ValueError):
                o.preparar(db,d)
            d["itens"][0]["unitario"] = o.dinheiro(199895)
            r.salvar(db,id,itens=d["itens"])
            dados = o.preparar(db,r.carregar(db,id))
            self.assertIn("difere",str(dados["avisos"]))
            self.assertEqual(dados["origem"]["total"],"2003.95")

    def test_correspondencia(self):
        from tests.test_etapa2 import END, ESC
        migrar(self.engine)
        origem = xml(88).replace(b"<CNPJ>00000000000088",b"<CNPJ>00000001000136")
        with self.engine.begin() as db:
            mun = o.c.salvar_cliente(db, natureza="PJ", papel="MUNICIPIO", nome="Local",
                                    documento="00000001000136",**END)
            ref = o.guardar(db,o.resumo_xml(origem))
            id = o.criar_da_nota(db,ref)
            self.assertEqual(o.preparar(db,r.carregar(db,id))["endereco"],"Rua Escolar, 88")
            esc = o.c.salvar_escola(db,municipio_id=mun,**dict(ESC,designacao="0000088"))
            id = o.criar_da_nota(db,ref)
            d = r.carregar(db,id)
            self.assertEqual((d["escola_id"],d["cliente_id"],d["modalidade"]),(esc,mun,"DIRETA"))
            self.assertIn("diferença",str(o.revisar(db,ref)[-1]))
            self.assertEqual(o.preparar(db,d)["nome"],ESC["nome"])
