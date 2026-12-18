"""Prova opcional com referências locais, Chromium e LibreOffice reais."""
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import sync_playwright, expect

from jcx import banco, orcamentos as orc
from tests.test_orcamentos import xml


def validar(pasta):
    os.environ.update(JCX_BANCO=str(pasta/"teste.db"),JCX_EXPORTACOES=str(pasta/"saida"),JCX_OFFLINE="1")
    os.environ.update(JCX_ORIGINAIS=str(pasta/"xml"),JCX_BACKUPS=str(pasta/"backups"))
    engine = banco.conectar()
    banco.migrar(engine)
    with engine.begin() as db:
        id = orc.criar_da_nota(db,orc.guardar(db,orc.resumo_xml(xml(87))))
    engine.dispose()
    url = "http://127.0.0.1:18979/"
    servidor = subprocess.Popen([sys.executable,"-m","uvicorn","jcx.web:criar_app","--factory",
                                 "--host","127.0.0.1","--port","18979","--no-access-log"])
    try:
        for _ in range(100):
            sleep(.1)
            if servidor.poll() is not None:
                raise RuntimeError("Servidor indisponível.")
            try:
                urlopen(url).close()
                break
            except OSError:
                continue
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            p = browser.new_context(viewport={"width":1366,"height":768}).new_page()
            p.on("pageerror",lambda e:print(e,flush=True))
            p.goto(url+"?id="+str(id))
            p.set_default_timeout(15000)
            p.click("#exportar")
            p.check("#aprovado")
            with p.expect_download() as info:
                p.click("#csvOrc")
            csv=info.value.path().read_bytes()
            assert len(csv.decode("utf-8-sig").splitlines())==10
            p.click("#gerar")
            expect(p.locator("#versoes")).to_be_visible(timeout=70000)
            expect(p.locator("#arquivos fieldset")).to_contain_text("2 de 2 arquivos prontos")
            def baixar(seletor):
                with p.expect_download() as info:
                    p.locator(seletor).first.click()
                return info.value.path()
            with ZipFile(baixar("[data-zip]")) as z:
                assert z.testzip() is None and len(z.namelist())==2
            assert baixar('[data-arquivo="csv"]').read_bytes()==csv
            for fmt in ("pdf","docx"):
                p.locator("#arquivos select").first.select_option(fmt)
                with ZipFile(baixar("[data-zip]")) as z:
                    assert len(z.namelist())==1 and all(x.endswith("."+fmt) for x in z.namelist())
                    for i,x in enumerate(z.namelist()):
                        with p.expect_download() as info:
                            p.locator(f'[data-arquivo="{fmt}"]').nth(i).click()
                        assert info.value.path().read_bytes()==z.read(x)
            # Separar as séries de downloads consecutivos no Chromium.
            p.wait_for_timeout(1500)
            original=pasta/"Exemplo.docx"
            from docx import Document
            Document().save(original)
            p.locator("summary").filter(has_text="Anexos externos").first.click()
            p.locator("#arquivos details:last-of-type input[type=file]").first.set_input_files(original)
            p.locator("details:last-of-type [data-anexar]").first.click()
            check=p.locator("#arquivos [data-original]").first
            expect(check).to_be_visible()
            with ZipFile(baixar("[data-zip]")) as z:
                assert len(z.namelist())==2
            check.check()
            with ZipFile(baixar("[data-zip]")) as z:
                assert len(z.namelist())==3 and z.read("Anexos externos/1-Exemplo.docx")==original.read_bytes()
            p.uncheck("[data-jcx]")
            with ZipFile(baixar("[data-zip]")) as z:
                assert z.namelist()==["Anexos externos/1-Exemplo.docx"]
            assert baixar('[data-baixar-original="1"]').read_bytes()==original.read_bytes()
            from scripts.validar_servico import validar as validar_servico
            validar_servico(p,url)
            from scripts import validar_historico
            validar_historico.validar(p,url,pasta)
            browser.close()
            print("Chromium, DOCX, PDF e ZIP conferidos.")
    finally:
        servidor.terminate()
        servidor.wait()
    validar_historico.recuperar(pasta)


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        validar(Path(tmp))
