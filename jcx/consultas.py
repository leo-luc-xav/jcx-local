"""Consultas pontuais, sem cache, redirecionamento ou persistência da resposta."""
import json
import os
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from sqlalchemy import select

from . import modelos as m
from .validacoes import documento, chave_busca

LIMITE = 512 * 1024
ENDERECO = ("cep", "logradouro", "numero", "complemento", "bairro", "municipio", "uf", "ibge")


class SemRedirecionar(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def baixar(url):
    if os.getenv("JCX_OFFLINE") == "1":
        raise ValueError("Consultas externas desligadas. Preencha manualmente.")
    cliente = build_opener(ProxyHandler({}), SemRedirecionar())
    try:
        pedido = Request(url, headers={"User-Agent": "JCX-Local/3.1", "Accept": "application/json"})
        with cliente.open(pedido, timeout=5) as resposta:
            corpo = resposta.read(LIMITE + 1)
            if len(corpo) > LIMITE:
                raise ValueError()
            return json.loads(corpo)
    except HTTPError as exc:
        exc.close()
        msg = {400: "Identificador recusado", 403: "O serviço recusou a consulta (HTTP 403)",
               404: "Cadastro não encontrado",
               429: "Limite de consultas atingido"}.get(exc.code, f"Serviço indisponível (HTTP {exc.code})")
        raise ValueError(msg + ". Continue manualmente.") from None
    except (ValueError, RecursionError):
        raise ValueError("Resposta inválida. Continue manualmente.") from None
    except (OSError, HTTPException):
        raise ValueError("Falha de conexão. Continue manualmente.") from None


def cep(valor):
    if not isinstance(valor, str) or not re.fullmatch(r"[0-9]{5}-?[0-9]{3}", valor.strip()):
        raise ValueError("CEP inválido. Use oito algarismos.")
    return valor.strip().replace("-", "")


def sugestoes(tipo, numero, dados):
    if not isinstance(dados, dict):
        raise ValueError("Resposta inesperada. Preencha manualmente.")

    def campo(nome):
        v = dados.get(nome)
        return " ".join(str(v).split())[:300] if type(v) in (int, str) else ""

    saida = {k: campo(k) for k in ("logradouro", "bairro", "uf")}
    if tipo == "cnpj":
        if documento(campo("cnpj"), "PJ") != numero:
            raise ValueError("CNPJ da resposta divergente. Confira manualmente.")
        prefixo = campo("descricao_tipo_de_logradouro")
        if prefixo and saida["logradouro"] and not (chave_busca(saida["logradouro"])+" ").startswith(
                chave_busca(prefixo)+" "):
            saida["logradouro"] = prefixo + " " + saida["logradouro"]
        saida.update(nome=campo("razao_social"), fantasia=campo("nome_fantasia"),
                     telefone=campo("ddd_telefone_1") or campo("ddd_telefone_2"),
                     email=campo("email"), numero=campo("numero"), complemento=campo("complemento"),
                     municipio=campo("municipio"), ibge=campo("codigo_municipio_ibge"))
        if re.fullmatch(r"[0-9]{5}-?[0-9]{3}", campo("cep")):
            saida["cep"] = cep(campo("cep"))
    else:
        if str(dados.get("erro")).lower() == "true":
            raise ValueError("CEP não encontrado. Continue manualmente.")
        if campo("cep") and cep(campo("cep")) != numero:
            raise ValueError("CEP divergente. Confira manualmente.")
        saida.update(municipio=campo("localidade"), ibge=campo("ibge"))
    if not re.fullmatch("[0-9]{7}", saida["ibge"]):
        del saida["ibge"]
    if not re.fullmatch("[A-Za-z]{2}", saida["uf"]):
        del saida["uf"]
    return {k: v for k, v in saida.items() if v}


def consultar(engine, tipo, valor, proprio=None):
    if tipo == "cnpj":
        if proprio is not None and (type(proprio) is not int or not 0 < proprio < 2**63):
            raise ValueError("Cliente inválido")
        numero = documento(valor, "PJ")
        c = m.cliente.c
        with engine.connect() as db:
            local = db.execute(select(c.id, c.nome, c.ativo).where(
                c.documento == numero, c.id != proprio)).mappings().first()
        if local:
            return {"existente": dict(local)}
        if not numero.isdigit():
            raise ValueError("CNPJ alfanumérico válido. Complete os campos manualmente.")
        url = f"https://minhareceita.org/{numero}"
    elif tipo == "cep":
        numero = cep(valor)
        url = f"https://viacep.com.br/ws/{numero}/json/"
    else:
        raise ValueError("Consulta indisponível")
    return {"campos": sugestoes(tipo, numero, baixar(url))}


def proposta(cec):
    if cec["papel"] != "CEC" or not cec["ativo"]:
        raise ValueError("Selecione um CEC ativo")
    nome = re.sub(r"^(?:CEC D[AO]|CONSELHO ESCOLA COMUNIDADE(?: D[AO])?)\s+",
                  "", cec["nome"], count=1, flags=re.I)
    return dict({k: cec[k] for k in ENDERECO}, cec_id=cec["id"], nome=nome)
