"""Cada lote fixa uma seleção e uma única conferência do orçamento."""
from io import BytesIO
import json
import re
from zlib import error as ZlibError
from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED, ZIP_STORED

from defusedxml.ElementTree import fromstring
from sqlalchemy import select

from . import cadastros as c, documentos, exportacoes as exp, modelos as m, rascunhos as r
from .validacoes import chave_busca

MODELOS = {"classico":"JCX"}
FORMATOS = ("docx", "pdf")


def reservar(db, d, pedido, modelos):
    if not isinstance(modelos, list) or not modelos or any(x not in list(MODELOS) for x in modelos):
        raise ValueError("Selecione pelo menos um modelo válido.")
    selecao = ",".join(x for x in MODELOS if x in modelos)
    dados, modelo, assinatura = exp.confirmar(db, d, pedido)
    t = m.lote
    id = db.scalar(select(t.c.id).where(t.c.orcamento_id==d["id"], t.c.assinatura==assinatura,
                                        t.c.modelos==selecao))
    if not id:
        id = db.execute(t.insert().values(orcamento_id=d["id"], assinatura=assinatura,
                        dados=json.loads(json.dumps(dados, default=str)), modelos=selecao,
                        criada_em=c.agora())).inserted_primary_key[0]
    return id, modelo


def chave(lote, layout):
    # Compatibilidade com as assinaturas imutáveis da etapa 4.
    assinatura = lote["assinatura"]
    return assinatura if layout=="classico" else assinatura+"-"+layout


def arquivos(db, lote):
    t = m.exportacao.c
    chaves = {x:chave(lote,x) for x in lote["modelos"].split(",")}
    consulta = select(t.id,t.assinatura,t.pasta,t.hash_docx,t.hash_pdf).where(
        t.orcamento_id==lote["orcamento_id"], t.assinatura.in_(list(chaves.values())))
    registros = {x["assinatura"]:x for x in db.execute(consulta).mappings()}
    return {x:registros.get(k) for x,k in chaves.items()}


def historico(db, id):
    t = m.lote.c
    a = m.anexo.c
    for lote in db.execute(select(m.lote).where(t.orcamento_id==id).order_by(t.id.desc())).mappings():
        linhas = arquivos(db,lote)
        anexos = db.execute(select(a.id,a.nome,a.fornecedor).where(a.lote_id==lote.id).order_by(a.id)).mappings().all()
        prontos = sum(1 for v in linhas.values() if v for f in FORMATOS if v["hash_"+f])
        yield dict(id=lote.id, criada_em=lote.criada_em, versao=lote.dados["versao"],
                   repetir=any((x in MODELOS or a) and (not a or not a.hash_pdf) for x,a in linhas.items()),
                   linhas=linhas, anexos=anexos, prontos=prontos, total=2*len(linhas))


def gerar(engine, numero, layout):
    with engine.connect() as db:
        lote = c.consultar(db,m.lote,numero)
    if layout not in lote["modelos"].split(","):
        raise ValueError("Modelo fora deste lote.")
    with exp.exclusivo(lote["orcamento_id"]):
        try:
            with engine.begin() as db:
                arquivo = arquivos(db,lote)[layout]
                if arquivo:
                    id = arquivo.id
                else:
                    if layout not in MODELOS:
                        raise ValueError("Modelo histórico indisponível para novas gerações.")
                    dados = lote["dados"]
                    modelo = documentos.modelo(bool(dados.get("servico")))
                    if exp.resumo(modelo)!=dados["modelo_sha256"]:
                        raise ValueError("Restaure o modelo desta conferência ou faça nova revisão.")
                    id = exp.persistir(db,dados,modelo,chave(lote,layout),layout)
        except ValueError:
            with engine.begin() as db:
                r._evento(db,lote["orcamento_id"],"falha_docx",None,{},dict(lote=numero,layout=layout))
            raise
        return exp.converter(engine,id)


def nome(dados):
    unidade = re.sub("[^a-zA-Z0-9]+","-",chave_busca(dados["nome"]))[:48].strip("-")
    empresa = dados.get("modelo","JCX") if "layout" in dados else "JCX"
    if dados.get("servico"):
        empresa = "JCX-Servico"
    return f'{empresa}-{dados["orcamento"]}-v{dados["versao"]}-{dados["data"]}-{unidade}'


def validar_anexo(nome, conteudo):
    if (not re.fullmatch(r"[\w-][\w .()-]{0,110}\.(pdf|docx)",nome,re.I) or ".." in nome
            or not 0 < len(conteudo) <= 4*1024**2):
        raise ValueError("Use nome simples e PDF ou DOCX de até 4 MiB.")
    if nome.lower().endswith(".pdf"):
        if re.match(rb"%PDF-\d\.\d",conteudo) and conteudo.rstrip().endswith(b"%%EOF"):
            return
    else:
        try:
            with ZipFile(BytesIO(conteudo)) as z:
                if (sum(x.file_size for x in z.infolist()) <= 32*1024**2
                        and all(x.compress_type in (ZIP_STORED,ZIP_DEFLATED) and
                                not x.filename.lower().endswith("vbaproject.bin") for x in z.infolist())
                        and b"wordprocessingml.document.main+xml" in z.read("[Content_Types].xml")
                        and fromstring(z.read("word/document.xml"), forbid_dtd=True).tag ==
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}document"
                        and z.testzip() is None):
                    return
        except (ZlibError, KeyError, BadZipFile, RuntimeError, ValueError, SyntaxError, OSError):
            pass
    raise ValueError("Conteúdo incompatível com o formato do anexo.")


def anexar(db, numero, nome, conteudo):
    validar_anexo(nome,conteudo)
    lote = c.consultar(db,m.lote,numero)
    id = db.execute(m.anexo.insert().values(lote_id=numero,nome=nome,conteudo=conteudo,
                                             sha256=exp.resumo(conteudo))).inserted_primary_key[0]
    r._evento(db,lote["orcamento_id"],"anexo_externo",None,{},dict(lote=numero,anexo=id))
    return {"id":id}


def original(db, numero, id):
    a = c.consultar(db,m.anexo,id)
    if a["lote_id"]!=numero or exp.resumo(a["conteudo"])!=a["sha256"]:
        raise ValueError("Anexo inválido para esta versão.")
    return a


def pacote(db, numero, pedido):
    lote = c.consultar(db,m.lote,numero)
    formato = pedido.get("formato","ambos")
    ids = pedido.get("anexos",[])
    if (formato not in (*FORMATOS,"ambos") or not isinstance(ids,list)
            or len(ids)>10 or any(type(i)!=int for i in ids) or len(set(ids))!=len(ids)):
        raise ValueError("Confira o formato e selecione até dez anexos distintos.")
    formatos = FORMATOS if formato=="ambos" else (formato,)
    base = nome(lote["dados"])+f"-lote-{numero}"
    saida = BytesIO()
    incluidos = []
    parcial = False
    with ZipFile(saida,"w",ZIP_DEFLATED) as z:
        documentos = {} if pedido.get("jcx") is False else arquivos(db,lote)
        for layout, arquivo in documentos.items():
            for f in formatos:
                if not arquivo or not arquivo["hash_"+f]:
                    if pedido.get("parcial") is not True:
                        raise ValueError("Lote incompleto. Escolha Baixar disponíveis.")
                    parcial = True
                    continue
                z.writestr(f"{layout}/{base}-{layout}.{f}",exp.ler(arquivo,f))
                incluidos.append(f"{arquivo.id}.{f}")
        if not incluidos and not ids:
            raise ValueError("Nenhum arquivo pronto no formato escolhido.")
        for id in ids:
            a = original(db,numero,id)
            pasta = "Anexos externos/"
            if a["fornecedor"]:
                pasta += a["fornecedor"]+"/"
            z.writestr(f'{pasta}{id}-{a["nome"]}',a["conteudo"])
    r._evento(db,lote["orcamento_id"],"download_zip",None,{},
              dict(lote=numero,arquivos=incluidos,anexos=ids))
    return base+("-parcial" if parcial else "")+".zip", saida.getvalue()
