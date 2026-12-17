"""inicial

Revision ID: 0001
Revises:
Create Date: 2026-12-16 18:30:07.141105

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('cliente',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nome', sa.String(), nullable=False),
        sa.Column('natureza', sa.String(), nullable=False),
        sa.Column('papel', sa.String(), nullable=False),
        sa.Column('fantasia', sa.String(), nullable=True),
        sa.Column('ie', sa.String(), nullable=True),
        sa.Column('telefone', sa.String(), nullable=True),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('documento', sa.String(), nullable=False),
        sa.Column('logradouro', sa.String(), nullable=False),
        sa.Column('numero', sa.String(), nullable=False),
        sa.Column('bairro', sa.String(), nullable=False),
        sa.Column('municipio', sa.String(), nullable=False),
        sa.Column('uf', sa.String(), nullable=False),
        sa.Column('complemento', sa.String(), nullable=True),
        sa.Column('cep', sa.String(), nullable=False),
        sa.Column('ibge', sa.String(), nullable=False),
        sa.Column('ativo', sa.Boolean(), nullable=False),
        sa.Column('criado_em', sa.DateTime(), nullable=False),
        sa.Column('atualizado_em', sa.DateTime(), nullable=False),
        sa.CheckConstraint("(natureza='PF' AND papel='COMUM' AND length(documento)=11) OR (natureza='PJ' AND length(documento)=14)"),
        sa.CheckConstraint("papel IN ('COMUM','MUNICIPIO','CEC')"),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('documento')
    )
    op.create_table('empresa',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('razao_social', sa.String(), nullable=False),
        sa.Column('porte', sa.String(), nullable=False),
        sa.Column('regime', sa.String(), nullable=False),
        sa.Column('crt', sa.String(), nullable=False),
        sa.Column('fantasia', sa.String(), nullable=True),
        sa.Column('ie', sa.String(), nullable=True),
        sa.Column('im', sa.String(), nullable=True),
        sa.Column('telefone', sa.String(), nullable=True),
        sa.Column('email', sa.String(), nullable=True),
        sa.Column('serie', sa.String(), nullable=True),
        sa.Column('cnpj', sa.String(), nullable=False),
        sa.Column('logradouro', sa.String(), nullable=False),
        sa.Column('numero', sa.String(), nullable=False),
        sa.Column('bairro', sa.String(), nullable=False),
        sa.Column('municipio', sa.String(), nullable=False),
        sa.Column('uf', sa.String(), nullable=False),
        sa.Column('complemento', sa.String(), nullable=True),
        sa.Column('cep', sa.String(), nullable=False),
        sa.Column('ibge', sa.String(), nullable=False),
        sa.Column('configuracoes', sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('cnpj')
    )
    op.create_table('escola',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('nome', sa.String(), nullable=False),
        sa.Column('cre', sa.String(), nullable=True),
        sa.Column('designacao', sa.String(), nullable=False),
        sa.Column('logradouro', sa.String(), nullable=False),
        sa.Column('numero', sa.String(), nullable=False),
        sa.Column('bairro', sa.String(), nullable=False),
        sa.Column('municipio', sa.String(), nullable=False),
        sa.Column('uf', sa.String(), nullable=False),
        sa.Column('complemento', sa.String(), nullable=True),
        sa.Column('cep', sa.String(), nullable=True),
        sa.Column('ibge', sa.String(), nullable=True),
        sa.Column('municipio_id', sa.Integer(), nullable=False),
        sa.Column('cec_id', sa.Integer(), nullable=True),
        sa.Column('ativo', sa.Boolean(), nullable=False),
        sa.Column('criado_em', sa.DateTime(), nullable=False),
        sa.Column('atualizado_em', sa.DateTime(), nullable=False),
        sa.CheckConstraint("length(designacao)=7 AND designacao NOT GLOB '*[^0-9]*'"),
        sa.CheckConstraint('municipio_id <> cec_id'),
        sa.ForeignKeyConstraint(['cec_id'], ['cliente.id'], ),
        sa.ForeignKeyConstraint(['municipio_id'], ['cliente.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('cec_id'),
        sa.UniqueConstraint('designacao')
    )
    op.create_index(op.f('ix_escola_municipio_id'), 'escola', ['municipio_id'], unique=False)
    op.create_table('documento',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(), nullable=False),
        sa.Column('modalidade', sa.String(), nullable=False),
        sa.Column('cliente_id', sa.Integer(), nullable=True),
        sa.Column('escola_id', sa.Integer(), nullable=True),
        sa.Column('escola_manual', sa.String(), nullable=False),
        sa.Column('adicionais', sa.String(), nullable=False),
        sa.Column('arquivado', sa.Boolean(), nullable=False),
        sa.Column('versao', sa.Integer(), nullable=False),
        sa.Column('criado_em', sa.DateTime(), nullable=False),
        sa.Column('atualizado_em', sa.DateTime(), nullable=False),
        sa.CheckConstraint("modalidade IN ('MUNICIPAL','CEC','PF','DIRETA')"),
        sa.CheckConstraint("tipo IN ('NFE','ORC_VENDA','ORC_SERVICO')"),
        sa.ForeignKeyConstraint(['cliente_id'], ['cliente.id'], ),
        sa.ForeignKeyConstraint(['escola_id'], ['escola.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_documento_cliente_id'), 'documento', ['cliente_id'], unique=False)
    op.create_index(op.f('ix_documento_escola_id'), 'documento', ['escola_id'], unique=False)
    op.create_table('evento',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('documento_id', sa.Integer(), nullable=False),
        sa.Column('instante', sa.DateTime(), nullable=False),
        sa.Column('tipo', sa.String(), nullable=False),
        sa.Column('autor', sa.String(), nullable=True),
        sa.Column('antes', sa.JSON(), nullable=False),
        sa.Column('depois', sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(['documento_id'], ['documento.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_evento_documento_id'), 'evento', ['documento_id'], unique=False)
    op.create_table('item',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('documento_id', sa.Integer(), nullable=False),
        sa.Column('posicao', sa.Integer(), nullable=False),
        sa.Column('codigo', sa.String(), nullable=True),
        sa.Column('descricao', sa.String(), nullable=True),
        sa.Column('ncm', sa.String(), nullable=True),
        sa.Column('unidade', sa.String(), nullable=True),
        sa.Column('quantidade', sa.Integer(), nullable=True),
        sa.Column('unitario', sa.Integer(), nullable=True),
        sa.Column('total', sa.Integer(), nullable=True),
        sa.CheckConstraint("quantidade IS NULL OR (typeof(quantidade)='integer' AND quantidade>0)"),
        sa.CheckConstraint("total IS (quantidade * unitario) AND typeof(total) IN ('null','integer')"),
        sa.CheckConstraint("unitario IS NULL OR (typeof(unitario)='integer' AND unitario>=0)"),
        sa.CheckConstraint('posicao > 0'),
        sa.ForeignKeyConstraint(['documento_id'], ['documento.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('documento_id', 'posicao')
    )
    op.create_table('snapshot',
        sa.Column('documento_id', sa.Integer(), nullable=False),
        sa.Column('instante', sa.DateTime(), nullable=False),
        sa.Column('dados', sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(['documento_id'], ['documento.id'], ),
        sa.PrimaryKeyConstraint('documento_id')
    )
    for tabela in ("evento", "snapshot"):
        for acao in ("UPDATE", "DELETE"):
            op.execute(f"""
                CREATE TRIGGER bloquear_{tabela}_{acao}
                BEFORE {acao} ON {tabela}
                BEGIN SELECT RAISE(ABORT, 'Registro imutável'); END
            """)



def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('snapshot')
    op.drop_table('item')
    op.drop_index(op.f('ix_evento_documento_id'), table_name='evento')
    op.drop_table('evento')
    op.drop_index(op.f('ix_documento_escola_id'), table_name='documento')
    op.drop_index(op.f('ix_documento_cliente_id'), table_name='documento')
    op.drop_table('documento')
    op.drop_index(op.f('ix_escola_municipio_id'), table_name='escola')
    op.drop_table('escola')
    op.drop_table('empresa')
    op.drop_table('cliente')
