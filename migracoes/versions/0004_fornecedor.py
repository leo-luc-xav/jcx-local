"""Identifica o fornecedor declarado para originais autorizados."""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"


def upgrade():
    op.add_column("anexo", sa.Column("fornecedor", sa.String(), nullable=True))


def downgrade():
    op.drop_column("anexo", "fornecedor")
