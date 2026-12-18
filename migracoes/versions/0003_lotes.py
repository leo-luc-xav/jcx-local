"""lotes

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17 12:59:20.062897

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('lote',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('orcamento_id', sa.Integer(), nullable=False),
    sa.Column('assinatura', sa.String(), nullable=False),
    sa.Column('modelos', sa.String(), nullable=False),
    sa.Column('dados', sa.JSON(), nullable=False),
    sa.Column('criada_em', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['orcamento_id'], ['documento.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('orcamento_id', 'assinatura', 'modelos')
    )
    op.create_table('anexo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('lote_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(), nullable=False),
    sa.Column('sha256', sa.String(), nullable=False),
    sa.Column('conteudo', sa.LargeBinary(), nullable=False),
    sa.ForeignKeyConstraint(['lote_id'], ['lote.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('lote_id', 'sha256')
    )
    op.execute("""INSERT INTO lote(id,orcamento_id,assinatura,modelos,dados,criada_em)
                  SELECT id,orcamento_id,assinatura,'classico',dados,criada_em FROM exportacao""")
    for tabela in ("lote","anexo"):
        for acao in ("UPDATE","DELETE"):
            op.execute(f"""CREATE TRIGGER preservar_{tabela}_{acao} BEFORE {acao} ON {tabela}
                           BEGIN SELECT RAISE(ABORT,'Registro imutável'); END""")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('anexo')
    op.drop_table('lote')
