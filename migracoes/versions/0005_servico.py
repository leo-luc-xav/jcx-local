"""servico

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18 11:00:47.291824

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('nfse',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('referencia', sa.String(), nullable=False),
    sa.Column('resumo', sa.JSON(), nullable=False),
    sa.Column('importada_em', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('referencia')
    )
    op.create_table('servico',
    sa.Column('documento_id', sa.Integer(), nullable=False),
    sa.Column('nfse_id', sa.Integer(), nullable=True),
    sa.Column('nome', sa.String(), nullable=False),
    sa.Column('endereco', sa.String(), nullable=False),
    sa.Column('descricao', sa.String(), nullable=False),
    sa.Column('data', sa.String(), nullable=False),
    sa.Column('valor', sa.Integer(), nullable=True),
    sa.CheckConstraint('valor IS NULL OR valor > 0'),
    sa.ForeignKeyConstraint(['documento_id'], ['documento.id'], ),
    sa.ForeignKeyConstraint(['nfse_id'], ['nfse.id'], ),
    sa.PrimaryKeyConstraint('documento_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('servico')
    op.drop_table('nfse')
