"""Leitura limitada de tabelas. Preços do XLSX vêm do XML decimal original."""
import csv
import io
import posixpath
import re
import zipfile
from decimal import Decimal
from xml.etree.ElementTree import ParseError

from defusedxml.ElementTree import fromstring
from defusedxml.common import DefusedXmlException

from .validacoes import centavos, chave_busca, digitos, dinheiro, MAXIMO, texto

LINHAS, COLUNAS = 1000, 50
CAMPOS = {
    "descricao": ("descricao", "produto", "item", "material", "descricao do produto"),
    "quantidade": ("quantidade", "qtd", "qtde", "quant"),
    "unitario": ("valor unitario", "preco unitario", "preco", "unitario", "vl unit", "valor unit"),
    "ncm": ("ncm", "codigo ncm"),
    "total": ("total", "subtotal", "valor total", "preco total"),
}
FORMULA = "[Fórmula sem valor utilizável]"


def preco(s):
    s = texto(s, "Preço").removeprefix("R$").strip()
    if re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{3})+,[0-9]{1,2}", s):
        s = s.replace(".", "")
    if not re.fullmatch(r"[0-9]{1,17}(?:[.,][0-9]{1,2})?", s):
        raise ValueError("Preço inválido ou ambíguo. Revise as casas decimais")
    return dinheiro(centavos(Decimal(s.replace(",", "."))))


def normalizar(item, completo=False, orcamento=False):
    if not isinstance(item, dict):
        raise ValueError("Item inválido")
    dados = {}
    for k in ("descricao", "codigo", "unidade", "ncm", "quantidade", "unitario"):
        v = item.get(k)
        if v in (None, "") and (not completo or k in ("codigo", "unidade") or (orcamento and k=="ncm")):
            dados[k] = None
            continue
        if v == FORMULA:
            raise ValueError(f"{k} contém fórmula sem valor utilizável")
        if k == "quantidade":
            if not re.fullmatch("[0-9]{1,19}", str(v)) or not 0 < int(v) <= MAXIMO:
                raise ValueError("Quantidade deve ser inteira positiva")
            v = int(v)
        elif k == "unitario":
            v = preco(v)
        elif k == "ncm":
            v = digitos(v, 8, "NCM")
        else:
            v = texto(v, k)
        dados[k] = v
    if dados["quantidade"] and dados["unitario"] is not None:
        total = dados["quantidade"] * centavos(dados["unitario"])
        if total > MAXIMO:
            raise ValueError("Total fora do limite")
        if completo and "total" in item and centavos(preco(item["total"])) != total:
            raise ValueError("Total divergente da quantidade × preço")
    return dados


def linhas(itens):
    if not isinstance(itens, list) or len(itens) > LINHAS:
        raise ValueError("Limite de 1000 itens")
    resultado = []
    for i, item in enumerate(itens, 1):
        try:
            resultado.append(normalizar(item))
        except ValueError as exc:
            raise ValueError(f"Linha {i} · {exc}") from None
    return resultado


def xml(z, nome):
    return fromstring(z.read(nome), forbid_dtd=True, forbid_entities=True, forbid_external=True)


def conteudo(no):
    return "".join(x.text or "" for x in no.iterfind(".//{*}t"))


def xlsx(arquivo, aba):
    with zipfile.ZipFile(io.BytesIO(arquivo)) as z:
        if len(z.infolist()) > 300 or sum(x.file_size for x in z.infolist()) > 16*1024**2:
            raise ValueError("XLSX excede 16 MiB descompactados ou 300 arquivos")
        if any("vbaproject" in n.lower() for n in z.namelist()):
            raise ValueError("Planilha com macros não aceita")
        rel = {n.get("Id"): n.get("Target") for n in xml(z, "xl/_rels/workbook.xml.rels")
               if n.get("TargetMode") != "External"}
        abas = {n.get("name"): rel[next(v for k, v in n.attrib.items() if k.endswith("}id"))]
                for n in xml(z, "xl/workbook.xml").iterfind(".//{*}sheet")}
        nome = aba or next(iter(abas))
        caminho = posixpath.normpath(posixpath.join("xl", abas[nome])).lstrip("/")
        if not caminho.startswith("xl/worksheets/"):
            raise ValueError("Aba incompatível")
        strings = ([conteudo(n) for n in xml(z, "xl/sharedStrings.xml")]
                   if "xl/sharedStrings.xml" in z.namelist() else [])
        matriz = []
        for i, row in enumerate(xml(z, caminho).iterfind(".//{*}row"), 1):
            if i > LINHAS + 1:
                raise ValueError("Limite de 1000 linhas de dados")
            valores = []
            for cel in row.iterfind("{*}c"):
                letras = re.match(r"[A-Z]+", cel.get("r", ""))[0]
                col = 0
                if len(letras) > 2:
                    raise ValueError("Limite de 50 colunas")
                for letra in letras:
                    col = col * 26 + ord(letra) - 64
                if not 0 < col <= COLUNAS:
                    raise ValueError("Limite de 50 colunas")
                valores.extend([""] * (col-len(valores)))
                v, tipo = cel.findtext("{*}v", ""), cel.get("t", "n")
                if tipo == "s":
                    v = strings[int(v)]
                elif tipo == "inlineStr":
                    v = conteudo(cel)
                elif tipo == "e" or (cel.find("{*}f") is not None and not v):
                    v = FORMULA
                elif tipo == "n" and re.fullmatch(r"[0-9]+\.0+", v):
                    v = v.split(".")[0]
                valores[col-1] = v
            matriz.append([int(row.get("r", i)), valores])
        return list(abas), matriz


def ler(arquivo, formato, aba=None):
    if len(arquivo) > 4*1024**2:
        raise ValueError("Limite de 4 MiB")
    abas = []
    if formato == "xlsx":
        try:
            abas, matriz = xlsx(arquivo, aba)
        except (ParseError, DefusedXmlException, zipfile.BadZipFile, KeyError, IndexError,
                StopIteration, TypeError, RuntimeError, NotImplementedError, OverflowError):
            raise ValueError("XLSX inválido, protegido ou com XML não permitido") from None
    elif formato in ("csv", "tsv"):
        try:
            s = arquivo.decode("utf-8-sig")
            primeira = next((l for l in s.splitlines() if l.strip()), "")
            sep = "\t" if formato == "tsv" or "\t" in primeira else ";" if ";" in primeira else ","
            leitor = csv.reader(io.StringIO(s), delimiter=sep, strict=True)
            matriz = []
            for linha in leitor:
                if len(matriz) > LINHAS:
                    raise ValueError("Limite de 1000 linhas de dados")
                matriz.append([leitor.line_num, linha])
        except (UnicodeError, csv.Error):
            raise ValueError("Use CSV válido em UTF-8") from None
    else:
        raise ValueError("Use .xlsx ou .csv")
    matriz = [[n, l] for n, l in matriz if any(v.strip() for v in l)]
    if not matriz:
        raise ValueError("Tabela vazia")
    if any(len(l) > COLUNAS for _, l in matriz):
        raise ValueError("Limite de 50 colunas")
    if sum(len(v) for _, l in matriz for v in l) > 2_000_000:
        raise ValueError("Excesso de texto na tabela")
    mapa = {}
    for i, titulo in enumerate(matriz[0][1]):
        chave = chave_busca(titulo).strip().replace(".", "")
        for k, opcoes in CAMPOS.items():
            if chave in opcoes:
                mapa[k] = i if k not in mapa else None
    return dict(abas=abas, linhas=matriz, mapa=mapa, cabecalho=len(mapa) >= 2)


def revisar(dados, orcamento=False):
    if (not isinstance(dados.get("mapa"), dict) or not isinstance(dados.get("linhas"), list)
            or not isinstance(dados.get("cabecalho"), bool)):
        raise ValueError("Confira o mapeamento da planilha")
    mapa = {k: v for k, v in dados["mapa"].items() if v is not None}
    obrigatorios = {"descricao","quantidade","unitario"}
    if not orcamento:
        obrigatorios.add("ncm")
    if (not obrigatorios <= set(mapa) <= set(CAMPOS) or
            any(type(v) != int or not 0 <= v < COLUNAS for v in mapa.values()) or
            len(set(mapa.values())) != len(mapa)):
        raise ValueError("Mapeie em colunas distintas: " + ", ".join(sorted(obrigatorios)))
    matriz = dados["linhas"][1 if dados["cabecalho"] else 0:]
    if not 1 <= len(matriz) <= LINHAS:
        raise ValueError("Selecione de 1 a 1000 linhas")
    itens, erros, ignorados = [], [], []
    for linha in matriz:
        if (not isinstance(linha, list) or len(linha) != 2 or type(linha[0]) != int
                or not isinstance(linha[1], list) or len(linha[1]) > COLUNAS
                or not all(isinstance(v, str) for v in linha[1])):
            raise ValueError("Linha de importação inválida")
        numero, valores = linha
        item = {k: valores[i] if i < len(valores) else "" for k, i in mapa.items()}
        rotulos = ("total", "total geral", "subtotal", "soma", "total dos produtos")
        descricao = chave_busca(item["descricao"]).strip(" :.")
        if descricao in rotulos or (not descricao and any(
                chave_busca(v).strip(" :.") in rotulos for v in valores)):
            ignorados.append(numero)
            continue
        try:
            itens.append(normalizar(item, True, orcamento))
        except ValueError as exc:
            erros.append(f"Linha {numero} · {exc}")
    if not itens and not erros:
        raise ValueError("Nenhum produto identificado")
    return itens, erros, ignorados
