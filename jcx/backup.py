"""Cópia consistente, inventário e restauração offline no Debian."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sqlite3
import stat
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from zoneinfo import ZoneInfo

from .config import RAIZ, caminho_banco
from .modelos import metadata
from .exportacoes import raiz, resumo

BANCO = "jcx.sqlite3"
MODELOS = ("venda","servico")
LIMITE = 8*1024**3


def agora():
    return datetime.now(ZoneInfo("America/Sao_Paulo"))


def originais():
    return Path(os.getenv("JCX_ORIGINAIS",caminho_banco().parent/"originais")).expanduser().resolve()


def destino():
    return Path(os.getenv("JCX_BACKUPS",Path.home()/"Backups/JCX")).expanduser().resolve()


def modelo(tipo):
    return Path(os.getenv("JCX_TEMPLATE_"+tipo.upper(),RAIZ.parent/f"leitor-xml/template-{tipo}/JCX.docx")).expanduser()


def seguro(nome):
    p=PurePosixPath(nome)
    if not nome or p.is_absolute() or ".." in p.parts or str(p)!=nome or "\\" in nome or ":" in nome or "\x00" in nome:
        raise ValueError("Caminho inválido no inventário.")
    return p


def arquivo(base,nome):
    p=base/seguro(nome)
    if p.resolve()!=p or not p.is_file() or p.stat().st_nlink!=1:
        raise ValueError("Arquivo ausente ou vínculo inseguro.")
    return p


def hash_arquivo(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def abrir(p):
    db=sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
    db.execute("PRAGMA trusted_schema=OFF")
    return closing(db)


def inventario(p):
    with abrir(p) as db:
        if db.execute("pragma integrity_check").fetchall()!=[("ok",)] or db.execute("pragma foreign_key_check").fetchone():
            raise ValueError("Falha de integridade ou vínculo no SQLite.")
        rev,=db.execute("select version_num from alembic_version").fetchone()
        if rev not in ("0005","0006"):
            raise ValueError("Revisão incompatível.")
        tabelas=[x for x, in db.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
        esperadas=set(metadata.tables)|{"alembic_version"}
        if rev=="0005":
            esperadas-={"original","classificacao"}
        if set(tabelas)!=esperadas or any(not re.fullmatch("[a-z_]+",x) for x in tabelas):
            raise ValueError("Tabela inesperada.")
        contagens={x:db.execute(f'select count(*) from "{x}"').fetchone()[0] for x in tabelas}
        arquivos={}
        for pasta,doc,pdf in db.execute("select pasta,hash_docx,hash_pdf from exportacao"):
            seguro(pasta)
            for fmt,h in (("docx",doc),("pdf",pdf)):
                if h:
                    arquivos[f"exportacoes/{pasta}/orcamento.{fmt}"]=h
        anexos={}
        for id,h,b in db.execute("select id,sha256,conteudo from anexo"):
            if resumo(b)!=h:
                raise ValueError("Anexo alterado no banco.")
            anexos[str(id)]=[len(b),h]
        faltam=contagens["nota_local"]+contagens["nfse"]
        if rev=="0006":
            for h, in db.execute("select sha256 from original"):
                if not re.fullmatch("[0-9a-f]{64}",h):
                    raise ValueError("Hash de XML inválido.")
                arquivos["originais/"+h+".xml"]=h
                faltam-=1
        return dict(revisao=rev,contagens=contagens,anexos=anexos,sem_original=faltam),arquivos


def conferir(p=None):
    info,arquivos=inventario(p or caminho_banco())
    erros=[]
    orfaos=[]
    for grupo,base in (("exportacoes",raiz()),("originais",originais())):
        for nome,h in arquivos.items():
            if nome.startswith(grupo+"/"):
                try:
                    if hash_arquivo(arquivo(base,nome.split("/",1)[1]))!=h:
                        erros.append("Alterado: "+nome)
                except (OSError,ValueError):
                    erros.append("Ausente ou inseguro: "+nome)
        for f in base.rglob("*"):
            if f.is_symlink() or f.is_file():
                nome=grupo+"/"+f.relative_to(base).as_posix()
                if nome not in arquivos:
                    orfaos.append(nome)
    return dict(info,erros=erros,orfaos=orfaos),arquivos


def verificar(pacote,pasta):
    with ZipFile(pacote) as z:
        nomes=set()
        tamanho=0
        for i in z.infolist():
            seguro(i.filename)
            tamanho+=i.file_size
            if (i.filename in nomes or i.orig_filename!=i.filename or i.is_dir() or
                stat.S_IFMT(i.external_attr>>16) not in (0,stat.S_IFREG) or i.flag_bits&1 or
                i.compress_type not in (ZIP_STORED,ZIP_DEFLATED) or tamanho>LIMITE):
                raise ValueError("Entrada repetida, insegura ou grande demais.")
            nomes.add(i.filename)
        if "manifesto.json" not in nomes or z.getinfo("manifesto.json").file_size>16*1024**2:
            raise ValueError("Manifesto inválido.")
        def unicos(pares):
            if len(dict(pares))!=len(pares):
                raise ValueError("Chave repetida no manifesto.")
            return dict(pares)
        m=json.loads(z.read("manifesto.json"),object_pairs_hook=unicos)
        for tipo in MODELOS:
            if ("modelos/"+tipo+".docx" in nomes)==(tipo in m["modelos_ausentes"]):
                raise ValueError("Lista de modelos inconsistente.")
        if m["formato"]!=1 or nomes!={*m["arquivos"],"manifesto.json"} or BANCO not in nomes:
            raise ValueError("Formato ou lista de arquivos inválida.")
        for nome in [BANCO,*sorted(nomes-{BANCO,"manifesto.json"})]:
            if nome!=BANCO and nome not in esperados and nome not in ("modelos/venda.docx","modelos/servico.docx"):
                raise ValueError("Arquivo inesperado.")
            f=pasta/nome
            f.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with z.open(nome) as src,f.open("xb") as dst:
                os.fchmod(dst.fileno(),0o600)
                while bloco:=src.read(1024*1024):
                    dst.write(bloco)
            h=hash_arquivo(f)
            if m["arquivos"][nome]!=[f.stat().st_size,h]:
                raise ValueError("Tamanho ou SHA-256 divergente.")
            if nome==BANCO:
                info,esperados=inventario(f)
                if any(m[k]!=v for k,v in info.items()) or not set(esperados)<=nomes:
                    raise ValueError("Banco e manifesto divergentes.")
            elif nome in esperados and esperados[nome]!=h:
                raise ValueError("Hash diferente da referência no banco.")
            if nome.endswith(".docx"):
                with ZipFile(f) as doc:
                    if (sum(x.file_size for x in doc.infolist())>128*1024**2 or
                        "word/document.xml" not in doc.namelist() or doc.testzip()):
                        raise ValueError("DOCX inválido.")
            if nome.endswith(".pdf"):
                with f.open("rb") as pdf:
                    cabecalho=pdf.read(5)
                    pdf.seek(max(0,f.stat().st_size-1024))
                    if cabecalho!=b"%PDF-" or b"%%EOF" not in pdf.read():
                        raise ValueError("PDF inválido.")
        return m


def restaurar(pacote,alvo):
    alvo=Path(alvo).absolute()
    if (alvo.resolve()!=alvo or alvo.exists() or alvo in caminho_banco().resolve().parents or
        any(alvo.is_relative_to(x) for x in (raiz(),originais(),destino()))):
        raise ValueError("Escolha um diretório novo e inexistente.")
    with TemporaryDirectory(dir=alvo.parent) as tmp:
        pasta=Path(tmp)
        m=verificar(pacote,pasta)
        if alvo.exists():
            raise ValueError("Destino ocupado.")
        pasta.rename(alvo)
    return m["contagens"]


def estado_path():
    p=caminho_banco()
    return p.with_name(p.name+".backup.json")


def estado():
    p=estado_path()
    return json.loads(p.read_text()) if p.is_file() else {}


def registrar(**dados):
    p=estado_path()
    tmp=p.with_suffix("."+uuid4().hex)
    with tmp.open("x") as f:
        os.fchmod(f.fileno(),0o600)
        json.dump(dict(estado(),**dados),f)
    tmp.replace(p)


@contextmanager
def exclusivo():
    with estado_path().with_suffix(".lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def criar(automatico=False):
    with exclusivo():
        try:
            return capturar(automatico)
        except Exception as exc:
            erro="Falha na cópia. Confira integridade, espaço e permissões."
            if isinstance(exc,OSError):
                erro=exc.strerror or erro
            registrar(erro=erro)
            raise


def capturar(automatico):
    base=destino()
    banco=caminho_banco().resolve()
    if base==banco.parent or any(base.is_relative_to(x) for x in (raiz(),originais(),RAIZ.resolve())):
        raise ValueError("Use destino fora do projeto e das árvores de arquivos.")
    base.mkdir(parents=True,exist_ok=True,mode=0o700)
    if base.stat().st_mode & 0o077:
        raise ValueError("Destino precisa de permissão 0700.")
    with TemporaryDirectory(dir=base) as tmp, abrir(banco) as db:
        pasta=Path(tmp)
        inicial=db.execute("pragma data_version").fetchone()
        with closing(sqlite3.connect(pasta/BANCO)) as copia:
            db.backup(copia)
            copia.execute("pragma journal_mode=delete")
        info,refs=conferir(pasta/BANCO)
        if info["erros"]:
            raise ValueError("Há arquivos ausentes ou alterados. Confira a consistência.")
        fontes={BANCO:pasta/BANCO}
        for n in refs:
            grupo,rel=n.split("/",1)
            fontes[n]=arquivo(raiz() if grupo=="exportacoes" else originais(),rel)
        ausentes=[]
        for tipo in MODELOS:
            p=modelo(tipo)
            if p.is_file() and not p.is_symlink() and p.suffix.lower()==".docx":
                from .documentos import abrir as abrir_modelo
                abrir_modelo(p.read_bytes(),tipo=="servico")
                fontes["modelos/"+tipo+".docx"]=p
            else:
                ausentes.append(tipo)
        dados={n:[p.stat().st_size,hash_arquivo(p)] for n,p in fontes.items()}
        chave=resumo(json.dumps(dados,sort_keys=True).encode())
        if automatico and estado().get("chave")==chave and (base/estado()["arquivo"]).is_file():
            registrar(erro=None)
            return None
        instante=agora()
        manifesto=dict(info,formato=1,data=instante.isoformat(),arquivos=dados,modelos_ausentes=ausentes,
                       dependencias=["LibreOffice Writer","ambiente Python"],efemeros="Seleções não salvas ficam fora.")
        pacote=pasta/"copia.zip"
        with ZipFile(pacote,"x",ZIP_DEFLATED) as z:
            for n,p in fontes.items():
                z.write(p,n)
            z.writestr("manifesto.json",json.dumps(manifesto,ensure_ascii=False))
        pacote.chmod(0o600)
        with TemporaryDirectory(dir=pasta) as teste:
            verificar(pacote,Path(teste))
        if inicial!=db.execute("pragma data_version").fetchone() or any(hash_arquivo(p)!=dados[n][1] for n,p in fontes.items()):
            raise ValueError("Dados mudaram durante a captura. Repita a cópia.")
        nome=instante.strftime("JCX-%Y%m%d-%H%M%S-")+uuid4().hex+".zip"
        os.link(pacote,base/nome)
        registrar(arquivo=nome,chave=chave,sucesso=manifesto["data"],erro=None,
                  pendencias=info["sem_original"]+len(info["orfaos"])+len(ausentes))
        return base/nome


def diario():
    e=estado()
    if e.get("auto") and (not e.get("sucesso","").startswith(agora().date().isoformat())
                          or not (destino()/e.get("arquivo","")).is_file()):
        criar(True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("acao",choices=["criar","restaurar","conferir"])
    parser.add_argument("args",nargs="*")
    a=parser.parse_args()
    if a.acao=="restaurar" and len(a.args)==2:
        print(restaurar(Path(a.args[0]),Path(a.args[1])))
    elif a.acao=="criar":
        print(criar())
    elif a.acao=="conferir":
        print(conferir()[0])
    else:
        parser.error("restaurar PACOTE DIRETORIO_NOVO")
