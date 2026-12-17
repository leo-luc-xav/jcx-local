"""Serviços recebem uma Connection dentro de engine.begin()."""
import re
from datetime import datetime, timezone

from sqlalchemy import func, or_, select

from . import modelos as m
from .validacoes import chave_busca, digitos, documento, texto


def agora():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def consultar(db, tabela, identificador):
    linha = db.execute(select(tabela).where(tabela.c.id == identificador)).mappings().first()
    if linha is None:
        raise ValueError(f"{tabela.name} inexistente")
    return dict(linha)


def ativo(db, tabela, identificador):
    registro = consultar(db, tabela, identificador)
    if not registro["ativo"]:
        raise ValueError(f"{tabela.name} inativo")
    return registro


def _preparar(db, tabela, dados, id):
    protegidos = {"id", "criado_em", "atualizado_em"}
    if dados.keys() - (set(tabela.c.keys()) - protegidos):
        raise ValueError("Campo desconhecido ou protegido")
    antigo = consultar(db, tabela, id) if id is not None else {}
    dados = {**antigo, **dados}
    if tabela is not m.empresa:
        dados.setdefault("ativo", True)
        if type(dados["ativo"]) is not bool:
            raise ValueError("Situação inválida")
    for coluna in tabela.c:
        nome = coluna.name
        if nome in protegidos or nome in ("ativo", "municipio_id", "cec_id", "configuracoes"):
            continue
        if not coluna.nullable or dados.get(nome) is not None:
            dados[nome] = texto(dados.get(nome), nome)
    for campo, tamanho in (("cep", 8), ("ibge", 7)):
        if dados.get(campo) is not None:
            digitos(dados[campo], tamanho, campo)
    dados["uf"] = dados["uf"].upper()
    if not re.fullmatch("[A-Z]{2}", dados["uf"]):
        raise ValueError("UF inválida")
    return antigo, dados


def _salvar(db, tabela, antigo, dados):
    if antigo == dados:
        return antigo["id"]
    if tabela is not m.empresa:
        dados["atualizado_em"] = agora()
        dados.setdefault("criado_em", dados["atualizado_em"])
    if antigo:
        db.execute(tabela.update().where(tabela.c.id == antigo["id"]).values(**dados))
        return antigo["id"]
    return db.execute(tabela.insert().values(**dados)).inserted_primary_key[0]


def salvar_empresa(db, id=None, **dados):
    if id is None:
        dados.setdefault("porte", "ME")
        dados.setdefault("regime", "Simples Nacional")
    antigo, dados = _preparar(db, m.empresa, dados, id)
    dados["cnpj"] = documento(dados["cnpj"], "PJ")
    # Reservado para opções fiscais tipadas em migrações futuras.
    if dados.get("configuracoes") not in (None, {}):
        raise ValueError("Configurações fiscais ainda indisponíveis")
    return _salvar(db, m.empresa, antigo, dados)


def salvar_cliente(db, id=None, **dados):
    if id is None:
        dados.setdefault("papel", "COMUM")
    antigo, dados = _preparar(db, m.cliente, dados, id)
    dados["documento"] = documento(dados["documento"], dados["natureza"])
    if dados["papel"] not in ("COMUM", "MUNICIPIO", "CEC") or (
            dados["natureza"] == "PF" and dados["papel"] != "COMUM"):
        raise ValueError("Papel incompatível")
    if antigo and any(antigo[k] != dados[k] for k in ("natureza", "papel")):
        raise ValueError("Natureza e papel são fixos neste cadastro")
    return _salvar(db, m.cliente, antigo, dados)


def salvar_escola(db, id=None, **dados):
    antigo, dados = _preparar(db, m.escola, dados, id)
    digitos(dados["designacao"], 7, "designação")
    for campo, papel in (("municipio_id", "MUNICIPIO"), ("cec_id", "CEC")):
        valor = dados.get(campo)
        if campo == "cec_id" and valor is None:
            continue
        if not antigo or valor != antigo.get(campo):
            if ativo(db, m.cliente, valor)["papel"] != papel:
                raise ValueError(f"Vínculo inválido para {campo}")
    return _salvar(db, m.escola, antigo, dados)


def _buscar(db, consulta, termo, campos, documento):
    chave = chave_busca(termo.strip())
    filtros = [func.chave(c).contains(chave, autoescape=True) for c in campos]
    limpo = re.sub(r"[./ -]", "", chave)
    if limpo:
        filtros.append(func.chave(documento).contains(limpo, autoescape=True))
    return [dict(r) for r in db.execute(consulta.where(or_(*filtros))).mappings()]


def buscar_clientes(db, termo=""):
    c = m.cliente.c
    return _buscar(db, select(m.cliente).order_by(c.nome), termo, [c.nome, c.fantasia], c.documento)


def buscar_escolas(db, termo=""):
    e, c = m.escola.c, m.cliente.c
    consulta = select(m.escola).outerjoin(m.cliente, e.cec_id == c.id).order_by(e.nome)
    return _buscar(db, consulta, termo, [e.nome, e.bairro, e.designacao, e.cre], c.documento)
