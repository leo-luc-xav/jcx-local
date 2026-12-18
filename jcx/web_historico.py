"""Rotas locais sob a mesma proteção de origem e CSRF da aplicação."""
import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import Request
from fastapi.responses import Response
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select

from . import acervo, backup, historico, lotes, modelos as m, rascunhos as r
from .config import caminho_banco
from .validacoes import dinheiro


@asynccontextmanager
async def ciclo(app):
    async def agendar():
        while True:
            try:
                await run_in_threadpool(backup.diario)
            except Exception:
                # O serviço grava o erro no estado exibido nas configurações.
                pass
            await asyncio.sleep(3600)
    tarefa=asyncio.create_task(agendar())
    try:
        yield
    finally:
        tarefa.cancel()
        with suppress(asyncio.CancelledError):
            await tarefa


def instalar(app,engine,paginas,token):
    paginas.env.filters["centavos"]=lambda n:paginas.env.filters["real"](dinheiro(n)) if n is not None else "—"

    @app.get("/historico")
    def consultar(request:Request,doc:int|None=None):
        f=dict(request.query_params)
        if not f.get("pagina","1").isascii() or not f.get("pagina","1").isdigit() or len(f.get("pagina",""))>8:
            raise ValueError("Página inválida.")
        with engine.connect() as db:
            dados=historico.pesquisar(db,f)
            if doc:
                d=r.carregar(db,doc)
                eventos=r.historico(db,doc)
                link=db.execute(select(m.vinculo).where((m.vinculo.c.orcamento_id==doc)|(m.vinculo.c.venda_id==doc))).mappings().first()
                versoes=list(lotes.historico(db,doc))
                for v in versoes:
                    v["dados"]=db.scalar(select(m.lote.c.dados).where(m.lote.c.id==v["id"]))
                origem=db.scalar(select(m.servico.c.nfse_id).where(m.servico.c.documento_id==doc))
                dados.update(documento=d,eventos=eventos,versoes=versoes,link=link,origem=origem)
        return paginas.TemplateResponse(request,"historico.html",dict(dados,csrf=token,f=f,
            modos=acervo.MODOS,situacoes=acervo.SITUACOES,dias=historico.dias()))

    @app.post("/acervo/xml")
    async def importar(request:Request,confirmar:bool=False,preservar:bool=False,tipo:str="",id:int=0):
        def executar(xml):
            with engine.begin() as db:
                return acervo.analisar(db,xml,confirmar,preservar,(tipo,id) if id else None)
        return await run_in_threadpool(executar,await request.body())

    @app.post("/acervo/{tipo}/{id}/baixar")
    def download(tipo:str,id:int):
        with engine.connect() as db:
            xml=acervo.original(db,tipo,id)
        return Response(xml,media_type="application/octet-stream",headers={
            "Content-Disposition":f'attachment; filename="original-{tipo}-{id}.xml"'})

    @app.post("/acervo/{tipo}/{id}/resolver")
    def resolver(tipo:str,id:int,dados:dict):
        with engine.begin() as db:
            acervo.resolver(db,tipo,id,dados)
        return {"ok":True}

    @app.get("/configuracoes")
    def opcoes(request:Request):
        return paginas.TemplateResponse(request,"backup.html",dict(csrf=token,estado=backup.estado(),
            destino=backup.destino(),originais=backup.originais()))

    @app.post("/backup/{acao}")
    def copiar(acao:str,dados:dict):
        if Path(engine.url.database).resolve()!=caminho_banco().resolve():
            raise ValueError("Confira JCX_BANCO.")
        if acao=="conferir":
            return backup.conferir()[0]
        if acao=="auto":
            with backup.exclusivo():
                backup.registrar(auto=dados.get("auto") is True)
            backup.diario()
        elif acao=="criar":
            backup.criar()
        else:
            raise ValueError("Ação inválida.")
        return backup.estado()
