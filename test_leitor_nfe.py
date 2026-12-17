import unittest
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from leitor_nfe import ler_nfe, moeda

AMOSTRAS = Path(__file__).parent / "amostras"
TEXTO = "  PCRJ/E/CRE (0102030) E.M. Dr. Sol. Av. Azul, 9B  "
XML = f"""<NFe><infNFe>
<ide><nNF>003</nNF><serie>02</serie><dEmi>2025-02-14</dEmi></ide>
<dest><xNome>Pessoa Teste</xNome><CPF>00000000001</CPF>
<enderDest><xLgr>Rua A</xLgr><nro>05</nro></enderDest></dest>
<det><prod><cProd>AB01</cProd><xProd>Papel</xProd><NCM>00112233</NCM>
<uCom>CX</uCom><qCom>2</qCom><vUnCom>4.23</vUnCom><vProd>8.46</vProd></prod></det>
<total><ICMSTot><vNF>8.46</vNF></ICMSTot></total>
<infAdic><infCpl>{TEXTO}</infCpl></infAdic></infNFe></NFe>"""


def ler(xml):
    return ler_nfe(BytesIO(xml.encode()))


class TestLeitor(unittest.TestCase):
    def test_87(self):
        n = ler_nfe(AMOSTRAS / "teste-87.xml")
        self.assertEqual((n.designacao, len(n.itens), sum(i.quantidade for i in n.itens)),
                         ("0000087", 9, 73))
        self.assertEqual(moeda(n.total), "R$ 2.466,64")
        i = n.itens[0]
        self.assertEqual((i.codigo, i.ncm, i.unidade), ("0000000000001", "01234567", "UN"))
        self.assertEqual((i.quantidade, i.valor_unitario, i.subtotal),
                         (3, Decimal("250.28"), Decimal("750.84")))
        self.assertFalse(n.avisos)

    def test_88(self):
        n = ler_nfe(AMOSTRAS / "teste-88.xml")
        self.assertEqual((n.designacao, n.destinatario, n.cnpj),
                         ("0000088", "MUNICIPIO FICTICIO", "00000000000088"))
        self.assertEqual((n.endereco_fiscal, n.endereco_escolar), ("Rua Fiscal", "Rua Escolar, 88"))
        self.assertEqual((len(n.itens), moeda(n.total)), (1, "R$ 1.998,95"))
        self.assertEqual(n.chave, "88".zfill(44))
        self.assertIn("DOCUMENTO EMITIDO", n.texto_complementar)
        self.assertFalse(n.avisos)

    def test_terceiro_cenario(self):
        n = ler(XML)
        self.assertEqual((n.numero, n.serie, n.data), ("003", "02", date(2025, 2, 14)))
        self.assertEqual((n.cpf, n.endereco_fiscal), ("00000000001", "Rua A, 05"))
        self.assertEqual((n.escola, n.designacao, n.endereco_escolar),
                         ("E.M. Dr. Sol", "0102030", "Av. Azul, 9B"))
        self.assertEqual(n.texto_complementar, TEXTO)
        self.assertEqual(n.total, Decimal("8.46"))
        self.assertEqual(n.avisos, ("Chave ausente",))

    def test_raizes_e_namespace(self):
        for xml in (XML, f"<nfeProc>{XML}</nfeProc>"):
            for ns in ("", ' xmlns="http://www.portalfiscal.inf.br/nfe"'):
                self.assertEqual(ler(xml.replace(">", ns + ">", 1)), ler(XML))

    def test_sem_escola(self):
        n = ler(XML.replace(TEXTO, "Observação livre"))
        self.assertEqual((n.escola, n.designacao, n.endereco_escolar), ("", "", ""))
        self.assertIn("Escola", str(n.avisos))

    def test_xml_invalido(self):
        for xml in ("<NFe>", "<NFSe/>", "<NFe/>"):
            with self.assertRaises(ValueError):
                ler(xml)

    def test_dtd(self):
        for dtd in ('<!DOCTYPE NFe>', '<!DOCTYPE NFe SYSTEM "externo">',
                    '<!DOCTYPE NFe [<!ENTITY x SYSTEM "file:///inexistente">]>'):
            for enc in ("utf-8", "utf-16"):
                with self.assertRaisesRegex(ValueError, "DTD"):
                    ler_nfe(BytesIO((dtd + XML).encode(enc)))

    def test_quantidades_invalidas(self):
        for q in ("0", "-1", "1.5", ""):
            with self.assertRaisesRegex(ValueError, "Item 1.*qCom"):
                ler(XML.replace(">2<", f">{q}<"))

    def test_valores_invalidos(self):
        for valor in ("", "-2", "NaN", "1e2", "4,23", "abc"):
            with self.assertRaisesRegex(ValueError, "vUnCom"):
                ler(XML.replace("4.23", valor))

    def test_fracao_centavo(self):
        n = ler(XML.replace("4.23", "4.231"))
        self.assertIn("fração", str(n.avisos))
        self.assertEqual(moeda(n.itens[0].valor_unitario), "R$ 4,231")

    def test_divergencia(self):
        n = ler(XML.replace("vNF>8.46", "vNF>9.46"))
        self.assertIn("diverge", str(n.avisos))
        self.assertEqual(n.total, Decimal("9.46"))

    def test_ajustes(self):
        for tag, total in (("vDesc", "7.46"), ("vFrete", "9.46")):
            n = ler(XML.replace("<vNF>8.46", f"<{tag}>1.00</{tag}><vNF>{total}"))
            self.assertNotIn("diverge", str(n.avisos))
            self.assertIn(tag, str(n.avisos))
            self.assertEqual(n.total, Decimal(total))
