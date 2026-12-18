"""Leitura local de uma NF-e de venda, sem efeitos fiscais."""
import argparse
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo
from decimal import Decimal, localcontext


class ArvoreSegura(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("DTD e entidades externas são proibidas")


@dataclass(frozen=True)
class Item:
    codigo: str
    descricao: str
    ncm: str
    unidade: str
    quantidade: int
    valor_unitario: Decimal
    subtotal: Decimal


@dataclass(frozen=True)
class Nota:
    numero: str
    serie: str
    data: date
    chave: str
    destinatario: str
    cnpj: str
    cpf: str
    endereco_fiscal: str
    escola: str
    designacao: str
    endereco_escolar: str
    texto_complementar: str
    itens: tuple[Item, ...]
    total: Decimal
    avisos: tuple[str, ...]


def _escola(texto, avisos):
    marcador = re.search(r"PCRJ/E/CRE\s*\(([0-9]{7})\)", texto, re.I)
    if not marcador:
        avisos.append("Escola e designação não identificadas em infCpl")
        return "", "", ""
    dados = re.split(r"\bDOCUMENTO\s+EMITIDO\s+POR\s+ME\s+OU\s+EPP\b",
                     texto[marcador.end():], maxsplit=1, flags=re.I)[0].strip()
    partes = re.split(
        r"\.\s+(?=(?:Rua|R|Avenida|Av|Estrada|Estr|Travessa|Trav|Praça|Pça|"
        r"Alameda|Rodovia|Largo|Viela|Beco|Caminho|Via|Quadra)\b)",
        dados, maxsplit=1, flags=re.I)
    if not partes[0]:
        avisos.append("Nome da escola ausente")
    if len(partes) == 1:
        avisos.append("Endereço escolar não identificado, confira infCpl")
        return partes[0], marcador[1], ""
    return partes[0].strip(), marcador[1], partes[1]


def _numero(texto, campo):
    # Limita a precisão de entrada para manter os cálculos exatos em Decimal.
    if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,10})?", texto):
        raise ValueError(f"{campo} inválido ou ausente")
    return Decimal(texto)


def _dinheiro(no, tag, avisos, prefixo=""):
    campo = prefixo + tag
    valor = _numero(no.findtext(tag, "").strip(), campo)
    if valor != valor.quantize(Decimal("0.01")):
        avisos.append(f"{campo} com fração de centavo, conferir valor original")
    return valor


def _item(det, indice, avisos):
    prefixo = f"Item {indice} - "
    prod = det.find("prod")
    if prod is None:
        raise ValueError(prefixo + "prod ausente")
    q = _numero(prod.findtext("qCom", "").strip(), prefixo + "qCom")
    if q <= 0 or q != int(q) or q >= 10**12:
        raise ValueError(prefixo + "qCom deve ser inteiro positivo de até 12 dígitos")
    preco = _dinheiro(prod, "vUnCom", avisos, prefixo)
    subtotal = _dinheiro(prod, "vProd", avisos, prefixo)
    if preco * int(q) != subtotal:
        avisos.append(prefixo + "quantidade × preço diverge de vProd")
    campos = []
    for tag in ("cProd", "xProd", "NCM", "uCom"):
        valor = prod.findtext(tag, "").strip()
        if not valor:
            avisos.append(prefixo + tag + " ausente")
        campos.append(valor)
    return Item(*campos, int(q), preco, subtotal)


def ler_nfe(caminho):
    """Lê um caminho ou arquivo aberto. Propaga OSError e sinaliza dados inválidos com ValueError."""
    try:
        raiz = ET.parse(caminho, parser=ET.XMLParser(target=ArvoreSegura())).getroot()
    except (ET.ParseError, LookupError, UnicodeError) as erro:
        raise ValueError("XML malformado ou codificação incompatível") from erro
    prefixo = "{http://www.portalfiscal.inf.br/nfe}"
    for no in raiz.iter():
        no.tag = no.tag.removeprefix(prefixo)
    if raiz.tag not in ("NFe", "nfeProc"):
        raise ValueError("Formato incompatível, esperado nfeProc ou NFe")
    with localcontext() as contexto:
        contexto.prec = 40
        return _extrair(raiz)


def _extrair(raiz):
    info = raiz.find("NFe/infNFe" if raiz.tag == "nfeProc" else "infNFe")
    if info is None:
        raise ValueError("Estrutura de NF-e inválida, falta infNFe")
    if info.findtext("ide/mod", "55").strip() != "55":
        raise ValueError("Modelo diferente de NF-e 55 não suportado")
    avisos = []

    def campo(tag):
        valor = info.findtext(tag, "").strip()
        if not valor:
            avisos.append(f"{tag} ausente")
        return valor

    emissao = (info.findtext("ide/dhEmi") or info.findtext("ide/dEmi") or "").strip()
    try:
        instante = datetime.fromisoformat(emissao)
        if instante.tzinfo:
            instante = instante.astimezone(ZoneInfo("America/Sao_Paulo"))
        data = instante.date()
    except ValueError:
        raise ValueError("Data de emissão inválida ou ausente") from None
    chave = info.get("Id", "").removeprefix("NFe") or raiz.findtext("protNFe/infProt/chNFe", "").strip()
    if not chave:
        avisos.append("Chave ausente")
    cnpj = info.findtext("dest/CNPJ", "").strip()
    cpf = info.findtext("dest/CPF", "").strip()
    if not (cnpj or cpf):
        avisos.append("Destinatário sem CNPJ ou CPF")
    endereco = ", ".join(filter(None, (
        info.findtext("dest/enderDest/" + tag, "").strip()
        for tag in ("xLgr", "nro", "xCpl", "xBairro", "xMun", "UF", "CEP", "xPais")
    )))
    if not endereco:
        avisos.append("Endereço fiscal ausente")
    texto = info.findtext("infAdic/infCpl", "")
    escola, designacao, escolar = _escola(texto, avisos)
    itens = tuple(_item(det, i, avisos) for i, det in enumerate(info.findall("det"), 1))
    if not itens:
        raise ValueError("NF-e sem itens")
    total = _dinheiro(info, "total/ICMSTot/vNF", avisos)
    ajustes = []
    for tag in ("vDesc", "vFrete", "vSeg", "vOutro", "vIPI", "vST"):
        for caminho_tag in ("total/ICMSTot/", "det/prod/"):
            for no in info.findall(caminho_tag + tag):
                if _numero((no.text or "").strip(), tag) and tag not in ajustes:
                    ajustes.append(tag)
    if ajustes:
        avisos.append("Conferência do total não suportada com " + ", ".join(ajustes))
    elif sum(i.subtotal for i in itens) != total:
        avisos.append("Soma dos itens diverge de vNF, confira a composição do total")
    return Nota(campo("ide/nNF"), campo("ide/serie"), data, chave, campo("dest/xNome"),
                cnpj, cpf, endereco, escola, designacao, escolar, texto, itens, total, tuple(avisos))


def moeda(valor):
    casas = 2 if valor == valor.quantize(Decimal("0.01")) else -valor.as_tuple().exponent
    return "R$ " + format(valor, f",.{casas}f").translate(str.maketrans(".,", ",."))


def main():
    parser = argparse.ArgumentParser(description="Prévia local de NF-e de venda")
    parser.add_argument("xml")
    args = parser.parse_args()
    try:
        nota = ler_nfe(args.xml)
    except (ValueError, OSError) as erro:
        parser.error(str(erro))
    print(f"NF-e {nota.numero} | série {nota.serie} | {nota.data:%d/%m/%Y} | chave {nota.chave or '—'}")
    print("Destinatário:", nota.destinatario, nota.cnpj or nota.cpf)
    print("Endereço fiscal:", nota.endereco_fiscal)
    print(f"Escola: ({nota.designacao}) {nota.escola}")
    print("Endereço escolar:", nota.endereco_escolar)
    for i in nota.itens:
        print(f"{i.codigo} | {i.descricao} | NCM {i.ncm} | {i.quantidade} {i.unidade} × "
              f"{moeda(i.valor_unitario)} = {moeda(i.subtotal)}")
    print(f"{len(nota.itens)} item(ns) | {sum(i.quantidade for i in nota.itens)} unidade(s) | {moeda(nota.total)}")
    for aviso in nota.avisos:
        print("Aviso:", aviso)


if __name__ == "__main__":
    main()
