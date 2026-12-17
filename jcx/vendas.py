from . import modelos as m
from .cadastros import ativo
from .validacoes import digitos


def destinatario(db, modalidade="MUNICIPAL", escola_id=None, cliente_id=None):
    escola = ativo(db, m.escola, escola_id) if escola_id is not None else None
    if modalidade in ("MUNICIPAL", "CEC"):
        if escola is None:
            raise ValueError("Selecione uma escola")
        cliente_id = escola["municipio_id" if modalidade == "MUNICIPAL" else "cec_id"]
        if cliente_id is None:
            raise ValueError("Escola sem CEC associado")
    elif modalidade not in ("PF", "DIRETA"):
        raise ValueError("Modalidade inválida")
    cliente = ativo(db, m.cliente, cliente_id)
    if modalidade == "PF" and cliente["natureza"] != "PF":
        raise ValueError("Selecione uma pessoa física")
    return cliente


def informacoes_escola(escola=None, complemento="", manual=""):
    def limpar(s):
        return " ".join(s.split()).strip(" .,;-")

    base = limpar(manual)
    if escola:
        codigo = digitos(escola["designacao"], 7, "designação")
        nome = limpar(escola["nome"])
        rua = ", ".join(filter(None, (limpar(escola.get(k) or "")
                                      for k in ("logradouro", "numero", "complemento"))))
        endereco = " - ".join(filter(None, (rua, limpar(escola["bairro"]))))
        base = f"PCRJ/E/CRE ({codigo}) {nome}. {endereco}"
    extra = " ".join(complemento.split()).strip(" ,;")
    if base:
        # Uma prévia colada como complemento pode já conter o bloco escolar.
        inicio = extra.lower().find(base.lower())
        if inicio >= 0:
            fim = inicio + len(base)
            extra = ". ".join(filter(None, (extra[:inicio].rstrip(" .,;-"),
                                             extra[fim:].lstrip(" .,;-"))))
    return ". ".join(filter(None, (base, extra)))
