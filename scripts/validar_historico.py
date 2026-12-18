"""Prova real de recuperação, com a árvore sintética original indisponível."""
import os
from pathlib import Path
from tempfile import mkdtemp
from io import BytesIO
from zipfile import ZipFile

from playwright.sync_api import expect
from jcx import backup, banco, cadastros, rascunhos
from tests.test_etapa2 import END, ESC, ITEM
from tests.test_orcamentos import xml


def validar(p,url,pasta):
    provas=Path(mkdtemp(prefix="jcx6-provas-"))
    print(provas,flush=True)
    e=banco.conectar()
    with e.begin() as db:
        cliente=cadastros.salvar_cliente(db,nome="Município Teste",natureza="PJ",papel="MUNICIPIO",
                                         documento="00000001000136",**END)
        escola=cadastros.salvar_escola(db,municipio_id=cliente,**ESC)
        id=rascunhos.criar(db,"NFE",escola_id=escola,itens=[ITEM,ITEM])
        outro=rascunhos.duplicar(db,id)
    e.dispose()
    p.goto(url+"?id="+str(outro))
    p.click("#conferir")
    expect(p.locator("#semelhantes")).to_be_visible()
    p.screenshot(path=provas/"alerta.png")
    p.click("#semelhantes button")
    expect(p.locator("#semelhantes")).to_be_hidden()
    p.goto(url+"historico?q=falcao")
    expect(p.locator(".registro").first).to_contain_text("0515020")
    p.screenshot(path=provas/"busca.png")
    p.goto(url+"historico?doc="+str(outro))
    expect(p.locator("main")).to_contain_text("venda_distinta")
    p.screenshot(path=provas/"eventos.png")
    p.goto(url+"historico")
    p.click("#importacaoLote summary")
    arquivos=[dict(name=str(i)+".xml",mimeType="application/xml",buffer=b)
              for i,b in enumerate([xml(88),b"<",xml(88)])]
    p.set_input_files("#loteXML",arquivos)
    expect(p.locator("#confirmarLote")).to_be_enabled()
    expect(p.locator("#previaLote")).to_contain_text("Inválido")
    p.click("#confirmarLote")
    expect(p.locator("#previaLote")).to_contain_text("Original preservado")
    p.goto(url+"configuracoes")
    p.click("[data-backup=conferir]")
    expect(p.locator("#retornoBackup")).to_contain_text("Erros · 0")
    p.click("[data-backup=criar]")
    expect(p.locator("main")).to_contain_text(".zip",timeout=30000)
    p.screenshot(path=provas/"backup.png")


def recuperar(pasta):
    from fastapi.testclient import TestClient
    from jcx.web import criar_app
    import re
    arq=next((pasta/"backups").glob("*.zip"))
    alvo=pasta/"restaurado"
    def abrir():
        e=banco.conectar()
        saidas={}
        with TestClient(criar_app(e),base_url="http://127.0.0.1:8060") as web:
            token=re.search('name="csrf" content="(.*?)"',web.get("/").text)[1]
            web.headers.update({"Origin":"http://127.0.0.1:8060","X-CSRF":token})
            with e.connect() as db:
                urls=["/acervo/venda/2/baixar"]
                for id, in db.exec_driver_sql("select id from lote"):
                    urls.append(f"/lotes/{id}/zip")
                for id, in db.exec_driver_sql("select id from anexo"):
                    urls.append(f"/lotes/1/anexos/{id}/baixar")
                for id,servico in db.exec_driver_sql("select id,json_extract(dados,'$.servico') from exportacao"):
                    for ext in ("pdf","docx","txt" if servico else "csv"):
                        urls.append(f"/versoes/{id}/baixar/{ext}")
            for url in urls:
                r=web.post(url,json={})
                assert r.status_code==200,(url,r.status_code)
                if url.endswith("/zip"):
                    with ZipFile(BytesIO(r.content)) as z:
                        saidas[url]={n:backup.resumo(z.read(n)) for n in z.namelist()}
                else:
                    saidas[url]=backup.resumo(r.content)
        e.dispose()
        return saidas
    antes=abrir()
    assert antes["/acervo/venda/2/baixar"]==backup.resumo(xml(88))
    for nome in ["teste.db","saida","xml"]:
        (pasta/nome).rename(pasta/(nome+".indisponivel"))
    print("Restaurado",backup.restaurar(arq,alvo))
    os.environ.update(JCX_BANCO=str(alvo/backup.BANCO),JCX_EXPORTACOES=str(alvo/"exportacoes"),
                      JCX_ORIGINAIS=str(alvo/"originais"),JCX_TEMPLATE_VENDA=str(alvo/"modelos/venda.docx"),
                      JCX_TEMPLATE_SERVICO=str(alvo/"modelos/servico.docx"))
    assert not backup.conferir()[0]["erros"]
    assert antes==abrir()
    print("Downloads iguais após restauração",len(antes))
