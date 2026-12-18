"""orcamentos

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-17 11:30:44.097430

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('nota_local',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('referencia', sa.String(), nullable=False),
        sa.Column('resumo', sa.JSON(), nullable=False),
        sa.Column('importada_em', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('referencia')
    )
    op.create_table('exportacao',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('orcamento_id', sa.Integer(), nullable=False),
        sa.Column('versao', sa.Integer(), nullable=False),
        sa.Column('assinatura', sa.String(), nullable=False),
        sa.Column('dados', sa.JSON(), nullable=False),
        sa.Column('criada_em', sa.DateTime(), nullable=False),
        sa.Column('pasta', sa.String(), nullable=False),
        sa.Column('hash_docx', sa.String(), nullable=False),
        sa.Column('hash_pdf', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['orcamento_id'], ['documento.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('orcamento_id', 'assinatura'),
        sa.UniqueConstraint('pasta')
    )
    op.create_table('vinculo',
        sa.Column('orcamento_id', sa.Integer(), nullable=False),
        sa.Column('nota_id', sa.Integer(), nullable=True),
        sa.Column('venda_id', sa.Integer(), nullable=True),
        sa.CheckConstraint('nota_id IS NOT NULL OR venda_id IS NOT NULL'),
        sa.ForeignKeyConstraint(['nota_id'], ['nota_local.id'], ),
        sa.ForeignKeyConstraint(['orcamento_id'], ['documento.id'], ),
        sa.ForeignKeyConstraint(['venda_id'], ['documento.id'], ),
        sa.PrimaryKeyConstraint('orcamento_id'),
        sa.UniqueConstraint('venda_id')
    )

    # O conteúdo confirmado nunca é editado. Só a primeira conclusão do PDF
    # pode atualizar a versão originalmente gravada com o DOCX.
    for tabela in ("nota_local", "exportacao"):
        op.execute(f"""CREATE TRIGGER proteger_{tabela}_exclusao
            BEFORE DELETE ON {tabela}
            BEGIN SELECT RAISE(ABORT, 'Registro imutável'); END""")
    op.execute("""CREATE TRIGGER proteger_nota_local
        BEFORE UPDATE ON nota_local
        BEGIN SELECT RAISE(ABORT, 'Origem imutável'); END""")
    op.execute("""CREATE TRIGGER proteger_exportacao
        BEFORE UPDATE ON exportacao
        WHEN OLD.hash_pdf IS NOT NULL OR NEW.hash_pdf IS NULL
          OR NEW.id != OLD.id OR NEW.orcamento_id != OLD.orcamento_id
          OR NEW.versao != OLD.versao OR NEW.assinatura != OLD.assinatura
          OR NEW.dados != OLD.dados OR NEW.criada_em != OLD.criada_em
          OR NEW.pasta != OLD.pasta OR NEW.hash_docx != OLD.hash_docx
        BEGIN SELECT RAISE(ABORT, 'Versão imutável'); END""")


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('vinculo')
    op.drop_table('exportacao')
    op.drop_table('nota_local')
