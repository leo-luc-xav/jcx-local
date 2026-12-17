"""NF-05. Busca limitada em torno dos preços proporcionais, sem arredondar o alvo."""
from math import gcd

from . import rascunhos as r
from .validacoes import MAXIMO, centavos, dinheiro

LIMITE = 250_000


def distribuir(qs, precos, alvo):
    if (not qs or len(qs) != len(precos) or type(alvo) != int or not 0 <= alvo <= MAXIMO
            or any(type(q) != int or not 0 < q <= MAXIMO for q in qs)
            or any(type(p) != int or p < 0 or p*q > MAXIMO for p, q in zip(precos, qs))):
        raise ValueError("Confira as quantidades, os preços e o total")
    base = sum(q*p for q, p in zip(qs, precos))
    if not base:
        raise ValueError("O total de partida precisa ser positivo")
    ideais = [alvo*p for p in precos]
    pisos = [v//base for v in ideais]
    abaixo = sum(q*p for q, p in zip(qs, pisos))
    if abaixo == alvo:
        return pisos, "", []
    resto = alvo - abaixo
    proximos = {abaixo}
    for q, p in zip(qs, pisos):
        superior = abaixo + ((resto+q-1)//q)*q
        if superior <= MAXIMO and p*q + superior-abaixo <= MAXIMO:
            proximos.add(superior)
        proximos.add(abaixo + (resto//q)*q)
    divisor = gcd(*qs)
    impossivel = alvo % divisor != 0 or alvo < min(qs)
    operacoes = 0
    melhor = None
    for raio in (1, 2, 4, 8, 16, 32, 64, 128, 256):
        # Cada estado guarda o menor desvio para a soma das linhas já processadas.
        estados = {0: (0, ())}
        completo = True
        for q, piso, ideal in zip(qs, pisos, ideais):
            novo = {}
            inicio, fim = max(0, piso-raio), min(MAXIMO//q, piso+raio)
            if inicio or fim < alvo//q:
                completo = False
            operacoes += len(estados)*(fim-inicio+1)
            if operacoes > LIMITE:
                break
            for p in range(inicio, fim+1):
                subtotal = q*p
                custo = q*abs(p*base-ideal)
                for soma, (desvio, caminho) in estados.items():
                    valor = soma+subtotal
                    if valor > MAXIMO:
                        continue
                    candidato = (desvio+custo, caminho+(p,))
                    if valor not in novo or candidato < novo[valor]:
                        novo[valor] = candidato
            estados = novo
        else:
            proximos.update(estados)
            if alvo in estados:
                melhor = estados[alvo]
                # Fora da janela, uma linha já custa pelo menos raio × base × min(q).
                if completo or melhor[0] < raio*base*min(qs):
                    return list(melhor[1]), "", []
            elif completo:
                impossivel = True
            if impossivel and (completo or
                    (alvo-alvo%divisor in proximos and alvo-alvo%divisor+divisor in proximos)):
                break
            continue
        break
    if melhor:
        return list(melhor[1]), "Total exato. Busca limitada, confira o desvio dos preços.", []
    motivo = ("Total matematicamente impossível para estas quantidades." if impossivel else
              "Limite computacional atingido. A impossibilidade não foi demonstrada.")
    vizinhos = (max((v for v in proximos if v < alvo), default=None),
                min((v for v in proximos if v > alvo), default=None))
    return None, motivo, [v for v in vizinhos if v is not None]


def calcular(d, alvo):
    if d["tipo"] != "NFE":
        raise ValueError("Ajuste disponível apenas em venda de mercadorias")
    itens = d["itens"]
    qs = [x["quantidade"] for x in itens]
    precos = [centavos(x["unitario"]) for x in itens]
    novos, aviso, alternativas = distribuir(qs, precos, alvo)
    return dict(precos=novos, aviso=aviso, alternativas=alternativas,
                original=sum(q*p for q, p in zip(qs, precos)), alvo=alvo)


def aplicar(db, d, alvo):
    novos = calcular(d, alvo)["precos"]
    if novos is None:
        raise ValueError("Total sem solução confirmada")
    anteriores = [centavos(x["unitario"]) for x in d["itens"]]
    if anteriores == novos:
        return
    alterar(db, d, anteriores, novos, "ajuste")


def alterar(db, d, anteriores, novos, tipo):
    linhas = [dict(x, unitario=dinheiro(p)) for x, p in zip(d["itens"], novos, strict=True)]
    v = r.salvar(db, d["id"], versao=d["versao"], itens=linhas)
    r._evento(db, d["id"], tipo, None, {"precos": anteriores}, {"precos": novos, "versao": v})


def desfazer(db, d):
    for e in reversed(r.historico(db, d["id"])):
        if e["tipo"] == "ajuste":
            alterar(db, d, e["depois"]["precos"], e["antes"]["precos"], "reversao")
            return
        if e["tipo"] in ("itens", "valores", "reversao", "importacao"):
            break
    raise ValueError("Não há ajuste reversível após a última edição dos itens")
