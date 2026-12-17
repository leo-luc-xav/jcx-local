import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def caminho_banco():
    return Path(os.environ.get("JCX_BANCO", RAIZ / "privado/jcx.sqlite3")).expanduser()
