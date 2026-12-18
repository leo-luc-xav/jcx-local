"""Leitura local do padrão nacional. Não verifica autorização fiscal."""
import re
from decimal import Decimal
from xml.etree.ElementTree import ParseError
from defusedxml.ElementTree import fromstring

from .validacoes import centavos

MARCA = re.compile(r"PCRJ\s*/\s*E\s*/\s*CRE\s*\(\s*([0-9]{7})\s*\)", re.I)


def ler(xml):
    if len(xml)>4*1024**2:
        raise ValueError("NFS-e acima de 4 MiB.")
    try:
        raiz = fromstring(xml, forbid_dtd=True, forbid_entities=True, forbid_external=True)
    except (ParseError, ValueError, LookupError):
        raise ValueError("XML inválido ou inseguro. Confira o arquivo ou use a entrada manual.") from None
    for el in raiz.iter():
        el.tag = el.tag.split("}")[-1]
    info = raiz.find("infNFSe")
    if raiz.tag!="NFSe" or len(raiz.findall("infNFSe"))!=1 or len(raiz.findall("infNFSe/DPS/infDPS"))!=1:
        raise ValueError("Escolha uma NFS-e nacional completa (não NF-e ou DPS avulsa) ou crie manualmente.")
    dps = info.find("DPS/infDPS")

    def campo(no, caminho):
        return no.findtext(caminho,"").strip()

    def parte(no):
        if no is None:
            return dict(nome="",documento="",cpf=False,endereco="")
        def obter(k):
            return campo(no,k)
        rua = ", ".join(filter(None,(obter("end/"+k) or obter("enderNac/"+k)
                        for k in ("xLgr","nro","xCpl","xBairro","xMun","UF","CEP","endNac/CEP"))))
        return dict(nome=obter("xNome"), documento=obter("CPF") or obter("CNPJ"),
                    cpf=bool(obter("CPF")), endereco=rua)

    prestador = parte(dps.find("prest")) if dps.find("prest") is not None else {}
    if info.find("emit") is not None:
        prestador.update({k:v for k,v in parte(info.find("emit")).items() if v})
    tomador = parte(dps.find("toma"))
    descricao = dps.findtext("serv/cServ/xDescServ","")
    marcas = MARCA.findall(descricao)
    avisos = ["Leitura local. Confira o tomador, o local e os valores. A leitura não comprova autorização."]
    if len(marcas)!=1:
        avisos.append("Escola não identificada de forma única. Confira manualmente.")
    valores = {}
    for no, caminho in [(info,"valores"),(dps,"valores")]:
        grupo = no.find(caminho)
        if grupo is not None:
            for el in grupo.iter():
                if el.tag in ("vBC","vLiq","vTotalRet","vRetCP","vRetIRRF","vRetCSLL","vDescIncond",
                              "vDescCond","vISSQN","vPis","vCofins","tpRetISSQN","tpRetPisCofins"):
                    valores[el.tag]=(el.text or "").strip()
    caminho = "valores/vServPrest/vServ"
    if len(dps.findall(caminho))>1:
        raise ValueError("Mais de um vServ. Confira o XML ou crie o orçamento manualmente.")
    bruto = campo(dps,caminho)
    try:
        if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,2})?",bruto):
            raise ValueError
        valor = centavos(Decimal(bruto))
        if not valor:
            raise ValueError
    except ValueError:
        valor = None
        avisos.append("vServ ausente ou inválido. Informe o valor aprovado no editor.")
    if any(k in valores and valores[k]!=bruto for k in ("vBC","vLiq")):
        avisos.append("Base ou líquido diferente de vServ. Confira descontos e retenções.")
    numero = campo(info,"nNFSe")
    if not numero and not info.get("Id"):
        raise ValueError("NFS-e sem identificação. Use a entrada manual.")
    return dict(identificador=info.get("Id",""),numero=numero,prestador=prestador,tomador=tomador,
                descricao=descricao,designacao=marcas[0] if len(marcas)==1 else "",
                emissao=campo(info,"dhEmi"),processamento=campo(info,"dhProc"),
                emissao_dps=campo(dps,"dhEmi"),competencia=campo(dps,"dCompet"),
                vServ=bruto,valor=valor,valores=valores,avisos=avisos)
