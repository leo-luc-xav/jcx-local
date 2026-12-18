"""Versões imutáveis e conversão recuperável no servidor local de um processo."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
from threading import Lock
from uuid import uuid4

from sqlalchemy import select

from . import cadastros as c, documentos, modelos as m, orcamentos as o, rascunhos as r
from .config import RAIZ

TRAVAS = [Lock() for _ in range(32)]


@contextmanager
def exclusivo(id):
    trava = TRAVAS[id % len(TRAVAS)]
    if not trava.acquire(blocking=False):
        raise ValueError("Uma geração está em andamento. Aguarde e consulte as versões.")
    try:
        yield
    finally:
        trava.release()


def raiz():
    return Path(os.getenv("JCX_EXPORTACOES", RAIZ/"privado/exportacoes")).expanduser().resolve()


def caminho(pasta, formato):
    base = raiz()
    arquivo = base/pasta/("orcamento."+formato)
    if formato not in ("docx","pdf") or not arquivo.resolve().is_relative_to(base):
        raise ValueError("Caminho de exportação inválido.")
    return arquivo


def diretorio(dados):
    escola = dados["escola"]
    if escola:
        nome = re.sub(r"[^\w -]+"," ",escola["nome"]).strip()[:48]
        unidade = escola["designacao"]+"-"+nome
    elif dados["origem"].get("designacao"):
        unidade = dados["origem"]["designacao"]+"-XML"
    elif (dados["cliente"] and dados["cliente"]["natureza"]=="PF") or dados["origem"].get("natureza")=="PF":
        unidade = "CPF-sem-escola"
    else:
        unidade = "Avulsos"
    tipo = "Serviço" if dados.get("servico") else "Venda"
    return (f'{dados["data"][:4]}/{unidade}/{tipo}/Orcamento-{dados["orcamento"]}/'
            f'v{dados["versao"]}-{uuid4().hex}')


def resumo(binario):
    return hashlib.sha256(binario).hexdigest()


def gravar(arquivo, conteudo):
    arquivo.parent.mkdir(mode=0o700, parents=True,exist_ok=True)
    # Publicação sem sobrescrita. Um arquivo incompleto não vira versão válida.
    temp = arquivo.with_name(uuid4().hex+".tmp")
    try:
        with temp.open("xb") as f:
            f.write(conteudo)
        os.link(temp,arquivo)
    finally:
        temp.unlink(missing_ok=True)


def ler(versao, formato):
    if formato not in ("docx","pdf") or not versao["hash_"+formato]:
        raise ValueError("Formato ainda indisponível para esta versão.")
    try:
        dados = caminho(versao["pasta"],formato).read_bytes()
    except OSError:
        raise ValueError("Arquivo indisponível. Confira a pasta configurada.") from None
    if resumo(dados) != versao["hash_"+formato]:
        raise ValueError("Arquivo alterado fora do sistema. Preserve o original.")
    return dados


def preparar(db, d, avulso):
    from . import servicos
    dados = servicos.preparar(db,d) if d["tipo"]=="ORC_SERVICO" else o.preparar(db,d,avulso)
    modelo = documentos.modelo(bool(dados.get("servico")))
    dados["modelo_sha256"] = resumo(modelo)
    return dados,modelo,o.assinatura(dados)


def confirmar(db, d, pedido):
    dados,modelo,assinatura = preparar(db,d,pedido.get("avulso"))
    if pedido.get("confirmar") is not True or pedido.get("assinatura") != assinatura:
        raise ValueError("Os dados mudaram ou não foram confirmados. Revise a prévia.")
    if not dados["nome"] or not dados["endereco"]:
        raise ValueError("Confirme nome e endereço para o orçamento avulso.")
    return dados, modelo, assinatura


def persistir(db, dados, modelo, assinatura, layout="classico"):
    d = {"id":dados["orcamento"], "versao":dados["versao"]}
    t = m.exportacao
    existente = db.scalar(select(t.c.id).where(t.c.orcamento_id==d["id"],t.c.assinatura==assinatura))
    if existente:
        return existente
    try:
        docx = documentos.renderizar(modelo,dados)
    except (TypeError,OverflowError) as exc:
        raise ValueError("Não foi possível preencher o modelo. Confira o modelo e os textos.") from exc
    pasta = diretorio(dados)+"/"+layout
    id = db.execute(t.insert().values(orcamento_id=d["id"],versao=d["versao"],
                    assinatura=assinatura, dados=json.loads(json.dumps(dict(dados,layout=layout),default=str)),
                    criada_em=c.agora(),pasta=pasta,hash_docx=resumo(docx))).inserted_primary_key[0]
    r._evento(db,d["id"],"geracao_docx",None,{},{"exportacao":id,"versao":d["versao"],"layout":layout})
    try:
        gravar(caminho(pasta,"docx"),docx)
    except OSError:
        raise ValueError("Não foi possível gravar o DOCX. Confira JCX_EXPORTACOES e as permissões.") from None
    return id


def converter(engine, id):
    with engine.connect() as db:
        registro = c.consultar(db,m.exportacao,id)
    if registro["hash_pdf"]:
        ler(registro,"pdf")
        return {"id":id,"pdf":True}
    docx = ler(registro,"docx")
    arquivo = caminho(registro["pasta"],"pdf")
    try:
        pdf = documentos.converter_pdf(docx)
        gravar(arquivo,pdf)
    except (ValueError,OSError) as exc:
        with engine.begin() as db:
            r._evento(db,registro["orcamento_id"],"falha_pdf",None,{},{"exportacao":id})
        mensagem = str(exc) if isinstance(exc,ValueError) else "Confira a pasta de exportação."
        return {"id":id,"pdf":False,"aviso":"DOCX preservado. "+mensagem}
    with engine.begin() as db:
        t = m.exportacao
        db.execute(t.update().where(t.c.id==id,t.c.hash_pdf.is_(None)).values(hash_pdf=resumo(pdf)))
        r._evento(db,registro["orcamento_id"],"geracao_pdf",None,{},{"exportacao":id})
    return {"id":id,"pdf":True}
