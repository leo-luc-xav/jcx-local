"""Cenários adicionais do Chromium em servidor de teste isolado."""
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import mkdtemp
from zipfile import ZipFile

from playwright.sync_api import expect
from tests.test_servicos import xml


def validar(p,url):
    pasta=Path(mkdtemp(prefix="jcx5-prova-"))
    print(pasta,flush=True)
    erros=[]
    p.on("pageerror",lambda e:erros.append(str(e)))
    p.set_default_timeout(8000)

    def preencher(k,v):
        p.fill(f'[data-servico="{k}"]',v)

    def baixar(seletor):
        with p.expect_download() as info:
            p.locator(seletor).first.click()
        return info.value.path().read_bytes()

    def exportar(nome):
        expect(p.locator("#status")).to_have_text("Salvo")
        p.click("#exportar")
        p.check("#aprovado")
        txt=baixar("#csvOrc")
        assert "Cliente" in txt.decode() and "Descrição" in txt.decode()
        p.evaluate('document.querySelector("#gerar").click();document.querySelector("#gerar").click()')
        expect(p.locator("#versoes")).to_be_visible(timeout=80000)
        assert baixar('[data-arquivo="txt"]')==txt
        zipado=baixar("[data-zip]")
        (pasta/(nome+".zip")).write_bytes(zipado)
        with ZipFile(BytesIO(zipado)) as z:
            assert z.testzip() is None and len(z.namelist())==2
            for fmt in ("docx","pdf"):
                arq,=[x for x in z.namelist() if x.endswith("."+fmt)]
                conteudo=baixar(f'[data-arquivo="{fmt}"]')
                assert z.read(arq)==conteudo
                (pasta/(nome+"."+fmt)).write_bytes(conteudo)
        pdf=pasta/(nome+".pdf")
        texto=subprocess.check_output(["pdftotext","-layout",pdf,"-"]).decode()
        assert "15 dias" in texto and "JCX" in texto and "{{" not in texto
        subprocess.check_call(["pdftoppm","-scale-to","420","-png",pdf,pasta/nome])
        return texto

    p.goto(url+"?area=orcamentos")
    p.click("#buscarNfse")
    expect(p.locator("#listaNfse")).to_contain_text("Nenhuma")
    p.click("#leituraServico [data-fechar]")
    p.locator('[data-novo=ORC_SERVICO]').first.click()
    preencher("nome","Cliente de teste")
    preencher("endereco","Alameda Fictícia, 10")
    preencher("descricao","Manutenção & revisão <A>\nSegunda linha")
    preencher("valor","1.500,00")
    p.fill("#adicionais","Observação de teste")
    expect(p.locator("#status")).to_have_text("Salvo")
    p.reload()
    expect(p.locator("[data-servico=valor]")).to_have_value("1500,00")
    outra=p.context.new_page()
    outra.goto(p.url)
    preencher("valor","1.550,00")
    expect(p.locator("#status")).to_have_text("Salvo")
    outra.fill("[data-servico=valor]","9,99")
    expect(outra.locator("#status")).to_have_text("Conflito")
    outra.close()
    texto=exportar("manual")
    assert "1.550,00" in texto and "Segunda linha" in texto
    p.click("#versoes [data-fechar]")
    p.goto(url+"?area=orcamentos")
    p.click("#abrirNfse")
    p.set_input_files("#arquivoNfse",dict(name="teste.xml",mimeType="application/xml",buffer=xml()))
    expect(p.locator("#previaNfse")).to_contain_text("1.500,00")
    p.click("#usarNfse")
    expect(p.locator("[data-servico=descricao]")).to_have_value("Revisão & pintura <A>\nPCRJ / E / CRE ( 0515020 ) E.M. Teste")
    preencher("endereco","Rua de Teste, 42")
    preencher("descricao","\n".join(f"Linha {i} · Revisão & manutenção <A>." for i in range(1,91)))
    texto=exportar("importado")
    assert "1.500,00" in texto and "Linha 90" in texto and texto.count("\f")>=2
    p.goto(url+"?area=orcamentos")
    p.click("#buscarNfse")
    p.click("#listaNfse button")
    p.click("#usarNfse")
    expect(p.locator("[data-servico=valor]")).to_have_value("1500,00")
    p.goto(url+"?area=orcamentos")
    p.click("[data-entrada=colar]")
    p.fill("#colar","Descrição\tQuantidade\tPreço unitário\nPapel\t2\t5,00")
    p.click("#revisar")
    p.once("dialog",lambda d:d.accept())
    p.click("#aplicar")
    expect(p.locator("#itens tr")).to_have_count(1)
    expect(p.locator("#total")).to_contain_text("10,00")
    assert not erros,erros
    print("Serviço manual, conflito, XML, acervo, TXT, DOCX, PDF e ZIP conferidos.")
