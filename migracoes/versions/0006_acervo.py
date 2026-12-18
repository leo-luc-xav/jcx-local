"""acervo

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-18 11:24:29.212984

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('original',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('venda_id', sa.Integer(), nullable=True),
    sa.Column('servico_id', sa.Integer(), nullable=True),
    sa.Column('sha256', sa.String(), nullable=False),
    sa.Column('arquivado_em', sa.DateTime(), nullable=False),
    sa.CheckConstraint('(venda_id IS NULL) != (servico_id IS NULL)'),
    sa.ForeignKeyConstraint(['servico_id'], ['nfse.id'], ),
    sa.ForeignKeyConstraint(['venda_id'], ['nota_local.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('servico_id'),
    sa.UniqueConstraint('sha256'),
    sa.UniqueConstraint('venda_id')
    )
    op.create_table('classificacao',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('venda_id', sa.Integer(), nullable=True),
    sa.Column('servico_id', sa.Integer(), nullable=True),
    sa.Column('escola_id', sa.Integer(), nullable=True),
    sa.Column('cliente_id', sa.Integer(), nullable=True),
    sa.Column('modalidade', sa.String(), nullable=True),
    sa.Column('situacao', sa.String(), nullable=True),
    sa.Column('evidencia', sa.String(), nullable=True),
    sa.Column('atualizado_em', sa.DateTime(), nullable=False),
    sa.CheckConstraint('(venda_id IS NULL) != (servico_id IS NULL)'),
    sa.ForeignKeyConstraint(['cliente_id'], ['cliente.id'], ),
    sa.ForeignKeyConstraint(['escola_id'], ['escola.id'], ),
    sa.ForeignKeyConstraint(['servico_id'], ['nfse.id'], ),
    sa.ForeignKeyConstraint(['venda_id'], ['nota_local.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('servico_id'),
    sa.UniqueConstraint('venda_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('classificacao')
    op.drop_table('original')
