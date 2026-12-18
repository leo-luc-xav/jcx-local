"""Consulta de histórico local, sem inferências sobre autorização fiscal."""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import os
from sqlalchemy import select

from . import acervo, backup, conferencia, modelos as m, orcamentos as o, rascunhos as r
from .validacoes import centavos, chave_busca, dinheiro
from .listagem import brasilia


def dias():
    return max(1,min(3650,int(os.getenv("JCX_DIAS_SEMELHANTES","30"))))


def data_local(iso):
    if not iso:
        return ""
    try:
        instante=datetime.fromisoformat(iso)
        if instante.tzinfo:
            instante=instante.astimezone(backup.agora().tzinfo)
        return instante.date().isoformat()
    except ValueError:
        return ""


def total_venda(n):
    try:
        return centavos(Decimal(n["total"]))
    except (ValueError, ArithmeticError):
        # Projeções antigas podem ter frações de centavo.
        return None


def notas(db):
    for tipo,t in acervo.TABELAS.items():
        campo=tipo+"_id"
        orig={x[campo]:x.sha256 for x in db.execute(select(m.original)).mappings()}
        classes={x[campo]:x for x in db.execute(select(m.classificacao)).mappings()}
        for row in db.execute(select(t)).mappings():
            n=row.resumo
            venda=tipo=="venda"
            classificacao=classes.get(row.id)
            vinculo=classificacao or acervo.sugestao(db,tipo,n)
            data=n["data"] if venda else n["emissao"] or n["processamento"]
            yield dict(tipo=tipo,id=row.id,numero=n["numero"],data=data_local(data),
                data_origem="Emissão" if venda or n["emissao"] else "Processamento",
                cliente_id=vinculo["cliente_id"],escola_id=vinculo["escola_id"],
                situacao=vinculo.get("situacao") or "Importada",modalidade=vinculo.get("modalidade") or "",
                evidencia=vinculo.get("evidencia") or "",confirmada=bool(classificacao),
                cliente=n["destinatario"] if venda else n["tomador"]["nome"],
                documento=n["identificador"] if venda else n["tomador"]["documento"],
                escola=n.get("escola",""),designacao=n["designacao"],hash=orig.get(row.id),
                valor=total_venda(n) if venda else n["valor"],itens=n.get("itens",[]),
                descricao=n.get("descricao",""))


def documentos(db):
    for d in db.execute(select(m.documento)).mappings():
        itens=r._itens(db,d.id)
        total=sum(i["total"] for i in itens) if itens and all(i["total"] is not None for i in itens) else None
        nome=""
        if d.tipo=="ORC_SERVICO":
            s=db.execute(select(m.servico).where(m.servico.c.documento_id==d.id)).mappings().first()
            if s:
                total,nome=s.valor,s.nome
        yield dict(id=d.id,tipo=d.tipo,numero=str(d.id),data=d.criado_em.replace(tzinfo=timezone.utc).astimezone(backup.agora().tzinfo).date().isoformat(),
                   cliente_id=d.cliente_id,escola_id=d.escola_id,modalidade=d.modalidade,cliente=nome,
                   situacao="Arquivado" if d.arquivado else "Rascunho",valor=total,escola="",designacao="",
                   itens=itens,versao=d.versao)


def pesquisar(db,f):
    clientes={a.id:a.nome for a in db.execute(select(m.cliente))}
    escolas={a.id:(a.nome,a.designacao) for a in db.execute(select(m.escola))}
    linhas=[]
    totais=defaultdict(int)
    produtos=defaultdict(int)
    for x in [*notas(db),*documentos(db)]:
        x["cliente"]=clientes.get(x["cliente_id"],x["cliente"])
        x["escola"],x["designacao"]=escolas.get(x["escola_id"],(x["escola"],x["designacao"]))
        if any(f.get(k) and str(x[k] or "")!=f[k] for k in ("escola_id","cliente_id","tipo","modalidade","situacao","numero")):
            continue
        if f.get("livre") and x["escola_id"]:
            continue
        if f.get("inicio") and x["data"]<f["inicio"] or f.get("fim") and (not x["data"] or x["data"]>f["fim"]):
            continue
        if chave_busca(f.get("q")) not in chave_busca(" ".join([x["cliente"],x["escola"],x["designacao"]])):
            continue
        if x["tipo"] in acervo.TABELAS:
            if x["situacao"]=="Importada" and x["valor"] is not None:
                grupo=(x["tipo"],x["data"][:4] or "Sem data",x["designacao"] or "Sem escola",x["modalidade"] or "Não definida")
                totais[grupo]+=x["valor"]
                for item in x["itens"]:
                    produtos[item["descricao"]]+=item["quantidade"]
            t=m.vinculo if x["tipo"]=="venda" else m.servico
            consulta=select(t.c.orcamento_id).where(t.c.nota_id==x["id"]) if t is m.vinculo else select(t.c.documento_id).where(t.c.nfse_id==x["id"])
            x["vinculos"]=db.scalars(consulta).all()
        linhas.append(x)
    linhas.sort(key=lambda x:(x["data"],x["id"]),reverse=True)
    pagina=max(1,int(f.get("pagina") or "1"))
    return dict(linhas=linhas[(pagina-1)*20:pagina*20],pagina=pagina,quantidade=len(linhas),
                totais=totais,produtos=produtos,clientes=clientes,escolas=escolas,
                ultimas=[x for x in linhas if x["tipo"]=="venda" and x["situacao"]=="Importada"][:5])


def assinatura_itens(itens,xml=False):
    if not itens:
        return None
    resultado=[]
    for i in itens:
        if not i["descricao"] or not i["quantidade"] or i["unitario"] is None:
            return None
        try:
            valor=centavos(Decimal(i["unitario"])) if xml else i["unitario"]
        except ValueError:
            return None
        resultado.append((chave_busca(i["descricao"].strip()),i["quantidade"],valor))
    return sorted(resultado)


def semelhantes(db,d,chave):
    alvo=assinatura_itens(r._itens(db,d["id"]))
    if not alvo or not d["cliente_id"]:
        return [],None
    hoje=backup.agora().date()
    inicio=(hoje-timedelta(days=dias())).isoformat()
    resultados=[]
    for x in [*notas(db),*documentos(db)]:
        if x["tipo"] not in ("venda","NFE") or x["situacao"] not in ("Rascunho","Importada"):
            continue
        if x["tipo"]=="NFE" and x["id"]==d["id"]:
            continue
        if (x["cliente_id"],x["escola_id"])!=(d["cliente_id"],d["escola_id"]) or not inicio<=x["data"]<=hoje.isoformat():
            continue
        if assinatura_itens(x["itens"],x["tipo"]=="venda")==alvo:
            resultados.append({k:x[k] for k in ("tipo","id","data","numero","valor")})
    if not resultados:
        return [],None
    token=o.assinatura([chave,resultados])
    if any(e["tipo"]=="venda_distinta" and e["depois"].get("chave")==token for e in r.historico(db,d["id"])):
        return [],None
    return resultados,token
