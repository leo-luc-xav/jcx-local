from sqlalchemy import (JSON, Boolean, CheckConstraint, Column, DateTime, ForeignKey,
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
