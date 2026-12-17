import unittest
from decimal import Decimal, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from jcx import modelos as m, rascunhos as r
from jcx.banco import conectar, migrar
from jcx.cadastros import (buscar_clientes, buscar_escolas, consultar, salvar_cliente,
                           salvar_empresa, salvar_escola)
from jcx.validacoes import documento
from jcx.vendas import destinatario, informacoes_escola

END = dict(logradouro="Rua Fiscal", numero="01", bairro="Centro", municipio="Cidade",
           uf="RJ", cep="00000001", ibge="0000001")
ESC = dict(END, logradouro="Praca Jaguare", numero="53", bairro="Oswaldo Cruz",
           nome="EM Waldemar Falcao", designacao="0515020", cre="5ª CRE", cep=None)
ITEM = dict(codigo="001", descricao="Papel", unidade="UN", ncm="00112233",
            quantidade=3, unitario=Decimal("0.10"))


class Etapa2(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.path = Path(pasta.name) / "teste.sqlite"
        self.engine = conectar(self.path)
        self.addCleanup(self.engine.dispose)
        migrar(self.engine)
        with self.engine.begin() as db:
            self.mun = salvar_cliente(db, natureza="PJ", nome="Município", papel="MUNICIPIO",
                                      documento="00.000.001/0001-36", **END)
            self.cec = salvar_cliente(db, natureza="PJ", nome="Conselho", papel="CEC",
                                      documento="00000002000180", **dict(END, logradouro="Rua CEC"))
            self.pf = salvar_cliente(db, natureza="PF", nome="José", documento="012.345.678-90", **END)
            self.esc = salvar_escola(db, municipio_id=self.mun, cec_id=self.cec, **ESC)

    def empresa(self, db):
        return salvar_empresa(db, razao_social="Exemplo", cnpj="00000003000125",
                              crt="1", serie="001", ie="002", im="003", **END)

    def test_migracao(self):
        migrar(self.engine)
        self.assertEqual(set(inspect(self.engine).get_table_names()),
                         set(m.metadata.tables) | {"alembic_version"})
        with self.engine.connect() as a, self.engine.connect() as b:
            for db in (a, b):
                self.assertEqual(db.exec_driver_sql("PRAGMA foreign_keys").scalar(), 1)
                self.assertFalse(db.exec_driver_sql("PRAGMA foreign_key_check").all())

    def test_empresa(self):
        with self.engine.begin() as db:
            e = consultar(db, m.empresa, self.empresa(db))
            self.assertEqual((e["porte"], e["regime"], e["serie"]), ("ME", "Simples Nacional", "001"))
            with self.assertRaises(ValueError):
                salvar_empresa(db, e["id"], configuracoes={"senha": "x"})

    def test_pf(self):
        with self.engine.begin() as db:
            self.assertEqual(buscar_clientes(db, "jose")[0]["documento"], "01234567890")
            salvar_cliente(db, self.pf, nome="Maria")
            self.assertEqual(buscar_clientes(db, "012.345")[0]["nome"], "Maria")

    def test_pj(self):
        with self.engine.begin() as db:
            pj = consultar(db, m.cliente, self.mun)
            self.assertEqual((pj["natureza"], pj["papel"], pj["documento"]),
                             ("PJ", "MUNICIPIO", "00000001000136"))
            self.assertEqual(documento("12.abc.345/01de-35", "PJ"), "12ABC34501DE35")

    def test_documentos(self):
        for n, valor in (("PF", "11111111111"), ("PF", "01234567891"), ("PF", "0123456789A"),
                         ("PJ", "00000001000135"), ("PJ", "12ABC34501DE36"), ("PF", 123)):
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "inválid"):
                documento(valor, n)
        with self.assertRaisesRegex(ValueError, "ausente"):
            documento(None, "PF")

    def test_duplicidade(self):
        for natureza, numero in (("PF", "01234567890"), ("PJ", "00000001000136")):
            with self.assertRaises(IntegrityError), self.engine.begin() as db:
                salvar_cliente(db, natureza=natureza, nome="Outro", documento=numero, **END)

    def test_escola(self):
        with self.engine.begin() as db:
            e = consultar(db, m.escola, self.esc)
            self.assertIsNone(e["cep"])
            self.assertEqual(e["designacao"], "0515020")
            for valor in (515020, "515020", "051502X", "０515020"):
                with self.assertRaises(ValueError):
                    salvar_escola(db, self.esc, designacao=valor)

    def test_designacao_unica(self):
        with self.assertRaises(IntegrityError), self.engine.begin() as db:
            salvar_escola(db, municipio_id=self.mun, **ESC)

    def test_municipio_varias_escolas_sem_cec(self):
        with self.engine.begin() as db:
            segunda = salvar_escola(db, municipio_id=self.mun, **dict(ESC, designacao="0000002"))
            self.assertEqual(len(buscar_escolas(db)), 2)
            self.assertEqual(destinatario(db, escola_id=segunda)["id"], self.mun)
            with self.assertRaisesRegex(ValueError, "sem CEC"):
                destinatario(db, "CEC", segunda)

    def test_cec_unico(self):
        with self.assertRaises(IntegrityError), self.engine.begin() as db:
            salvar_escola(db, municipio_id=self.mun, cec_id=self.cec, **dict(ESC, designacao="0000002"))

    def test_papeis(self):
        with self.engine.begin() as db:
            for campo, id in (("cec_id", self.pf), ("municipio_id", self.cec)):
                with self.assertRaises(ValueError):
                    salvar_escola(db, self.esc, **{campo: id})
            with self.assertRaises(ValueError):
                destinatario(db, "PF", cliente_id=self.mun)

    def test_pesquisa(self):
        with self.engine.begin() as db:
            salvar_escola(db, self.esc, nome="Colégio Árvore")
            for termo in ("legio ar", "05150", "00.000.002/0001-80", "CRUZ", "5ª cre"):
                self.assertEqual([e["id"] for e in buscar_escolas(db, termo)], [self.esc])
            self.assertFalse(buscar_escolas(db, "%"))

    def test_enderecos(self):
        with self.engine.begin() as db:
            for modo, rua in (("MUNICIPAL", "Rua Fiscal"), ("CEC", "Rua CEC")):
                self.assertEqual(destinatario(db, modo, self.esc)["logradouro"], rua)
            self.assertEqual(consultar(db, m.escola, self.esc)["logradouro"], "Praca Jaguare")

    def test_trocas(self):
        with self.engine.begin() as db:
            id = r.criar(db, escola_id=self.esc, adicionais="Livre")
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.mun)
            r.salvar(db, id, modalidade="CEC")
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.cec)
            r.salvar(db, id, modalidade="PF", cliente_id=self.pf)
            d = r.carregar(db, id)
            self.assertEqual((d["cliente_id"], d["escola_id"], r.adicionais(db, id)),
                             (self.pf, None, "Livre"))
            r.salvar(db, id, escola_manual="Escola Manual")
            self.assertEqual(r.adicionais(db, id), "Escola Manual. Livre")
            r.salvar(db, id, modalidade="MUNICIPAL")
            self.assertIsNone(r.carregar(db, id)["cliente_id"])
            self.assertEqual(r.adicionais(db, id), "Livre")

    def test_texto(self):
        base = "PCRJ/E/CRE (0515020) EM Waldemar Falcao. Praca Jaguare, 53 - Oswaldo Cruz"
        self.assertEqual(informacoes_escola(ESC), base)
        self.assertEqual(informacoes_escola(ESC, base + ". Mais\ntexto"), base + ". Mais texto")
        self.assertEqual(informacoes_escola(None, "Livre"), "Livre")

    def test_incompletos(self):
        with self.engine.begin() as db:
            for tipo in r.TIPOS:
                id = r.criar(db, tipo)
                self.assertFalse(r.carregar(db, id)["itens"])
                r.salvar(db, id, itens=[{"descricao": "Parcial"}])
                self.assertIsNone(r.carregar(db, id)["itens"][0]["total"])

    def test_orcamento_direto(self):
        with self.engine.begin() as db:
            id = r.criar(db, "ORC_SERVICO", modalidade="DIRETA", cliente_id=self.cec)
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.cec)

    def test_reiniciar_auditoria(self):
        with self.engine.begin() as db:
            id = r.criar(db, escola_id=self.esc)
            r.salvar(db, id, modalidade="CEC", autor="operador", itens=[ITEM])
        self.engine.dispose()
        outro = conectar(self.path)
        self.addCleanup(outro.dispose)
        with outro.connect() as db:
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.cec)
            eventos = r.historico(db, id)
            self.assertEqual([e["tipo"] for e in eventos],
                             ["criacao", "destinatario", "escola", "modalidade", "destinatario", "valores"])
            evento = eventos[-2]
            self.assertEqual((evento["antes"], evento["depois"], evento["autor"]),
                             ({"cliente_id": self.mun}, {"cliente_id": self.cec}, "operador"))
            self.assertEqual(eventos[-1]["depois"]["itens"][0]["total"], 30)

    def test_copia(self):
        with self.engine.begin() as db:
            id = r.criar(db, itens=[ITEM])
            novo = r.duplicar(db, id)
            self.assertEqual(r.historico(db, novo)[-1]["tipo"], "duplicacao")
            r.salvar(db, novo, itens=[])
            self.assertTrue(r.carregar(db, id)["itens"])
            self.assertFalse(r.carregar(db, novo)["itens"])

    def test_50_repetidos(self):
        with self.engine.begin() as db:
            id = r.criar(db, itens=[dict(ITEM, quantidade=i) for i in range(1, 51)])
        with self.engine.connect() as db:
            linhas = r.carregar(db, id)["itens"]
            self.assertEqual([(l["posicao"], l["quantidade"], l["codigo"]) for l in linhas],
                             [(i, i, "001") for i in range(1, 51)])

    def test_precisao(self):
        with self.engine.begin() as db, localcontext() as ctx:
            ctx.prec = 2
            id = r.criar(db, itens=[ITEM, dict(ITEM, unitario=Decimal("12345678901234.56"))])
            a, b = r.carregar(db, id)["itens"]
            self.assertEqual(a["total"], Decimal("0.30"))
            self.assertEqual(b["total"], Decimal("37037036703703.68"))
            self.assertEqual(db.scalar(select(m.item.c.unitario).where(m.item.c.id == a["id"])), 10)

    def test_invalidos(self):
        with self.engine.begin() as db:
            id = r.criar(db)
            for campo, valores in (("quantidade", [False, 0, -1, 1.5, "2"]),
                                   ("unitario", [0.1, Decimal("-1"), Decimal("NaN"), Decimal("0.001"),
                                                 Decimal("1.000000000000000000000000000001"), Decimal("4E16")])):
                for v in valores:
                    with self.subTest(v=v), self.assertRaises(ValueError):
                        r.salvar(db, id, itens=[dict(ITEM, **{campo: v})])

    def test_sem_redundancia(self):
        with self.engine.begin() as db:
            id = r.criar(db, itens=[ITEM], adicionais="<xml>privado</xml>")
            eventos = r.historico(db, id)
            d = r.carregar(db, id)
            r.salvar(db, id, itens=d["itens"], adicionais=d["adicionais"])
            self.assertEqual(r.historico(db, id), eventos)
            self.assertNotIn("privado", str(eventos))
            with self.assertRaises(ValueError):
                r.salvar(db, id, versao=1, itens=[])

    def test_imutavel(self):
        with self.engine.begin() as db:
            r.criar(db)
        for stmt in (m.evento.delete(), m.evento.update().values(tipo="x")):
            with self.assertRaises(IntegrityError), self.engine.begin() as db:
                db.execute(stmt)

    def test_rollback(self):
        with self.engine.begin() as db:
            id = r.criar(db)
        with self.assertRaises(IntegrityError), self.engine.begin() as db:
            r.salvar(db, id, escola_id=self.esc, itens=[ITEM])
            db.execute(m.cliente.delete().where(m.cliente.c.id == self.mun))
        with self.engine.connect() as db:
            self.assertEqual(len(r.historico(db, id)), 1)
            self.assertFalse(r.carregar(db, id)["itens"])
            self.assertIsNone(r.carregar(db, id)["escola_id"])

    def test_inativar(self):
        with self.engine.begin() as db:
            id = r.criar(db, escola_id=self.esc)
            salvar_cliente(db, self.mun, ativo=False)
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.mun)
            with self.assertRaises(ValueError):
                destinatario(db, escola_id=self.esc)
            self.assertTrue(r.historico(db, id))

    def test_snapshot(self):
        with self.engine.begin() as db:
            empresa = self.empresa(db)
            id = r.criar(db, escola_id=self.esc, itens=[ITEM])
            r.preservar(db, id, empresa)
            salvar_cliente(db, self.mun, nome="Novo")
            salvar_escola(db, self.esc, nome="Outra")
            salvar_empresa(db, empresa, razao_social="Mudou")
            s = r.recuperar_snapshot(db, id)
            self.assertEqual((s["cliente"]["nome"], s["escola"]["nome"], s["empresa"]["razao_social"]),
                             ("Município", ESC["nome"], "Exemplo"))
            self.assertEqual(s["itens"][0]["total"], 30)
            self.assertIn(ESC["nome"], r.adicionais(db, id))
            self.assertEqual(r.historico(db, id)[-1]["tipo"], "arquivamento")
            with self.assertRaises(ValueError):
                r.salvar(db, id, itens=[])
            with self.assertRaises(IntegrityError):
                db.execute(m.snapshot.delete())

    def test_vinculo_alterado(self):
        with self.engine.begin() as db:
            id = r.criar(db, escola_id=self.esc, modalidade="CEC")
            salvar_escola(db, self.esc, cec_id=None)
            salvar_cliente(db, self.cec, ativo=False)
            with self.assertRaisesRegex(ValueError, "sem CEC"):
                r.salvar(db, id, itens=[ITEM])
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.cec)
            r.salvar(db, id, modalidade="MUNICIPAL")
            self.assertEqual(r.carregar(db, id)["cliente_id"], self.mun)

    def test_reconfirmar_municipio(self):
        with self.engine.begin() as db:
            id = r.criar(db, escola_id=self.esc)
            outro = salvar_cliente(db, natureza="PJ", nome="Outro", papel="MUNICIPIO",
                                   documento="12ABC34501DE35", **END)
            salvar_escola(db, self.esc, municipio_id=outro)
            with self.assertRaisesRegex(ValueError, "Vínculo"):
                r.salvar(db, id, adicionais="Teste")
            r.salvar(db, id, escola_id=self.esc)
            self.assertEqual(r.carregar(db, id)["cliente_id"], outro)

    def test_escola_manual_na_copia(self):
        with self.engine.begin() as db:
            id = r.criar(db, modalidade="PF", cliente_id=self.pf, escola_id=self.esc,
                         escola_manual="Texto escolar", adicionais="Mensagem")
            novo = r.duplicar(db, id)
            r.salvar(db, novo, escola_id=None)
            self.assertEqual(r.adicionais(db, novo), "Mensagem")
            self.assertEqual(r.adicionais(db, id), "Texto escolar. Mensagem")

    def test_falha_na_auditoria(self):
        with self.engine.begin() as db:
            id = r.criar(db, itens=[ITEM])
            db.exec_driver_sql("""CREATE TRIGGER falha BEFORE INSERT ON evento
                                BEGIN SELECT RAISE(ABORT, 'Falha simulada'); END""")
        with self.assertRaises(IntegrityError), self.engine.begin() as db:
            r.salvar(db, id, itens=[])
        with self.engine.connect() as db:
            self.assertEqual(len(r.carregar(db, id)["itens"]), 1)
            self.assertEqual(r.carregar(db, id)["versao"], 2)

    def test_edicao_incremental(self):
        with self.engine.begin() as db:
            id = r.criar(db, itens=[ITEM, dict(ITEM, descricao="Caneta")])
            linhas = r.carregar(db, id)["itens"]
            linhas[1]["quantidade"] = 7
            r.salvar(db, id, itens=linhas[::-1])
            r.salvar(db, id, adicionais="Outra edição")
            a, b = r.carregar(db, id)["itens"]
            self.assertEqual((a["descricao"], b["descricao"]), ("Caneta", "Papel"))
            self.assertEqual(a["total"], Decimal("0.70"))
            evento = r.historico(db, id)[-2]
            self.assertEqual(evento["antes"]["itens"][0]["total"], 30)
            self.assertEqual(evento["depois"]["itens"][0]["total"], 70)
