from decimal import Decimal
from io import BytesIO
import unittest
from zipfile import ZipFile

from jcx.importacao import ler, preco, revisar, FORMULA

CSV = "NCM;Produto;Qtd;Preço;Total;Extra\n00112233;Papel;2;R$ 1.998,95;3997,90;x\n;Total;;;3997,90;"


def planilha(conteudo, extra=""):
    f = BytesIO()
    with ZipFile(f, "w") as z:
        z.writestr("xl/workbook.xml", '<w xmlns:r="uri"><sheet name="A" r:id="a"/><sheet name="B" r:id="b"/></w>')
        z.writestr("xl/_rels/workbook.xml.rels", '<r><n Id="a" Target="worksheets/a.xml"/><n Id="b" Target="/xl/worksheets/b.xml"/></r>')
        z.writestr("xl/worksheets/a.xml", "<a><row><c r='A1'><f>X</f></c></row></a>")
        z.writestr("xl/worksheets/b.xml", conteudo)
        if extra:
            z.writestr("extra", extra)
    return f.getvalue()


class Importacao(unittest.TestCase):
    def test_precos(self):
        for s in ("R$ 1.998,95", "1.998,95", "1998.95"):
            self.assertEqual(preco(s), Decimal("1998.95"))
        for s in ("1.998", "0,001", "1e10", "-1"):
            with self.assertRaises(ValueError):
                preco(s)

    def test_csv(self):
        for texto in (CSV, "\ufeff"+CSV, CSV.replace(";", "\t"),
                      CSV.replace("R$ 1.998,95", "1998.95").replace("3997,90", "3997.90").replace(";", ",")):
            dados = ler(texto.encode(), "csv")
            itens, erros, ignorados = revisar(dados)
            self.assertEqual((itens[0]["ncm"], erros, ignorados), ("00112233", [], [3]))

    def test_incompletos(self):
        for s in (CSV.replace("00112233", "112233"), CSV.replace("3997,90", "5"),
                  CSV.replace("Papel", ""), CSV.replace(";2;", ";2.5;")):
            self.assertIn("Linha 2", revisar(ler(s.encode(), "csv"))[1][0])

    def test_xlsx(self):
        arq = planilha("""<a><row r="8"><c r="A8" t="inlineStr"><is><t>Teste</t></is></c>
            <c r="B8"><v>2</v></c><c r="C8"><f>X</f><v>0.10</v></c>
            <c r="D8" t="inlineStr"><is><t>00112233</t></is></c></row></a>""")
        self.assertEqual(ler(arq, "xlsx")["linhas"][0][1], [FORMULA])
        t = ler(arq, "xlsx", "B")
        self.assertEqual(t["abas"], ["A", "B"])
        self.assertEqual(t["linhas"][0][0], 8)
        t["mapa"] = dict(descricao=0, quantidade=1, unitario=2, ncm=3)
        self.assertEqual(revisar(t)[0][0]["unitario"], Decimal("0.10"))

    def test_limites(self):
        for arq in (b"zip", planilha("<!DOCTYPE x><x/>"), planilha("<x/>", "x"*17000000)):
            with self.assertRaises(ValueError):
                ler(arq, "xlsx", "B")
        with self.assertRaises(ValueError):
            ler(b"x\n"*1002, "csv")
