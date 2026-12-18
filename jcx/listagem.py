from datetime import timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select

from . import modelos as m
from .validacoes import dinheiro


def brasilia(instante):
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=timezone.utc)
    return instante.astimezone(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")


def listar(db, notas):
    d, i, e = m.documento.c, m.item.c, m.escola.c
    consulta = (select(d.id, d.tipo, d.versao, d.atualizado_em, m.cliente.c.nome,
                       e.nome.label("escola"), e.designacao, i.total, m.servico.c.valor.label("servico_valor"), m.servico.c.nome.label("avulso"))
                .select_from(m.documento).outerjoin(m.cliente, d.cliente_id == m.cliente.c.id)
                .outerjoin(m.escola, d.escola_id == e.id).outerjoin(m.item, d.id == i.documento_id)
                .outerjoin(m.servico,d.id==m.servico.c.documento_id)
                .where(d.arquivado.is_(False), d.tipo == "NFE" if notas else d.tipo != "NFE")
                .order_by(d.atualizado_em.desc(), d.id.desc()))
    docs = {}
    for linha in db.execute(consulta).mappings():
        if linha.id not in docs:
            docs[linha.id] = dict(linha, valor=0, data=brasilia(linha.atualizado_em))
        doc = docs[linha.id]
        if linha.total is None:
            doc["valor"] = None
        elif doc["valor"] is not None:
            doc["valor"] += linha.total
    for doc in docs.values():
        if doc["tipo"]=="ORC_SERVICO" and doc["avulso"] is not None:
            doc["nome"]=doc["nome"] or doc["avulso"]
            doc["valor"]=doc["servico_valor"]
        if doc["valor"] is not None:
            doc["valor"] = dinheiro(doc["valor"])
    return list(docs.values())
