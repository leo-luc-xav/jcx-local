"""Persistência incremental. Cada operação usa a transação do chamador."""
import re

from sqlalchemy import select

from . import modelos as m
from .cadastros import agora, ativo, consultar
from .validacoes import MAXIMO, centavos, digitos, dinheiro, texto
from .vendas import destinatario, informacoes_escola

TIPOS = ("NFE", "ORC_VENDA", "ORC_SERVICO")
CAMPOS = ("modalidade", "cliente_id", "escola_id", "escola_manual", "adicionais")
TEXTOS = ("codigo", "descricao", "ncm", "unidade")


def _evento(db, id, tipo, autor, antes, depois):
    if autor is not None and not re.fullmatch(r"[\w .@-]{1,80}", autor):
        raise ValueError("Use um identificador de autor")
    db.execute(m.evento.insert().values(documento_id=id, instante=agora(), tipo=tipo,
                                        autor=autor, antes=antes, depois=depois))


def historico(db, id):
    e = m.evento.c
    return db.execute(select(m.evento).where(e.documento_id == id).order_by(e.id)).mappings().all()


def criar(db, tipo="NFE", autor=None, **campos):
    if tipo not in TIPOS:
        raise ValueError("Tipo inválido")
    instante = agora()
    id = db.execute(m.documento.insert().values(
        tipo=tipo, modalidade="MUNICIPAL", escola_manual="", adicionais="",
        versao=1, arquivado=False, criado_em=instante, atualizado_em=instante
    )).inserted_primary_key[0]
    _evento(db, id, "criacao", autor, {}, {"tipo": tipo})
    if campos:
        salvar(db, id, autor=autor, **campos)
    return id


def _itens(db, id):
    i = m.item.c
    consulta = select(m.item).where(i.documento_id == id).order_by(i.posicao)
    return [dict(r) for r in db.execute(consulta).mappings()]


def carregar(db, id):
    d = consultar(db, m.documento, id)
    d["itens"] = _itens(db, id)
    for linha in d["itens"]:
        for campo in ("unitario", "total"):
            if linha[campo] is not None:
                linha[campo] = dinheiro(linha[campo])
    return d


def _linha(posicao, item):
    if item.keys() - set(TEXTOS) - {"quantidade", "unitario", "total", "posicao", "documento_id", "id"}:
        raise ValueError("Campo de item desconhecido")
    linha = {k: texto(item[k], k) if item.get(k) is not None else None for k in TEXTOS}
    if linha["ncm"] is not None:
        digitos(linha["ncm"], 8, "NCM")
    q, preco = item.get("quantidade"), item.get("unitario")
    if q is not None and (type(q) is not int or not 0 < q <= MAXIMO):
        raise ValueError("Quantidade deve ser inteira positiva")
    u = None if preco is None else centavos(preco)
    total = None if q is None or u is None else q * u
    if total is not None and total > MAXIMO:
        raise ValueError("Total excede o limite de armazenamento")
    return dict(linha, quantidade=q, unitario=u, total=total, posicao=posicao)


def _selecao(db, d, patch):
    dados = {k: patch.get(k, d[k]) for k in CAMPOS}
    modo = dados["modalidade"]
    if modo != d["modalidade"]:
        dados["escola_manual"] = patch.get("escola_manual", "")
        if modo in ("PF", "DIRETA"):
            dados["escola_id"] = patch.get("escola_id")
            dados["cliente_id"] = patch.get("cliente_id")
    escola, cliente = dados["escola_id"], dados["cliente_id"]
    if escola != d["escola_id"] and "escola_manual" not in patch:
        dados["escola_manual"] = ""
    for chave in (escola, cliente):
        if chave is not None and (type(chave) is not int or not 0 < chave <= MAXIMO):
            raise ValueError("Identificador inválido")
    if modo in ("CEC", "MUNICIPAL"):
        cliente = destinatario(db, modo, escola)["id"] if escola is not None else None
        selecionou = modo != d["modalidade"] or "escola_id" in patch or "cliente_id" in patch
        if cliente != d["cliente_id"] and not selecionou:
            raise ValueError("Vínculo alterado. Selecione novamente a escola")
        if "cliente_id" in patch and patch["cliente_id"] != cliente:
            raise ValueError("Destinatário incompatível com a escola")
        dados["cliente_id"] = cliente
    elif modo == "PF" or (modo == "DIRETA" and d["tipo"] != "NFE"):
        if cliente is not None:
            destinatario(db, modo, escola, cliente)
        elif escola is not None:
            ativo(db, m.escola, escola)
    else:
        raise ValueError("Modalidade incompatível")
    if modo != "PF" and dados["escola_manual"]:
        raise ValueError("Escola manual permitida apenas para CPF")
    for k in ("adicionais", "escola_manual"):
        if not isinstance(dados[k], str):
            raise ValueError(f"{k} inválido")
        dados[k] = dados[k].strip()
    return dados


def adicionais(db, id):
    d = consultar(db, m.documento, id)
    if d["arquivado"]:
        copia = recuperar_snapshot(db, id)
        if copia is not None:
            return copia["informacoes"]
    escola = None
    if d["escola_id"] is not None and d["modalidade"] != "PF":
        escola = consultar(db, m.escola, d["escola_id"])
    return informacoes_escola(escola, d["adicionais"], d["escola_manual"])


def _atualizar(db, d, **dados):
    c = m.documento.c
    resultado = db.execute(m.documento.update().where(
        c.id == d["id"], c.versao == d["versao"], c.arquivado.is_(False)
    ).values(**dados, versao=d["versao"] + 1, atualizado_em=agora()))
    if not resultado.rowcount:
        raise ValueError("Rascunho arquivado ou versão desatualizada")


def _valores(linhas):
    return [{k: linha[k] for k in ("posicao", "quantidade", "unitario", "total")}
            for linha in linhas]


def salvar(db, id, *, itens=None, ordem=None, autor=None, versao=None, **patch):
    if patch.keys() - set(CAMPOS):
        raise ValueError("Campo de rascunho desconhecido")
    d = consultar(db, m.documento, id)
    if d["arquivado"] or (versao is not None and d["versao"] != versao):
        raise ValueError("Rascunho arquivado ou versão desatualizada")
    dados = _selecao(db, d, patch)
    mudancas = [k for k in CAMPOS if dados[k] != d[k]]
    anteriores, novas = [], []
    if itens is not None:
        anteriores = _itens(db, id)
        novas = [_linha(i, item) for i, item in enumerate(itens, 1)]
    originais = [{k: v for k, v in linha.items() if k not in ("id", "documento_id")}
                 for linha in anteriores]
    ids = [x["id"] for x in anteriores]
    if ordem is not None:
        if not isinstance(ordem, list) or len(ordem) != len(novas):
            raise ValueError("Ordem de itens inválida")
        mantidos = [v for v in ordem if v is not None]
        if (not all(type(v) is int and v in ids for v in mantidos)
                or len(set(mantidos)) != len(mantidos)):
            raise ValueError("Identidade de item inválida. Confira a versão.")
    reordenou = ordem is not None and ordem != ids
    if not mudancas and originais == novas and not reordenou:
        return d["versao"]
    _atualizar(db, d, **dados)
    for k in mudancas:
        tipo = {"cliente_id": "destinatario", "escola_id": "escola"}.get(k, k)
        # Texto livre não entra no histórico.
        if k in ("escola_manual", "adicionais"):
            _evento(db, id, tipo, autor, {"versao": d["versao"]}, {"versao": d["versao"] + 1})
        else:
            _evento(db, id, tipo, autor, {k: d[k]}, {k: dados[k]})
    if reordenou or originais != novas:
        _salvar_itens(db, d, anteriores, originais, novas, autor, ordem if reordenou else None)
    return d["versao"] + 1


def _salvar_itens(db, d, anteriores, originais, novas, autor, ordem):
    id = d["id"]
    if ordem is not None:
        # Deslocar primeiro evita colisão de UNIQUE(documento_id, posicao).
        i = m.item.c
        limite = max(len(anteriores), len(novas))
        db.execute(m.item.update().where(i.documento_id == id).values(posicao=i.posicao+limite))
        for chave, dados in zip(ordem, novas):
            if chave is None:
                db.execute(m.item.insert().values(documento_id=id, **dados))
            else:
                db.execute(m.item.update().where(i.id == chave, i.documento_id == id).values(**dados))
        db.execute(m.item.delete().where(i.documento_id == id, i.posicao > limite))
    else:
        for antiga, original, nova in zip(anteriores, originais, novas):
            if original != nova:
                db.execute(m.item.update().where(m.item.c.id == antiga["id"]).values(**nova))
        if len(novas) < len(anteriores):
            db.execute(m.item.delete().where(m.item.c.documento_id == id, m.item.c.posicao > len(novas)))
        if len(novas) > len(anteriores):
            db.execute(m.item.insert(), [dict(l, documento_id=id) for l in novas[len(anteriores):]])
    antes, depois = _valores(originais), _valores(novas)
    if antes != depois:
        _evento(db, id, "valores", autor, {"itens": antes}, {"itens": depois})
    else:
        _evento(db, id, "itens", autor, {"versao": d["versao"]}, {"versao": d["versao"] + 1})


def duplicar(db, id, autor=None):
    origem = carregar(db, id)
    novo = criar(db, origem["tipo"], autor, itens=origem["itens"],
                 **{k: origem[k] for k in CAMPOS})
    _evento(db, novo, "duplicacao", autor, {"origem": id}, {"copia": novo})
    return novo


def arquivar(db, id, autor=None):
    d = consultar(db, m.documento, id)
    if d["arquivado"]:
        return
    _atualizar(db, d, arquivado=True)
    _evento(db, id, "arquivamento", autor, {"arquivado": False}, {"arquivado": True})


def preservar(db, id, empresa_id, autor=None):
    """Congela uma cópia local para arquivo, sem finalizar nem emitir nota."""
    d = consultar(db, m.documento, id)
    _selecao(db, d, {})
    arquivar(db, id, autor)
    d = consultar(db, m.documento, id)
    dados = {"documento": d, "itens": _itens(db, id),
             "empresa": consultar(db, m.empresa, empresa_id),
             "informacoes": adicionais(db, id)}
    for tabela in (m.cliente, m.escola):
        chave = d[tabela.name + "_id"]
        dados[tabela.name] = consultar(db, tabela, chave) if chave is not None else None
    for registro in (d, dados["cliente"], dados["escola"]):
        if registro:
            for k in ("criado_em", "atualizado_em"):
                registro[k] = registro[k].isoformat()
    db.execute(m.snapshot.insert().values(documento_id=id, instante=agora(), dados=dados))


def recuperar_snapshot(db, id):
    return db.scalar(select(m.snapshot.c.dados).where(m.snapshot.c.documento_id == id))
