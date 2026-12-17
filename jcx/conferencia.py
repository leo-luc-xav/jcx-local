import hashlib
import json

from .validacoes import centavos, digitos, documento


def assinatura(d, empresa):
    dados = json.dumps([d, dict(empresa or {})], default=str, sort_keys=True)
    return hashlib.sha256(dados.encode()).hexdigest()


def validar(d, empresa):
    erros, avisos = [], []
    if not empresa:
        erros.append(("/?area=cadastros&ficha=empresa", "Complete a identificação da empresa"))
    else:
        try:
            documento(empresa["cnpj"], "PJ")
        except ValueError:
            erros.append(("/?area=cadastros&ficha=empresa", "Confira o CNPJ da empresa"))
    escola, cliente = d["escola"], d["cliente"]
    if not cliente or not cliente["ativo"]:
        erros.append(("#modalidade", "Escolha um destinatário ativo"))
    else:
        try:
            documento(cliente["documento"], cliente["natureza"])
        except ValueError:
            erros.append(("/?area=cadastros&ficha=cliente&id="+str(cliente["id"]), "Documento inválido"))
    if d["modalidade"] != "PF":
        chave = "cec_id" if d["modalidade"] == "CEC" else "municipio_id"
        if not escola or not escola[chave] or escola[chave] != d["cliente_id"]:
            erros.append(("#escola_id", "Confira a escola e o vínculo com o destinatário"))
    if escola:
        try:
            digitos(escola["designacao"], 7, "Designação")
            if not escola["ativo"]:
                raise ValueError()
        except ValueError:
            erros.append(("#escola_id", "Confira situação e designação da escola"))
    if not d["itens"]:
        erros.append(("#inserir", "Inclua pelo menos um produto"))
    soma = 0
    for i, x in enumerate(d["itens"], 1):
        def falha(k, msg):
            erros.append((f"#{k}-{i}", f"Linha {i} · {msg}"))
        if not x["descricao"]:
            falha("descricao", "Informe a descrição")
        try:
            digitos(x["ncm"], 8, "NCM")
        except ValueError:
            falha("ncm", "Informe os oito dígitos do NCM")
        q = x["quantidade"]
        if type(q) != int or q <= 0:
            falha("quantidade", "Informe quantidade inteira positiva")
        if x["unitario"] is None:
            falha("unitario", "Informe o preço unitário")
        elif q:
            total = q*centavos(x["unitario"])
            if x["total"] is None or centavos(x["total"]) != total:
                falha("unitario", "Subtotal inconsistente")
            if not total:
                avisos.append((f"#unitario-{i}", f"Linha {i} · Confira o preço zero"))
            soma += total
    if not soma:
        avisos.append(("#inserir", "Confira o total zerado ou incompleto"))
    return erros, avisos, soma
