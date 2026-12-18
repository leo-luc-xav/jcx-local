"""Gera amostras locais para inspeção visual em uma pasta temporária privada."""
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import re
from subprocess import check_output
from tempfile import mkdtemp

from docx import Document

from jcx import documentos
from jcx.orcamentos import resumo_xml
from jcx.validacoes import centavos
from tests.test_orcamentos import xml


def validar(pasta, quantidade):
    nota = resumo_xml(xml(88 if quantidade==1 else 87))
    itens = [dict(codigo=x["codigo"],descricao=x["descricao"],quantidade=x["quantidade"],
                  unitario=centavos(Decimal(x["unitario"])),total=centavos(Decimal(x["subtotal"])))
             for x in nota["itens"]]
    if quantidade==50:
        extra = " com descrição extensa para conferir o comportamento do texto em várias linhas e a repetição do cabeçalho."
        itens = [dict(itens[0],descricao=f"Produto {j+1} de teste"+(extra if j%7==0 else "")) for j in range(50)]
    dados = dict(nome=nota["escola"]+" Unidade de Ensino Experimental com Nome Muito Extenso para Validação de Quebras de Linha",
                 endereco=nota["endereco_escolar"],data=date.today().isoformat(),itens=itens,
                 total=sum(x["total"] for x in itens))
    base = pasta/f"{quantidade}-JCX"
    doc = documentos.renderizar(documentos.modelo(),dados)
    base.with_suffix(".docx").write_bytes(doc)
    tabela = Document(BytesIO(doc)).tables[1]
    linhas = [[c.text for c in row.cells] for row in tabela.rows]
    assert len(linhas)==quantidade+1
    pdf = base.with_suffix(".pdf")
    pdf.write_bytes(documentos.converter_pdf(doc))
    texto = check_output(["pdftotext","-layout",pdf,"-"]).decode()
    paginas = [p for p in texto.split("\f") if p.strip()]
    assert all("JCX" in p for p in paginas)
    assert itens[0]["codigo"] in texto and "15 dias" in texto
    assert not re.search(r"R\$\s*R\$",texto)
    total = documentos.valor(dados["total"])
    assert "VALOR DESTE ORÇAMENTO: R$ "+total in texto
    print(base.name,len(paginas),"página(s)",total)


if __name__=="__main__":
    pasta = Path(mkdtemp(prefix="jcx-modelos-"))
    print(pasta)
    for quantidade in (1,9,50):
        validar(pasta,quantidade)
