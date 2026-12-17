from alembic import context

from jcx.banco import conectar
from jcx.modelos import metadata


def executar(conexao):
    context.configure(connection=conexao, target_metadata=metadata, transactional_ddl=True)
    with context.begin_transaction():
        context.run_migrations()


conexao = context.config.attributes.get("connection")
if conexao is not None:
    executar(conexao)
else:
    engine = conectar()
    try:
        with engine.begin() as conexao:
            executar(conexao)
    finally:
        engine.dispose()
