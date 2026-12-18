"""Importação local de originais. Uma transação por arquivo escolhido."""
from decimal import Decimal
import re
from xml.etree.ElementTree import ParseError
from defusedxml.ElementTree import fromstring
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from . import backup, cadastros as c, exportacoes as exp, modelos as m, nfse, orcamentos as o
from .validacoes import documento, centavos

TABELAS={"venda":m.nota_local,"servico":m.nfse}
MODOS=("MUNICIPAL","CEC","PF","DIRETA")
SITUACOES=("Importada","Cancelada","Substituída")


def identificar(tipo,n):
    if tipo=="venda":
        chave=n["chave"]
        if re.fullmatch(r"[0-9]{44}",chave):
            resto=sum(int(v)*(2+i%8) for i,v in enumerate(reversed(chave[:-1])))%11
            if int(chave[-1])==(0 if resto<2 else 11-resto) and len(set(chave))>1:
                return "chave:"+chave
    else:
        prestador=n["prestador"].get("documento")
        if prestador and n["identificador"]:
            return "nfse:"+o.assinatura([prestador,n["identificador"]])


def sugestao(db,tipo,n):
    if tipo=="venda":
        ident=n["identificador"]
    else:
        ident=n["tomador"]["documento"]
    try:
        ident=documento(ident,"PF" if len(re.sub(r"\D","",ident))==11 else "PJ")
    except ValueError:
        ident=None
    a,e=m.cliente.c,m.escola.c
    cliente=db.scalar(select(a.id).where(a.documento==ident,a.ativo)) if ident else None
    escola=db.scalar(select(e.id).where(e.designacao==n["designacao"],e.ativo)) if n["designacao"] else None
    return dict(cliente_id=cliente,escola_id=escola)


def ler(xml):
    if not 0<len(xml)<=4*1024**2:
        raise ValueError("Selecione XML de até 4 MiB.")
    try:
        raiz=fromstring(xml,forbid_dtd=True,forbid_entities=True,forbid_external=True)
        tag=raiz.tag.split("}")[-1]
        if tag=="NFSe":
            return "servico",nfse.ler(xml)
        if tag in ("NFe","nfeProc"):
            n=o.resumo_xml(xml)
            centavos(Decimal(n["total"]))
            return "venda",n
    except (ValueError,LookupError,ParseError,ArithmeticError,OverflowError):
        raise ValueError("XML inválido ou inseguro. Confira a estrutura e os valores.") from None
    raise ValueError("Selecione NF-e ou NFS-e nacional.")


def analisar(db,xml,confirmar=False,preservar=False,esperado=None):
    tipo,n=ler(xml)
    h=exp.resumo(xml)
    chave=identificar(tipo,n)
    tabela=TABELAS[tipo]
    campo=tipo+"_id"
    legado=("chave:"+n["chave"] if n["chave"] else "dados:"+o.assinatura(n)) if tipo=="venda" else n["identificador"] or o.assinatura(n)
    ref=chave or "arquivo:"+h
    registro=db.execute(select(tabela).where(tabela.c.referencia==ref)).mappings().first()
    if not registro:
        antigo=db.execute(select(tabela).where(tabela.c.referencia==legado)).mappings().first()
        if antigo and (tipo=="venda" or antigo.resumo["prestador"].get("documento")==n["prestador"].get("documento")):
            registro=antigo
    if not chave and not registro:
        # Mesmo resumo sem chave não autoriza fundir fontes com bytes diferentes.
        for anterior in db.execute(select(tabela).where(tabela.c.referencia.like("arquivo:%"))).mappings():
            if anterior.resumo==n:
                raise ValueError("Conflito: dados semelhantes sem identidade segura. Confira os XMLs.")
    id=registro.id if registro else None
    if esperado and esperado!=(tipo,id):
        raise ValueError("O XML não corresponde à nota selecionada.")
    arq=db.execute(select(m.original).where(m.original.c[campo]==id)).mappings().first() if id else None
    conflito=bool(registro and (registro.resumo!=n or (arq and arq.sha256!=h)))
    if arq and arq.sha256==h:
        try:
            conflito = conflito or exp.resumo(backup.arquivo(backup.originais(),h+".xml").read_bytes())!=h
        except (OSError,ValueError):
            conflito=True
    if not chave and registro and registro.referencia!=ref and not arq and not esperado:
        conflito=True
    estado="Conflito · revisar" if conflito else ("Novo" if not registro else
           "Já existente" if arq else "Já existente · original ausente")
    if confirmar:
        if conflito:
            raise ValueError("Conflito de identidade ou conteúdo. Dados anteriores preservados.")
        if not id:
            id=db.execute(tabela.insert().values(referencia=ref,resumo=n,importada_em=c.agora())).inserted_primary_key[0]
        if preservar and not arq:
            base=backup.originais()
            p=base/(h+".xml")
            if p.exists() or p.is_symlink():
                raise ValueError("Arquivo sem vínculo ou já utilizado. Confira a consistência.")
            exp.gravar(p,xml)
            db.execute(m.original.insert().values(**{campo:id},sha256=h,arquivado_em=c.agora()))
            estado="Original preservado"
        elif not arq:
            estado="Dados importados · sem original"
    return dict(id=id,tipo=tipo,numero=n["numero"],estado=estado,sha256=h,conflito=conflito,
                identidade=o.assinatura(chave or n),fraca=not chave,designacao=n["designacao"],**sugestao(db,tipo,n))


def original(db,tipo,id):
    if tipo not in TABELAS:
        raise ValueError("Tipo inválido.")
    h=db.scalar(select(m.original.c.sha256).where(m.original.c[tipo+"_id"]==id))
    if not h or not re.fullmatch("[0-9a-f]{64}",h):
        raise ValueError("Original não arquivado.")
    b=backup.arquivo(backup.originais(),h+".xml").read_bytes()
    if exp.resumo(b)!=h:
        raise ValueError("Original alterado. Confira a consistência.")
    return b


def resolver(db,tipo,id,d):
    if tipo not in TABELAS:
        raise ValueError("Tipo inválido.")
    c.consultar(db,TABELAS[tipo],id)
    modo=d.get("modalidade") or None
    situacao=d.get("situacao","Importada")
    evidencia=d.get("evidencia","")
    if not isinstance(evidencia,str) or len(evidencia)>300:
        raise ValueError("Use uma referência curta.")
    evidencia=evidencia.strip()
    if modo and modo not in MODOS or situacao not in SITUACOES:
        raise ValueError("Classificação inválida.")
    if situacao!="Importada" and not evidencia:
        raise ValueError("Informe a referência da comprovação.")
    cliente=d.get("cliente_id")
    escola=d.get("escola_id")
    for id_local in (cliente,escola):
        if id_local is not None and (type(id_local)!=int or id_local<=0):
            raise ValueError("Vínculo inválido.")
    if cliente:
        ficha=c.ativo(db,m.cliente,cliente)
        if modo=="PF" and ficha["natureza"]!="PF":
            raise ValueError("Confira o CPF.")
    if escola:
        unidade=c.ativo(db,m.escola,escola)
        if modo in ("MUNICIPAL","CEC") and cliente!=unidade["municipio_id" if modo=="MUNICIPAL" else "cec_id"]:
            raise ValueError("Cliente incompatível com o vínculo da escola.")
    campo=tipo+"_id"
    dados=dict(escola_id=escola,cliente_id=cliente,modalidade=modo,situacao=situacao,
               evidencia=evidencia,atualizado_em=c.agora())
    db.execute(insert(m.classificacao).values(**{campo:id},**dados)
               .on_conflict_do_update(index_elements=[campo],set_=dados))
