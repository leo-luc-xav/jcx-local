"""Referências de NF-e lidas localmente e cópias comerciais independentes."""
import hashlib
import io
import json
from datetime import timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from leitor_nfe import ler_nfe
from . import cadastros as c, modelos as m, rascunhos as r
from .validacoes import centavos, dinheiro, documento, chave_busca


def resumo_xml(conteudo):
    if len(conteudo) > 4*1024**2:
        raise ValueError("XML acima do limite de 4 MiB")
    nota = ler_nfe(io.BytesIO(conteudo))
    if len(nota.itens) > 1000:
        raise ValueError("XML com mais de 1.000 itens")
    avisos = list(nota.avisos)
    itens = []
    for i, x in enumerate(nota.itens, 1):
        try:
            centavos(x.valor_unitario)
        except ValueError:
            avisos.append(f"Linha {i} · informe um preço aprovado em centavos no editor")
        if x.ncm and not (x.ncm.isascii() and x.ncm.isdigit() and len(x.ncm)==8):
            avisos.append(f"Linha {i} · NCM original fora do formato, confira antes de vender")
        itens.append(dict(codigo=x.codigo, descricao=x.descricao, unidade=x.unidade, ncm=x.ncm,
                          quantidade=x.quantidade, unitario=str(x.valor_unitario), subtotal=str(x.subtotal)))
    return dict(numero=nota.numero, serie=nota.serie, data=nota.data.isoformat(), chave=nota.chave,
                destinatario=nota.destinatario, identificador=nota.cpf or nota.cnpj,
                natureza="PF" if nota.cpf else "PJ", endereco_fiscal=nota.endereco_fiscal,
                escola=nota.escola, designacao=nota.designacao, endereco_escolar=nota.endereco_escolar,
                itens=itens, total=str(nota.total), avisos=avisos)


def assinatura(dados):
    return hashlib.sha256(json.dumps(dados, sort_keys=True, default=str).encode()).hexdigest()


def guardar(db, resumo):
    ref = "chave:"+resumo["chave"] if resumo["chave"] else "dados:"+assinatura(resumo)
    n = m.nota_local
    db.execute(insert(n).values(referencia=ref, resumo=resumo, importada_em=c.agora())
               .on_conflict_do_nothing(index_elements=["referencia"]))
    registro = db.execute(select(n).where(n.c.referencia == ref)).one()
    if registro.resumo != resumo:
        raise ValueError("Já há outra leitura com esta chave. Confira a origem. Nada foi substituído.")
    return registro.id


def endereco(x):
    return ", ".join(x[k].strip(" ,;.") for k in (
        "logradouro", "numero", "complemento", "bairro", "municipio", "uf", "cep") if x.get(k))


def revisar(db, id):
    n = c.consultar(db, m.nota_local, id)["resumo"]
    avisos = list(n["avisos"])
    cliente = escola = None
    try:
        doc = documento(n["identificador"], n["natureza"])
    except ValueError:
        avisos.append("CPF/CNPJ ausente ou inválido para cadastro. Revise o destinatário.")
    else:
        cliente = db.execute(select(m.cliente).where(m.cliente.c.documento == doc,
                                                     m.cliente.c.ativo)).mappings().first()
    if n["designacao"]:
        escola = db.execute(select(m.escola).where(m.escola.c.designacao == n["designacao"],
                                                   m.escola.c.ativo)).mappings().first()
    for ficha, nome, rua, rotulo in ((cliente, n["destinatario"], n["endereco_fiscal"], "Cliente"),
                                     (escola, n["escola"], n["endereco_escolar"], "Escola")):
        if not ficha:
            avisos.append(f"{rotulo} sem vínculo ativo. Escolha ou cadastre no editor, se aplicável.")
        elif (chave_busca(ficha["nome"]) != chave_busca(nome)
              or chave_busca(endereco(ficha)) != chave_busca(rua)):
            avisos.append(f"{rotulo} · confira a diferença de nome ou endereço com a ficha local.")
    if cliente and escola and cliente["natureza"] == "PJ" and cliente["id"] not in (
            escola["cec_id"], escola["municipio_id"]):
        avisos.append("O destinatário não corresponde ao município nem ao CEC da escola.")
    return n, cliente, escola, avisos


def criar_da_nota(db, id):
    n, cliente, escola, _ = revisar(db, id)
    linhas = []
    for x in n["itens"]:
        try:
            preco = dinheiro(centavos(Decimal(x["unitario"])))
        except ValueError:
            preco = None
        ncm = x["ncm"]
        linhas.append(dict(codigo=x["codigo"] or None, descricao=x["descricao"] or None,
                           unidade=x["unidade"] or None, quantidade=x["quantidade"], unitario=preco,
                           ncm=ncm if len(ncm)==8 and ncm.isascii() and ncm.isdigit() else None))
    orc = r.criar(db, "ORC_VENDA", modalidade="PF" if n["natureza"]=="PF" else "DIRETA",
                  cliente_id=cliente["id"] if cliente else None,
                  escola_id=escola["id"] if escola else None, itens=linhas)
    db.execute(m.vinculo.insert().values(orcamento_id=orc, nota_id=id))
    r._evento(db, orc, "origem_nfe", None, {}, {"nota_local": id})
    return orc


def vinculo(db, id):
    return db.execute(select(m.vinculo).where(m.vinculo.c.orcamento_id == id)).mappings().first() or {}


def exigir_orcamento(d):
    if d["tipo"] != "ORC_VENDA" or d["arquivado"]:
        raise ValueError("Selecione um rascunho de orçamento de venda")


def converter(db, d):
    exigir_orcamento(d)
    id = d["id"]
    anterior = vinculo(db, id)
    if anterior.get("venda_id"):
        return anterior["venda_id"]
    if anterior.get("nota_id"):
        raise ValueError("Já existe NF-e de origem. Confira o vínculo antes de uma nova venda.")
    modo = d["modalidade"]
    if modo == "DIRETA":
        if d["cliente_id"] and c.ativo(db, m.cliente, d["cliente_id"])["natureza"] == "PF":
            modo = "PF"
        elif d["cliente_id"] or d["escola_id"]:
            raise ValueError("Confirme a modalidade Municipal ou CEC e a escola antes de converter.")
        else:
            modo = "MUNICIPAL"
    venda = r.criar(db, "NFE", itens=d["itens"], **{k: modo if k=="modalidade" else d[k] for k in r.CAMPOS})
    db.execute(m.vinculo.insert().values(orcamento_id=id, venda_id=venda))
    r._evento(db, id, "venda_vinculada", None, {}, {"venda": venda})
    r._evento(db, venda, "origem_orcamento", None, {}, {"orcamento": id})
    return venda


def data_criacao(d):
    return d["criado_em"].replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/Sao_Paulo")).date()


def painel(db, d):
    id = d["id"]
    link = vinculo(db,id)
    ref = link.get("nota_id")
    from . import lotes
    versoes = list(lotes.historico(db,id))
    venda = link.get("venda_id")
    return dict(nota_id=ref, venda_id=venda, arquivada=venda and c.consultar(db,m.documento,venda)["arquivado"],
                data=data_criacao(d),
                nota=c.consultar(db,m.nota_local,ref)["resumo"] if ref else None, versoes=versoes, modelos=lotes.MODELOS)


def preparar(db, d, avulso=None):
    exigir_orcamento(d)
    if not d["itens"]:
        raise ValueError("Inclua pelo menos um produto.")
    linhas = r._itens(db,d["id"])
    for i,x in enumerate(linhas,1):
        if not x["descricao"] or not x["quantidade"] or x["unitario"] is None:
            raise ValueError(f"Linha {i} · complete descrição, quantidade e preço.")
        if x["total"] != x["quantidade"]*x["unitario"]:
            raise ValueError(f"Linha {i} · subtotal divergente.")
    cliente = c.ativo(db,m.cliente,d["cliente_id"]) if d["cliente_id"] else None
    escola = c.ativo(db,m.escola,d["escola_id"]) if d["escola_id"] else None
    vinc = vinculo(db,d["id"])
    nota = c.consultar(db,m.nota_local,vinc["nota_id"])["resumo"] if vinc.get("nota_id") else {}
    avisos = list(nota.get("avisos",[]))
    if nota:
        if not cliente or nota["identificador"] != cliente["documento"]:
            avisos.append("Destinatário sem correspondência com a NF-e de origem.")
        if nota["designacao"] and (not escola or escola["designacao"] != nota["designacao"]):
            avisos.append("Confira a unidade atendida com a NF-e de origem.")
    # Na ausência de ficha escolar, uma escola identificada no XML continua
    # sendo a unidade proposta. Nunca usar o endereço fiscal como endereço dela.
    unidade_xml = not escola and nota.get("escola") and nota.get("designacao")
    ficha = escola or (None if unidade_xml else cliente)
    if ficha:
        nome, rua = ficha["nome"], endereco(ficha)
    elif unidade_xml:
        nome, rua = nota["escola"], nota["endereco_escolar"]
    else:
        nome, rua = nota.get("destinatario",""), nota.get("endereco_fiscal","")
    if not ficha and avulso is not None:
        if not isinstance(avulso,dict) or not all(isinstance(avulso.get(k),str) for k in ("nome","endereco")):
            raise ValueError("Revise o destinatário avulso.")
        nome, rua = avulso["nome"], avulso["endereco"]
    total = sum(x["total"] for x in linhas)
    if nota and Decimal(nota["total"]) != dinheiro(total):
        avisos.append("O total do orçamento difere do total declarado na NF-e. Confira os valores.")
    empresa = db.execute(select(m.empresa)).mappings().first()
    origem = dict(vinc)
    if nota:
        origem.update({k: nota[k] for k in ("numero","serie","data","chave","total","designacao","natureza")})
    return dict(orcamento=d["id"], versao=d["versao"], criado_em=d["criado_em"].isoformat(),
                data=data_criacao(d).isoformat(), emitente=dict(empresa) if empresa else None,
                modelo="JCX", origem=origem, cliente=cliente, escola=escola,
                modalidade=d["modalidade"], adicionais=d["adicionais"], escola_manual=d["escola_manual"],
                nome=" ".join(nome.split()).strip(" ,;."), endereco=" ".join(rua.split()).strip(" ,;."),
                avulso=not ficha, itens=linhas, total=total, avisos=avisos)
