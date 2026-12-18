"""Orçamentos de serviço, independentes de produtos e de emissão fiscal."""
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from . import cadastros as c, modelos as m, orcamentos as o, rascunhos as r
from .importacao import preco
from .documentos import valor as moeda
from .validacoes import centavos, dinheiro


def guardar(db, nota):
    ref = nota["identificador"] or o.assinatura(nota)
    t = m.nfse
    db.execute(insert(t).values(referencia=ref,resumo=nota,importada_em=c.agora())
               .on_conflict_do_nothing(index_elements=["referencia"]))
    linha = db.execute(select(t).where(t.c.referencia==ref)).one()
    if linha.resumo!=nota:
        raise ValueError("Identificador já recebido com dados diferentes. Confira a origem.")
    return linha.id


def criar(db, numero):
    n = c.consultar(db,m.nfse,numero)["resumo"]
    t = n["tomador"]
    e, a = m.escola.c, m.cliente.c
    escola = db.scalar(select(e.id).where(e.ativo,e.designacao==n["designacao"]))
    cliente = db.scalar(select(a.id).where(a.ativo,a.documento==re.sub("[^0-9]","",t["documento"])))
    id = r.criar(db,"ORC_SERVICO",modalidade="PF" if t["cpf"] else "DIRETA",
                 cliente_id=cliente,escola_id=escola)
    db.execute(m.servico.insert().values(documento_id=id,nfse_id=numero,descricao=n["descricao"],
               valor=n["valor"],nome="" if cliente or escola else t["nome"],
               endereco="" if cliente or escola or n["designacao"] else t["endereco"],
               data=o.data_criacao(r.carregar(db,id)).isoformat()))
    r._evento(db,id,"origem_nfse",None,{},{"nfse":numero})
    return id


def ficha(db,d):
    s = db.execute(select(m.servico).where(m.servico.c.documento_id==d["id"])).mappings().first()
    if s:
        return dict(s)
    # Rascunhos das versões anteriores usavam a grade de itens.
    itens = d["itens"]
    valor = sum(centavos(i["total"]) for i in itens) if itens and all(i["total"] is not None for i in itens) else None
    return dict(documento_id=d["id"],nfse_id=None,nome="",endereco="",valor=valor,
                descricao="\n".join(i["descricao"] or "" for i in itens),data=o.data_criacao(d).isoformat())


def salvar(db,d,entrada,versao):
    anterior = ficha(db,d)
    novo = anterior.copy()
    if not isinstance(entrada,dict):
        raise ValueError("Serviço inválido.")
    for k in ("nome","endereco","descricao","data","valor"):
        if not isinstance(entrada.get(k),str):
            raise ValueError("Revise os campos do serviço.")
        novo[k] = entrada[k].strip()
    novo["valor"] = centavos(preco(novo["valor"])) if novo["valor"] else None
    if novo["valor"]==0:
        raise ValueError("O valor do serviço deve ser positivo.")
    if novo["data"]:
        try:
            dia = date.fromisoformat(novo["data"])
        except ValueError:
            raise ValueError("Data de orçamento inválida.") from None
        novo["data"]=dia.isoformat()
        if not o.data_criacao(d)<=dia<=datetime.now(ZoneInfo("America/Sao_Paulo")).date():
            raise ValueError("Use uma data entre a criação do orçamento e hoje.")
    if novo==anterior:
        return
    if versao==d["versao"]:
        r._atualizar(db,d)
    db.execute(insert(m.servico).values(**novo).on_conflict_do_update(
        index_elements=["documento_id"],set_={k:novo[k] for k in ("nome","endereco","descricao","data","valor")}))
    r._evento(db,d["id"],"servico",None,dict(valor=anterior["valor"],versao=d["versao"]),
              dict(valor=novo["valor"],versao=d["versao"]+1))


def origem(db,s):
    return c.consultar(db,m.nfse,s["nfse_id"])["resumo"] if s["nfse_id"] else {}


def preparar(db,d):
    s = ficha(db,d)
    nota = origem(db,s)
    escola = c.ativo(db,m.escola,d["escola_id"]) if d["escola_id"] else None
    cliente = c.ativo(db,m.cliente,d["cliente_id"]) if d["cliente_id"] else None
    local = escola or cliente
    nome = s["nome"] or (local["nome"] if local else "")
    endereco = s["endereco"]
    if not endereco and local and (escola or not nota.get("designacao")):
        endereco = o.endereco(local)
    if not all((nome,endereco,s["data"],s["descricao"],s["valor"])):
        raise ValueError("Complete nome, endereço, data, descrição e valor do serviço.")
    avisos = list(nota.get("avisos",[]))
    if nota and nota["valor"]!=s["valor"]:
        avisos.append("Valor informado manualmente. Confira a diferença com a NFS-e.")
    if nota and nota["designacao"] and not escola:
        avisos.append("Escola sem vínculo. Confira o endereço do serviço.")
    empresa = db.execute(select(m.empresa)).mappings().first()
    return dict(servico=True,orcamento=d["id"],versao=d["versao"],modelo="JCX",data=s["data"],
                nome=nome,endereco=endereco,descricao=s["descricao"],total=s["valor"],
                cliente=cliente,escola=escola,emitente=dict(empresa) if empresa else None,
                origem=nota,modalidade=d["modalidade"],adicionais=d["adicionais"],
                escola_manual=d["escola_manual"],avisos=avisos,itens=[],avulso=False)


def texto(s):
    if not s.get("servico"):
        raise ValueError("TXT exclusivo de serviço.")
    cliente = s["cliente"] or s["origem"].get("tomador",{})
    endereco = o.endereco(cliente) if s["cliente"] else cliente.get("endereco","")
    linhas = ["JCX · ORÇAMENTO DE SERVIÇO", "Data do orçamento: "+date.fromisoformat(s["data"]).strftime("%d/%m/%Y"),
              "Validade: 15 dias", "Cliente: "+(cliente.get("nome") or s["nome"]),
              "CPF/CNPJ: "+(cliente.get("documento") or "Não informado"),
              "Endereço do cliente: "+(endereco or (s["endereco"] if not s["escola"] else "Não informado")),
              "Destinatário: "+s["nome"], "Local do serviço: "+s["endereco"],
              "Escola: "+((s["escola"] or {}).get("nome") or s["escola_manual"] or "Não vinculada"),
              "Designação: "+((s["escola"] or {}).get("designacao") or s["origem"].get("designacao","")),
              "", "Descrição:",s["descricao"],"Valor do serviço: R$ "+moeda(s["total"]),
              "Observações: "+s["adicionais"]]
    if s["origem"]:
        for rotulo,k in (("NFS-e","numero"),("Identificador","identificador"),("Valor original (vServ)","vServ"),("Emissão da nota","emissao"),("Processamento","processamento"),("Emissão da DPS","emissao_dps")):
            linhas.append(rotulo+": "+(s["origem"][k] or "Não informada"))
    return ("\n".join(linhas)+"\n").encode("utf-8-sig")
