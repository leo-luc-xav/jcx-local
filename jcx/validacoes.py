import re
import unicodedata
from decimal import Decimal

MAXIMO = 2**63 - 1


def chave_busca(texto):
    return "".join(c for c in unicodedata.normalize("NFD", (texto or "").casefold())
                   if not unicodedata.combining(c))


def texto(valor, campo):
    if valor is None or isinstance(valor, str) and not valor.strip():
        raise ValueError(f"{campo} ausente")
    if not isinstance(valor, str):
        raise ValueError(f"{campo} inválido")
    return " ".join(valor.split())


def digitos(valor, tamanho, campo):
    valor = texto(valor, campo)
    if not re.fullmatch(fr"[0-9]{{{tamanho}}}", valor):
        raise ValueError(f"{campo} inválido")
    return valor


def documento(valor, natureza):
    valor = texto(valor, "Documento")
    if natureza == "PF":
        formato = r"[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}"
        pesos = list(range(11, 1, -1))
    elif natureza == "PJ":
        formato = (r"[A-Z0-9]{12}[0-9]{2}|[A-Z0-9]{2}\.[A-Z0-9]{3}\."
                   r"[A-Z0-9]{3}/[A-Z0-9]{4}-[0-9]{2}")
        pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    else:
        raise ValueError("Natureza inválida")
    if not valor.isascii() or not re.fullmatch(formato, valor.upper()):
        raise ValueError("Formato de documento inválido")
    numero = re.sub(r"[./-]", "", valor.upper())
    if len(set(numero)) == 1:
        raise ValueError("Documento inválido")
    base = numero[:-2]
    for fatores in (pesos[1:], pesos):
        resto = sum((ord(c) - 48) * p for c, p in zip(base, fatores)) % 11
        base += str(0 if resto < 2 else 11 - resto)
    if base != numero:
        raise ValueError("Dígitos verificadores inválidos")
    return numero


def centavos(valor):
    if not isinstance(valor, Decimal) or not valor.is_finite() or valor < 0 or valor >= 10**17:
        raise ValueError("Preço inválido, use Decimal não negativo")
    # A razão inteira evita arredondamento pelo contexto decimal do chamador.
    if valor and valor.adjusted() < -2:
        raise ValueError("Fração de centavo")
    numerador, denominador = valor.as_integer_ratio()
    n, resto = divmod(numerador * 100, denominador)
    if resto or n > MAXIMO:
        raise ValueError("Fração de centavo ou preço fora do limite")
    return n


def dinheiro(n):
    return Decimal(f"{n}e-2")
