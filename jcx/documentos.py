"""Renderização local dos orçamentos de mercadorias."""
import io
import csv
from zlib import error as ZlibError
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path
from zipfile import ZipFile, BadZipFile

from defusedxml.ElementTree import fromstring
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Twips
from lxml.etree import XMLSyntaxError

from .config import RAIZ
from .validacoes import dinheiro, chave_busca


def modelo(servico=False):
    if servico:
        caminho = Path(os.getenv("JCX_TEMPLATE_SERVICO",RAIZ.parent/"leitor-xml/template-servico/JCX.docx"))
        try:
            return caminho.expanduser().read_bytes()
        except OSError:
            raise ValueError("Modelo de serviço JCX indisponível. Configure JCX_TEMPLATE_SERVICO.") from None
    pasta = RAIZ.parent/"leitor-xml/template-venda"
    caminho = Path(os.getenv("JCX_TEMPLATE_VENDA", pasta/"JCX.docx"))
    try:
        return caminho.expanduser().read_bytes()
    except OSError:
        raise ValueError("Modelo JCX indisponível. Configure JCX_TEMPLATE_VENDA com o DOCX de venda.") from None


def valor(n):
    return format(dinheiro(n), ",.2f").translate(str.maketrans(".,", ",."))


def abrir(conteudo, servico=False):
    try:
        with ZipFile(io.BytesIO(conteudo)) as z:
            if sum(i.file_size for i in z.infolist()) > 32*1024**2:
                raise ValueError("Modelo acima do limite de 32 MiB descompactados.")
            for nome in z.namelist():
                if nome.endswith(".rels"):
                    rels = fromstring(z.read(nome), forbid_dtd=True)
                    if any(el.get("TargetMode")=="External" and not el.get("Type","").endswith("/hyperlink")
                           for el in rels):
                        raise ValueError("Modelo com referências externas não permitido.")
                if nome.lower().endswith("vbaproject.bin"):
                    raise ValueError("Modelo com macros não permitido.")
        doc = Document(io.BytesIO(conteudo))
    except (ZlibError, BadZipFile, KeyError, XMLSyntaxError, TypeError, OSError, ValueError, RuntimeError):
        raise ValueError("Modelo JCX incompatível. Verifique o arquivo DOCX.") from None
    if servico:
        return doc
    if len(doc.tables)<2 or len(doc.tables[1].rows)!=1 or len(doc.tables[1].rows[0].cells)!=5:
        raise ValueError("Modelo incompatível. A segunda tabela deve ter um cabeçalho de cinco colunas.")
    nomes = [chave_busca(c.text).strip() for c in doc.tables[1].rows[0].cells]
    if not all(k in s for s,k in zip(nomes,("cod","desc","q","unit","total"))):
        raise ValueError("Confira a ordem das cinco colunas do modelo JCX.")
    return doc


def preencher(p, valores, vistos):
    runs = p.runs
    texto = "".join(r.text for r in runs)
    if "{{" not in texto:
        return
    indices = [(i,j) for i,run in enumerate(runs) for j in range(len(run.text))]
    for match in reversed(list(re.finditer(r"\{\{\s*(\w+)\s*\}\}", texto))):
        k = match[1]
        if k not in valores:
            raise ValueError("Marcador desconhecido no modelo.")
        vistos.add(k)
        novo = valores[k]
        if k=="valor" and not re.search(r"R\$\s*$",texto[:match.start()]):
            novo = "R$ "+novo
        i, a = indices[match.start()]
        j, b = indices[match.end()-1]
        resto = runs[j].text[b+1:]
        runs[i].text = runs[i].text[:a]+novo+(resto if i==j else "")
        if i!=j:
            for run in runs[i+1:j]:
                run.text = ""
            runs[j].text = resto


def renderizar(conteudo, dados):
    servico = dados.get("servico",False)
    doc = abrir(conteudo,servico)
    with ZipFile(io.BytesIO(conteudo)) as z:
        partes = [n for n in z.namelist() if re.fullmatch(r"word/(document|header[0-9]+|footer[0-9]+)\.xml",n)]
        textos = ["".join(fromstring(z.read(n),forbid_dtd=True).itertext()) for n in partes]
        if not any("JCX" in texto.upper() for texto in textos):
            raise ValueError("Não foi possível identificar a JCX no modelo base.")
    vistos = set()
    dados_modelo = dict(nome=dados["nome"], endereco=dados["endereco"],
                        data=date.fromisoformat(dados["data"]).strftime("%d/%m/%Y"),
                        valor=valor(dados["total"]))
    if servico:
        dados_modelo["descricao"] = dados["descricao"]
        if dados["adicionais"]:
            dados_modelo["descricao"] += "\n\nObservações: "+dados["adicionais"]
    paragrafos = doc.paragraphs + [p for t in doc.tables for row in t.rows for cell in row.cells for p in cell.paragraphs]
    validade = any("15 dias" in p.text.lower() for p in doc.paragraphs)
    despedida = False
    for p in paragrafos:
        assinatura = servico and despedida and not p.text.strip()
        despedida = "Atenciosamente" in p.text
        # A imagem ancorada na despedida não faz parte da proposta sem assinatura.
        if "Atenciosamente" in p.text or assinatura:
            for desenho in p._p.xpath(".//w:drawing | .//w:pict"):
                for img in desenho.xpath(".//*"):
                    rid = img.get(qn("r:embed")) or img.get(qn("r:id"))
                    if rid and rid in doc.part.rels:
                        doc.part.drop_rel(rid)
                desenho.getparent().remove(desenho)
            for run in p.runs:
                if "Atenciosamente" in run.text:
                    run.text = run.text.replace("Atenciosamente,", "").replace("Atenciosamente","")
    for p in paragrafos:
        preencher(p,dados_modelo,vistos)
    if vistos != set(dados_modelo):
        raise ValueError("Confira os marcadores obrigatórios do modelo JCX.")
    if not servico:
        preencher_itens(doc,dados)
    if not validade:
        doc.add_paragraph("Validade deste orçamento: 15 dias.").runs[0].font.size = Pt(10)
    saida = io.BytesIO()
    doc.save(saida)
    with ZipFile(saida) as z:
        raiz = fromstring(z.read("word/document.xml"),forbid_dtd=True)
        texto = "".join(x.text or "" for x in raiz.iterfind(".//{*}t"))
        if "{{" in texto or "}}" in texto or re.search(r"R\$\s*R\$",texto):
            raise ValueError("Confira marcadores e moeda duplicada no documento.")
    return saida.getvalue()


def converter_pdf(docx):
    programa = shutil.which("libreoffice") or shutil.which("soffice")
    if not programa:
        raise ValueError("Instale o LibreOffice Writer para converter o PDF.")
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        entrada = pasta/"orcamento.docx"
        entrada.write_bytes(docx)
        try:
            subprocess.run([programa,"-env:UserInstallation="+(pasta/"perfil").as_uri(),
                            "--headless","--convert-to","pdf:writer_pdf_Export","--outdir",
                            str(pasta),str(entrada)], timeout=60,check=True, capture_output=True)
            pdf = entrada.with_suffix(".pdf").read_bytes()
        except (OSError,subprocess.SubprocessError):
            raise ValueError("O LibreOffice não concluiu a conversão. Confira a instalação e tente novamente.") from None
        if not pdf.startswith(b"%PDF-") or b"%%EOF" not in pdf[-1024:]:
            raise ValueError("O LibreOffice não produziu um PDF válido.")
        return pdf


def orcamento_csv(dados):
    """Uma linha por item, com os campos do orçamento repetidos para filtragem."""
    if dados.get("servico") or dados.get("modelo","JCX")!="JCX" or dados.get("layout","classico")!="classico":
        raise ValueError("CSV disponível apenas para orçamentos JCX.")

    def seguro(texto):
        texto = texto or ""
        return "'"+texto if texto.lstrip().startswith(("=", "+", "-", "@")) else texto

    def moeda(centavos):
        return format(dinheiro(centavos), ".2f").replace(".", ",")

    saida = io.StringIO(newline="")
    linhas = csv.writer(saida, delimiter=";")
    linhas.writerow(["Orçamento","Versão","Escola ou destinatário","Endereço","Data",
                     "Total do orçamento","Item","Código","Produto","Unidade","Quantidade",
                     "Valor unitário","Subtotal"])
    cabecalho = [dados["orcamento"],dados["versao"],seguro(dados["nome"]),seguro(dados["endereco"]),
                 date.fromisoformat(dados["data"]).strftime("%d/%m/%Y"),moeda(dados["total"])]
    for i,item in enumerate(dados["itens"],1):
        linhas.writerow(cabecalho+[i,seguro(item["codigo"]),seguro(item["descricao"]),
                         seguro(item.get("unidade")),item["quantidade"],moeda(item["unitario"]),
                         moeda(item["total"])])
    return saida.getvalue().encode("utf-8-sig")


def preencher_itens(doc,dados):
    tabela = doc.tables[1]
    tabela.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    # Centralizar entre margens de impressão de aproximadamente 13 mm.
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ind in tabela._tbl.tblPr.xpath("./w:tblInd"):
        ind.getparent().remove(ind)
    larguras = [1760, 4180, 740, 1870, 1870]
    tabela._tbl.tblPr.find(qn("w:tblW")).set(qn("w:w"), str(sum(larguras)))
    for coluna,celula,largura in zip(tabela.columns,tabela.rows[0].cells,larguras):
        coluna.width = celula.width = Twips(largura)
    for item in dados["itens"]:
        row = tabela.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        campos = [item["codigo"] or "",item["descricao"],str(item["quantidade"]),
                  "R$ "+valor(item["unitario"]),"R$ "+valor(item["total"])]
        for j,(cell,txt) in enumerate(zip(row.cells,campos)):
            p = cell.paragraphs[0]
            p.alignment = [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
                           WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT,
                           WD_ALIGN_PARAGRAPH.RIGHT][j]
            p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2)
            run = p.add_run(txt)
            run.font.name = "Arial"
            run.font.size = Pt(9 if j==0 else 10)
