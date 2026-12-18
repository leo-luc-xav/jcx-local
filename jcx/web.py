"""Interface local. Operações de escrita usam uma transação por requisição."""

import re
import secrets
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError

from . import cadastros as c, modelos as m, rascunhos as r
from . import acervo, historico, web_historico
from . import ajuste, conferencia, consultas, importacao as imp
from .banco import conectar
from . import orcamentos as orc, exportacoes as exp, lotes, servicos, nfse
from .listagem import brasilia
from .listagem import listar
from .validacoes import dinheiro, centavos

PASTA = Path(__file__).parent
paginas = Jinja2Templates(directory=PASTA / "templates")


def real(valor):
    if valor is None:
        return "—"
    return "R$ " + format(valor, ",.2f").translate(str.maketrans(".,", ",."))


paginas.env.filters["real"] = real
paginas.env.filters["brasilia"] = brasilia
TIPOS = {"NFE": "Venda", "ORC_VENDA": "Orçamento de venda", "ORC_SERVICO": "Orçamento de serviço"}
CAD = {"cliente": c.salvar_cliente, "escola": c.salvar_escola, "empresa": c.salvar_empresa}
LIMITE = 4 * 1024 * 1024


def erro(msg, status=422):
    return JSONResponse({"detail": msg}, status)


def estado(db, id):
    d = r.carregar(db, id)
    for linha in d["itens"]:
        for k in ("unitario", "total", "quantidade"):
            if linha[k] is not None:
                linha[k] = str(linha[k])
    if d["tipo"]=="ORC_SERVICO":
        f = servicos.ficha(db,d)
        d["nfse"] = servicos.origem(db,f)
        d["valor_servico"] = dinheiro(f["valor"]) if f["valor"] is not None else None
        if d["nfse"]:
            bruto=d["nfse"]["valor"]
            d["valor_original"]=dinheiro(bruto) if bruto is not None else None
        f["valor"] = "" if f["valor"] is None else str(dinheiro(f["valor"])).replace(".",",")
        d["servico"] = f
    d["informacoes"] = r.adicionais(db, id)
    for k in ("cliente", "escola"):
        ref = d[k + "_id"]
        d[k] = c.consultar(db, getattr(m, k), ref) if ref else None
    return d


def conferir(db, id, dados):
    d = r.carregar(db, id)
    if d["arquivado"] or dados.get("versao") != d["versao"] or type(dados.get("versao")) != int:
        raise HTTPException(409, "Conflito de versão. Outra aba alterou ou arquivou o rascunho.")
    return d


def criar_app(engine=None):
    ciclo = web_historico.ciclo if engine is None else None
    engine = engine if engine is not None else conectar()
    app = FastAPI(lifespan=ciclo,openapi_url=None, docs_url=None, redoc_url=None)
    token = secrets.token_hex(32)
    web_historico.instalar(app,engine,paginas,token)
    app.mount("/static", StaticFiles(directory=PASTA / "static"))

    @app.middleware("http")
    async def proteger(request, call_next):
        h = request.headers
        host = h.get("host", "")
        if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:[0-9]{1,5})?", host):
            return erro("Host inválido", 400)
        if request.method not in ("GET", "HEAD"):
            if (h.get("origin") != "http://" + host or
                    not secrets.compare_digest(h.get("x-csrf", "").encode(), token.encode())):
                return erro("Sessão inválida. Recarregue a página.", 403)
            tamanho = h.get("content-length", "")
            if not tamanho.isdecimal() or len(tamanho) > 9 or int(tamanho) > LIMITE or "transfer-encoding" in h:
                return erro("Envie no máximo 4 MiB.", 413)
        resp = await call_next(request)
        resp.headers["Cache-Control"] = "no-store"
        resp.headers["Content-Security-Policy"] = ("default-src 'self'; object-src 'none'; "
                                                   "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    @app.exception_handler(OSError)
    async def falha_arquivo(request,exc):
        return erro("Não foi possível acessar os arquivos. Confira espaço, permissões e operações simultâneas.",503)

    @app.exception_handler(ValueError)
    async def invalido(request, exc):
        return erro(str(exc))

    @app.exception_handler(IntegrityError)
    async def duplicado(request, exc):
        coluna = str(exc.orig).split(".")[-1]
        return erro({"documento": "Documento já cadastrado", "cnpj": "CNPJ já cadastrado",
                     "designacao": "Designação já cadastrada", "cec_id": "CEC já vinculado"}.get(
                         coluna, "Verifique os vínculos e os dados duplicados."))

    @app.exception_handler(OperationalError)
    async def ocupado(request, exc):
        return erro("Banco indisponível. Tente novamente.", 503)

    @app.get("/")
    def inicio(request: Request, area: str = "notas", id: int | None = None,
               ficha: str = "cliente", q: str = "", cec: int | None = None, situacao: str = "rascunhos"):
        if area not in ("notas", "orcamentos", "cadastros") or ficha not in CAD:
            raise HTTPException(404)
        with engine.connect() as db:
            d = estado(db, id) if id and area != "cadastros" else None
            if d and d["arquivado"]:
                raise HTTPException(404, "Rascunho arquivado")
            if d:
                area = "notas" if d["tipo"] == "NFE" else "orcamentos"
            if situacao not in ("rascunhos", "todas"):
                raise HTTPException(404)
            lista = listar(db, area == "notas") if not d and area != "cadastros" else []
            clientes = c.buscar_clientes(db) if d or ficha == "escola" else []
            escolas = c.buscar_escolas(db) if d else []
            documentos_cec = {x["id"]: x["documento"] for x in clientes if x["papel"] == "CEC"}
            for escola in escolas:
                escola["cnpj_cec"] = documentos_cec.get(escola["cec_id"], "")
            registros, registro = [], {}
            vinculo = origem = None
            if area == "cadastros":
                if ficha == "empresa":
                    registro = db.execute(select(m.empresa)).mappings().first() or {"porte": "ME", "regime": "Simples Nacional"}
                else:
                    registros = (c.buscar_clientes if ficha == "cliente" else c.buscar_escolas)(db, q)
                    if id:
                        registro = c.consultar(db, getattr(m, ficha), id)
                    if ficha == "cliente" and registro.get("papel") == "CEC":
                        vinculo = db.scalar(select(m.escola.c.id).where(m.escola.c.cec_id == id))
                    if ficha == "escola" and cec and not id:
                        origem = c.consultar(db, m.cliente, cec)
                        registro = consultas.proposta(origem)
            return paginas.TemplateResponse(request, "inicio.html", dict(
                orc=orc.painel(db,d) if d and d["tipo"]!="NFE" else None,
                vinculo=vinculo, origem=origem, situacao=situacao,
                csrf=token, area=area, ficha=ficha, registros=registros, registro=registro, q=q,
                clientes=clientes, escolas=escolas, d=d, tipos=TIPOS, lista=lista))

    def conferir_venda(db, id):
        d = r.carregar(db, id)
        if d["tipo"] != "NFE" or d["arquivado"]:
            raise HTTPException(404)
        for k in ("cliente", "escola"):
            ref = d[k + "_id"]
            d[k] = c.consultar(db, getattr(m, k), ref) if ref else None
        d["informacoes"] = r.adicionais(db, id)
        empresa = db.execute(select(m.empresa)).mappings().first()
        return d, empresa, conferencia.assinatura(d, empresa)

    @app.get("/conferir/{id}")
    def validar(id: int):
        with engine.connect() as db:
            d, empresa, chave = conferir_venda(db, id)
            erros, avisos, _ = conferencia.validar(d, empresa)
            similares,alerta=historico.semelhantes(db,d,chave)
            return dict(erros=erros, avisos=avisos, versao=d["versao"], chave=chave,
                        similares=similares,alerta=alerta)

    @app.post("/distinta/{id}")
    def confirmar_distinta(id:int,dados:dict):
        with engine.begin() as db:
            conferir(db,id,dados)
            d,_,chave=conferir_venda(db,id)
            similares,alerta=historico.semelhantes(db,d,chave)
            if not alerta or dados.get("alerta")!=alerta or dados.get("confirmar") is not True:
                raise ValueError("Confira a venda novamente.")
            r._evento(db,id,"venda_distinta",None,{},dict(chave=alerta,versao=d["versao"],
                      referencias=[[x["tipo"],x["id"]] for x in similares]))
            return {"ok":True}

    @app.get("/previa/{id}/{chave}")
    def previa(request: Request, id: int, chave: str):
        with engine.connect() as db:
            d, empresa, atual = conferir_venda(db, id)
            if historico.semelhantes(db,d,atual)[1]:
                return erro("Confira as vendas semelhantes antes de prosseguir.",409)
            if chave != atual:
                return erro("Prévia desatualizada. Volte ao editor e confira novamente.", 409)
            erros, avisos, soma = conferencia.validar(d, empresa)
            return paginas.TemplateResponse(request, "previa.html", dict(
                d=d, empresa=empresa, erros=erros, avisos=avisos, soma=dinheiro(soma), chave=chave))

    @app.get("/rapido/{tipo}")
    def rapido(request: Request, tipo: str, contexto: str = ""):
        if tipo not in ("cliente", "escola"):
            raise HTTPException(404)
        registro = {}
        if tipo == "cliente":
            registro = {"natureza": "PF" if contexto == "PF" else "PJ",
                        "papel": contexto if contexto in ("MUNICIPIO", "CEC") else "COMUM"}
        with engine.connect() as db:
            return paginas.TemplateResponse(request, "ficha.html", dict(
                ficha=tipo, registro=registro, clientes=c.buscar_clientes(db), rapido=True))

    @app.post("/consulta/{tipo}")
    def consulta(tipo: str, dados: dict):
        return consultas.consultar(engine, tipo, dados.get("valor"), dados.get("id"))

    @app.post("/cadastro/{tipo}")
    def cadastro(tipo: str, dados: dict):
        if tipo not in CAD:
            raise HTTPException(404)
        if dados.get("cep") is not None:
            dados["cep"] = consultas.cep(dados["cep"])
        with engine.begin() as db:
            if tipo == "empresa" and not dados.get("id") and db.scalar(select(m.empresa.c.id)):
                raise ValueError("Empresa já cadastrada. Reabra a ficha para editar.")
            id = CAD[tipo](db, **dados)
            registro = c.consultar(db, getattr(m, tipo), id)
            if tipo == "escola" and registro["cec_id"]:
                registro["cnpj_cec"] = c.consultar(db, m.cliente, registro["cec_id"])["documento"]
            return {"id": id, **{k: registro.get(k) for k in (
                "nome", "ativo", "natureza", "papel", "documento", "designacao",
                "bairro", "cre", "cnpj_cec", "fantasia")}}

    @app.post("/tabela/{formato}")
    async def tabela(request: Request, formato: str, aba: str | None = None):
        return await run_in_threadpool(imp.ler, await request.body(), formato, aba)

    @app.post("/revisar")
    def revisar(dados: dict):
        itens, erros, ignorados = imp.revisar(dados, dados.get("tipo")=="ORC_VENDA")
        return {"quantidade": len(itens), "erros": erros, "ignorados": ignorados}

    @app.post("/notas/importar")
    async def importar_nota(request: Request):
        xml=await request.body()
        with engine.begin() as db:
            if acervo.ler(xml)[0]!="venda":
                raise ValueError("Escolha NF-e de mercadorias.")
            resultado=acervo.analisar(db,xml,True,request.query_params.get("preservar")=="true")
            if resultado["tipo"]!="venda":
                raise ValueError("Escolha NF-e de mercadorias.")
            return resultado

    @app.get("/notas")
    def notas():
        with engine.connect() as db:
            return [dict(id=id, numero=n["numero"], serie=n["serie"], data=n["data"],
                         escola=n["escola"], designacao=n["designacao"], total=n["total"])
                    for id,n in db.execute(select(m.nota_local.c.id, m.nota_local.c.resumo)
                                           .order_by(m.nota_local.c.id.desc()))]

    @app.get("/notas/{id}")
    def detalhe(id: int):
        with engine.connect() as db:
            n, cliente, escola, avisos = orc.revisar(db,id)
            def ficha(x):
                return x["nome"]+" · "+orc.endereco(x) if x else "Sem vínculo"
            return dict(nota=n, cliente=ficha(cliente), escola=ficha(escola), avisos=avisos)

    @app.post("/notas/{id}/orcamento")
    def da_nota(id: int, dados: dict):
        if dados.get("confirmar") is not True:
            raise ValueError("Confira a nota antes de criar o orçamento")
        with engine.begin() as db:
            return {"id": orc.criar_da_nota(db,id)}

    @app.get("/nfse")
    def acervo_servicos():
        with engine.connect() as db:
            return [dict(id=x.id,nota=x.resumo) for x in db.execute(select(m.nfse).order_by(m.nfse.c.id.desc()))]

    @app.post("/nfse/previa")
    async def previa_servico(request: Request):
        return await run_in_threadpool(nfse.ler,await request.body())

    @app.post("/nfse/importar")
    async def importar_servico(request: Request, confirmar: bool=False):
        if not confirmar:
            raise ValueError("Confirme a leitura da NFS-e.")
        def criar(xml):
            nota = nfse.ler(xml)
            with engine.begin() as db:
                numero = acervo.analisar(db,xml,True,request.query_params.get("preservar")=="true")["id"]
                return dict(id=servicos.criar(db,numero),nfse=numero)
        return await run_in_threadpool(criar,await request.body())

    @app.post("/nfse/{numero}/orcamento")
    def da_nfse(numero: int, dados: dict):
        if dados.get("confirmar") is not True:
            raise ValueError("Confira a NFS-e.")
        with engine.begin() as db:
            return dict(id=servicos.criar(db,numero))

    @app.post("/novo")
    def novo(dados: dict):
        with engine.begin() as db:
            tipo = dados.get("tipo", "NFE")
            return {"id": r.criar(db, tipo)}

    @app.post("/orcamentos/{id}/revisao")
    def revisao(id: int, dados: dict):
        with engine.connect() as db:
            d = conferir(db,id,dados)
            snap, _, assinatura = exp.preparar(db,d,dados.get("avulso"))
            return dict(descricao=snap.get("descricao"), observacoes=snap["adicionais"], assinatura=assinatura, nome=snap["nome"], endereco=snap["endereco"],
                        avulso=snap["avulso"], data="/".join(reversed(snap["data"].split("-"))),
                        total=real(dinheiro(snap["total"])), avisos=snap["avisos"],
                        itens=[dict(codigo=x["codigo"], descricao=x["descricao"],
                                    quantidade=str(x["quantidade"]), preco=real(dinheiro(x["unitario"])),
                                    subtotal=real(dinheiro(x["total"]))) for x in snap["itens"]])

    @app.post("/orcamentos/{id}/txt")
    def baixar_txt(id: int, dados: dict):
        with engine.begin() as db:
            snap, _, _ = exp.confirmar(db,conferir(db,id,dados),dados)
            conteudo = servicos.texto(snap)
            r._evento(db,id,"download",None,{},dict(formato="txt",versao=snap["versao"]))
        return Response(conteudo,media_type="text/plain",headers={
            "Content-Disposition":f'attachment; filename="{lotes.nome(snap)}.txt"'})

    @app.post("/orcamentos/{id}/csv")
    def baixar_csv(id: int, dados: dict):
        with engine.begin() as db:
            snap, _, _ = exp.confirmar(db,conferir(db,id,dados),dados)
            conteudo = exp.documentos.orcamento_csv(snap)
            r._evento(db,id,"download",None,{},dict(formato="csv",versao=snap["versao"]))
        return Response(conteudo,media_type="text/csv",headers={
            "Content-Disposition":f'attachment; filename="{lotes.nome(snap)}.csv"'})

    @app.post("/orcamentos/{id}/exportar")
    def exportar(id: int, dados: dict):
        with exp.exclusivo(id):
            with engine.begin() as db:
                lote, modelo = lotes.reservar(db,conferir(db,id,dados),dados,["classico"])
                v = c.consultar(db,m.lote,lote)
                numero = exp.persistir(db,v["dados"],modelo,v["assinatura"])
            return exp.converter(engine,numero)

    @app.post("/orcamentos/{id}/lotes")
    def reservar(id: int, dados: dict):
        with exp.exclusivo(id), engine.begin() as db:
            numero, _ = lotes.reservar(db,conferir(db,id,dados),dados,dados.get("modelos"))
            return {"id":numero}

    @app.post("/lotes/{numero}/gerar/{layout}")
    def gerar(numero: int, layout: str):
        return lotes.gerar(engine,numero,layout)

    @app.post("/lotes/{numero}/anexos")
    async def anexo(numero: int, nome: str, request: Request):
        def salvar(conteudo):
            with engine.begin() as db:
                return lotes.anexar(db,numero,nome,conteudo)
        return await run_in_threadpool(salvar,await request.body())

    @app.post("/lotes/{numero}/anexos/{id}/baixar")
    def baixar_original(numero: int, id: int):
        from urllib.parse import quote
        with engine.begin() as db:
            lote = c.consultar(db,m.lote,numero)
            a = lotes.original(db,numero,id)
            r._evento(db,lote["orcamento_id"],"download_anexo",None,{},dict(lote=numero,anexo=id))
        nome = quote(a["nome"])
        return Response(a["conteudo"],media_type="application/octet-stream",headers={
            "Content-Disposition":f"attachment; filename*=UTF-8''{nome}"})

    @app.post("/lotes/{numero}/zip")
    def pacote(numero: int, dados: dict):
        with engine.begin() as db:
            nome, conteudo = lotes.pacote(db,numero,dados)
        return Response(conteudo,media_type="application/zip",headers={
            "Content-Disposition":f'attachment; filename="{nome}"'})

    @app.post("/versoes/{numero}/converter")
    def repetir(numero: int):
        with engine.connect() as db:
            id = c.consultar(db,m.exportacao,numero)["orcamento_id"]
        with exp.exclusivo(id):
            return exp.converter(engine,numero)

    @app.post("/versoes/{numero}/baixar/{formato}")
    def download(numero: int, formato: str):
        with engine.begin() as db:
            registro = c.consultar(db,m.exportacao,numero)
            conteudo = (servicos.texto(registro["dados"]) if formato=="txt" else
                        exp.documentos.orcamento_csv(registro["dados"]) if formato=="csv"
                        else exp.ler(registro,formato))
            r._evento(db,registro["orcamento_id"],"download",None,{},
                      {"exportacao":numero,"formato":formato})
        mime = ("text/plain" if formato=="txt" else "text/csv" if formato=="csv" else "application/pdf" if formato=="pdf" else
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        return Response(conteudo,media_type=mime,headers={
            "Content-Disposition":f'attachment; filename="{lotes.nome(registro["dados"])}-{registro["dados"].get("layout","classico")}-{numero}.{formato}"'})

    @app.post("/documento/{id}/{acao}")
    def operar(id: int, acao: str, dados: dict):
        with engine.begin() as db:
            d = conferir(db, id, dados)
            if acao in ("simular", "ajustar", "desfazer") and d["tipo"] == "NFE":
                if acao == "simular":
                    resultado = ajuste.calcular(d, centavos(imp.preco(dados.get("alvo"))))
                    return dict(aviso=resultado["aviso"],
                                alternativas=[str(dinheiro(x)) for x in resultado["alternativas"]],
                                original=real(dinheiro(resultado["original"])),
                                alvo=real(dinheiro(resultado["alvo"])),
                                precos=[str(dinheiro(x)) for x in resultado["precos"] or []])
                if dados.get("confirmar") is not True:
                    raise ValueError("Confirme a operação")
                if acao == "ajustar":
                    if dados.get("revisado") is not True:
                        raise ValueError("Revise os preços fixados antes de confirmar")
                    ajuste.aplicar(db, d, centavos(imp.preco(dados.get("alvo"))))
                else:
                    ajuste.desfazer(db, d)
                return estado(db, id)
            if acao == "venda" and dados.get("confirmar") is True:
                return {"id": orc.converter(db,d)}
            if acao == "duplicar":
                novo_id = r.duplicar(db,id)
                if d["tipo"]=="ORC_SERVICO":
                    copia = servicos.ficha(db,d)
                    copia.update(documento_id=novo_id,data=orc.data_criacao(r.carregar(db,novo_id)).isoformat())
                    db.execute(m.servico.insert().values(**copia))
                return {"id":novo_id}
            if acao == "arquivar" and dados.get("confirmar") is True:
                r.arquivar(db, id)
                return {"ok": True}
            if acao == "importar" and d["tipo"] != "ORC_SERVICO":
                if dados.get("confirmar") is not True or dados.get("modo") not in ("somar", "trocar"):
                    raise ValueError("Confirme a importação")
                itens, erros, _ = imp.revisar(dados, d["tipo"]=="ORC_VENDA")
                if erros:
                    raise ValueError(erros[0])
                if dados["modo"] == "somar":
                    itens = d["itens"] + itens
                if len(itens) > imp.LINHAS:
                    raise ValueError("Limite de 1000 itens")
                nova = r.salvar(db, id, versao=d["versao"], itens=itens)
                if nova != d["versao"]:
                    r._evento(db, id, "importacao", None, {"versao": d["versao"]},
                              {"versao": nova, "modo": dados["modo"]})
                return estado(db, id)
            if acao == "salvar":
                patch = {k: dados[k] for k in r.CAMPOS if k in dados}
                if (dados.get("escola_id") == d["escola_id"] and dados.get("modalidade") == d["modalidade"]
                        and not dados.get("selecionou")):
                    patch.pop("escola_id", None)
                if "itens" in dados:
                    patch["itens"] = imp.linhas(dados["itens"])
                    if "ordem" in dados:
                        patch["ordem"] = dados["ordem"]
                nova = r.salvar(db, id, versao=d["versao"], **patch)
                if d["tipo"]=="ORC_SERVICO" and "servico" in dados:
                    servicos.salvar(db,d,dados["servico"],nova)
                return estado(db, id)
            raise HTTPException(400, "Operação inválida ou sem confirmação")

    return app
