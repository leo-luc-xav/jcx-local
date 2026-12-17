from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, create_engine, event

from .config import RAIZ, caminho_banco
from .validacoes import chave_busca


def conectar(caminho=None):
    arquivo = caminho_banco() if caminho is None else Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    engine = create_engine(URL.create("sqlite", database=str(arquivo.resolve())),
                           hide_parameters=True)

    @event.listens_for(engine, "connect")
    def configurar(db, _):
        db.isolation_level = None
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA recursive_triggers=ON")
        db.create_function("chave", 1, chave_busca, deterministic=True)

    @event.listens_for(engine, "begin")
    def iniciar(conexao):
        conexao.exec_driver_sql("BEGIN")

    return engine


def migrar(engine):
    config = Config(str(RAIZ / "alembic.ini"))
    with engine.begin() as conexao:
        config.attributes["connection"] = conexao
        command.upgrade(config, "head")
