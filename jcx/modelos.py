from sqlalchemy import (JSON, LargeBinary, Boolean, CheckConstraint, Column, DateTime, ForeignKey,
                        Integer, MetaData, String, Table, UniqueConstraint)

metadata = MetaData()


def identificador():
    return Column("id", Integer, primary_key=True)


def campos(nomes, obrigatorio=False):
    return [Column(nome, String, nullable=not obrigatorio) for nome in nomes.split()]


def datas():
    return [Column(nome, DateTime, nullable=False) for nome in ("criado_em", "atualizado_em")]


def endereco(escola=False):
    return [
        *campos("logradouro numero bairro municipio uf", True),
        *campos("complemento"),
        *campos("cep ibge", not escola),
    ]


empresa = Table(
    "empresa", metadata, identificador(),
    *campos("razao_social porte regime crt", True),
    *campos("fantasia ie im telefone email serie"),
    Column("cnpj", String, nullable=False, unique=True),
    *endereco(), Column("configuracoes", JSON),
)

cliente = Table(
    "cliente", metadata, identificador(),
    *campos("nome natureza papel", True),
    *campos("fantasia ie telefone email"),
    Column("documento", String, nullable=False, unique=True),
    *endereco(), Column("ativo", Boolean, nullable=False), *datas(),
    CheckConstraint("papel IN ('COMUM','MUNICIPIO','CEC')"),
    CheckConstraint("(natureza='PF' AND papel='COMUM' AND length(documento)=11) OR "
                    "(natureza='PJ' AND length(documento)=14)"),
)

escola = Table(
    "escola", metadata, identificador(), *campos("nome", True), *campos("cre"),
    Column("designacao", String, nullable=False, unique=True),
    CheckConstraint("length(designacao)=7 AND designacao NOT GLOB '*[^0-9]*'"),
    *endereco(True),
    Column("municipio_id", ForeignKey("cliente.id"), nullable=False, index=True),
    Column("cec_id", ForeignKey("cliente.id"), unique=True),
    Column("ativo", Boolean, nullable=False), *datas(),
    CheckConstraint("municipio_id <> cec_id"),
)

documento = Table(
    "documento", metadata, identificador(), *campos("tipo modalidade", True),
    Column("cliente_id", ForeignKey("cliente.id"), index=True),
    Column("escola_id", ForeignKey("escola.id"), index=True),
    *campos("escola_manual adicionais", True),
    Column("arquivado", Boolean, nullable=False),
    Column("versao", Integer, nullable=False), *datas(),
    CheckConstraint("tipo IN ('NFE','ORC_VENDA','ORC_SERVICO')"),
    CheckConstraint("modalidade IN ('MUNICIPAL','CEC','PF','DIRETA')"),
)

item = Table(
    "item", metadata, identificador(),
    Column("documento_id", ForeignKey("documento.id"), nullable=False),
    Column("posicao", Integer, nullable=False),
    *campos("codigo descricao ncm unidade"),
    Column("quantidade", Integer), Column("unitario", Integer), Column("total", Integer),
    UniqueConstraint("documento_id", "posicao"),
    CheckConstraint("posicao > 0"),
    CheckConstraint("quantidade IS NULL OR (typeof(quantidade)='integer' AND quantidade>0)"),
    CheckConstraint("unitario IS NULL OR (typeof(unitario)='integer' AND unitario>=0)"),
    CheckConstraint("total IS (quantidade * unitario) AND typeof(total) IN ('null','integer')"),
)

evento = Table(
    "evento", metadata, identificador(),
    Column("documento_id", ForeignKey("documento.id"), nullable=False, index=True),
    Column("instante", DateTime, nullable=False), *campos("tipo", True), *campos("autor"),
    Column("antes", JSON, nullable=False), Column("depois", JSON, nullable=False),
)

snapshot = Table(
    "snapshot", metadata,
    Column("documento_id", ForeignKey("documento.id"), primary_key=True),
    Column("instante", DateTime, nullable=False),
    Column("dados", JSON, nullable=False),
)

nota_local = Table(
    "nota_local", metadata, identificador(),
    Column("referencia", String, unique=True, nullable=False),
    Column("resumo", JSON, nullable=False),
    Column("importada_em", DateTime, nullable=False),
)

vinculo = Table(
    "vinculo", metadata,
    Column("orcamento_id", ForeignKey("documento.id"), primary_key=True),
    Column("nota_id", ForeignKey("nota_local.id")),
    Column("venda_id", ForeignKey("documento.id"), unique=True),
    CheckConstraint("nota_id IS NOT NULL OR venda_id IS NOT NULL"),
)

exportacao = Table(
    "exportacao", metadata, identificador(),
    Column("orcamento_id", ForeignKey("documento.id"), nullable=False),
    Column("versao", Integer, nullable=False),
    Column("assinatura", String, nullable=False),
    Column("dados", JSON, nullable=False),
    Column("criada_em", DateTime, nullable=False),
    Column("pasta", String, nullable=False, unique=True),
    Column("hash_docx", String, nullable=False),
    Column("hash_pdf", String),
    UniqueConstraint("orcamento_id", "assinatura"),
)

lote = Table(
    "lote", metadata, identificador(),
    Column("orcamento_id", ForeignKey("documento.id"), nullable=False),
    Column("assinatura", String, nullable=False),
    Column("modelos", String, nullable=False),
    Column("dados", JSON, nullable=False),
    Column("criada_em", DateTime, nullable=False),
    UniqueConstraint("orcamento_id", "assinatura", "modelos"),
)

anexo = Table(
    "anexo", metadata, identificador(),
    Column("lote_id", ForeignKey("lote.id"), nullable=False),
    *campos("nome sha256", True),
    Column("fornecedor", String),
    Column("conteudo", LargeBinary, nullable=False),
    UniqueConstraint("lote_id", "sha256"),
)

nfse = Table("nfse", metadata, identificador(),
    Column("referencia", String, unique=True, nullable=False),
    Column("resumo", JSON, nullable=False),
    Column("importada_em", DateTime, nullable=False))

servico = Table("servico", metadata,
    Column("documento_id", ForeignKey("documento.id"), primary_key=True),
    Column("nfse_id", ForeignKey("nfse.id")),
    *campos("nome endereco descricao data", True),
    Column("valor", Integer),
    CheckConstraint("valor IS NULL OR valor > 0"))

def referencia_nota():
    return (Column("venda_id",ForeignKey("nota_local.id"),unique=True),
            Column("servico_id",ForeignKey("nfse.id"),unique=True),
            CheckConstraint("(venda_id IS NULL) != (servico_id IS NULL)"))


original = Table("original",metadata,identificador(),*referencia_nota(),
    Column("sha256",String,nullable=False,unique=True),
    Column("arquivado_em",DateTime,nullable=False))

classificacao = Table("classificacao",metadata,identificador(),*referencia_nota(),
    Column("escola_id",ForeignKey("escola.id")),
    Column("cliente_id",ForeignKey("cliente.id")),
    *campos("modalidade situacao evidencia"),
    Column("atualizado_em",DateTime,nullable=False))
