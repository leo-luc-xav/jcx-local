from contextlib import closing
import warnings
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from alembic.config import Config
from alembic import command

from jcx import backup, banco, rascunhos
from jcx.config import RAIZ


class Backup(unittest.TestCase):
    def setUp(self):
        self.p=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ,JCX_BANCO=str(self.p/"base.db"),
            JCX_EXPORTACOES=str(self.p/"exports"),JCX_BACKUPS=str(self.p/"backups"),
            JCX_ORIGINAIS=str(self.p/"xml")))
        self.e=banco.conectar()
        self.addCleanup(self.e.dispose)
        cfg=Config(str(RAIZ/"alembic.ini"))
        with self.e.begin() as db:
            cfg.attributes["connection"]=db
            command.upgrade(cfg,"0005")
            rascunhos.criar(db,"ORC_VENDA")
        with closing(sqlite3.connect(self.p/"base.db")) as db:
            self.assertEqual(db.execute("pragma journal_mode=wal").fetchone()[0],"wal")

    def test_reabrir(self):
        arq=backup.criar()
        alvo=self.p/"restaurado"
        self.assertEqual(backup.restaurar(arq,alvo)["documento"],1)
        with self.assertRaises(ValueError):
            backup.restaurar(arq,alvo)
        copia=banco.conectar(alvo/backup.BANCO)
        self.addCleanup(copia.dispose)
        banco.migrar(copia)
        with copia.connect() as db:
            self.assertEqual(rascunhos.carregar(db,1)["tipo"],"ORC_VENDA")

    def test_corrompido(self):
        arq=backup.criar()
        for nome in ("../fora","extra","/absoluto","ausente","alterado"):
            with ZipFile(arq) as src, ZipFile(self.p/"ruim.zip","w") as dst:
                for n in src.namelist():
                    if n==backup.BANCO and nome=="ausente":
                        continue
                    dst.writestr(n,b"corrompido" if n==backup.BANCO and nome=="alterado" else src.read(n))
                if nome not in ("ausente","alterado"):
                    dst.writestr(nome,b"x")
            with self.assertRaises(ValueError):
                backup.restaurar(self.p/"ruim.zip",self.p/"restaurado")
            self.assertFalse((self.p/"restaurado").exists())

    def test_interrupcao(self):
        for alvo in ("verificar","os.link"):
            with patch("jcx.backup."+alvo,side_effect=PermissionError("simulada")),self.assertRaises(PermissionError):
                backup.criar()
            self.assertFalse(list((self.p/"backups").glob("*.zip")))
            self.assertTrue(backup.estado()["erro"])

    def test_diario(self):
        backup.registrar(auto=True)
        backup.diario()
        backup.registrar(sucesso="2020-01-01")
        backup.diario()
        self.assertEqual(len(list((self.p/"backups").glob("*.zip"))),1)
        with self.e.begin() as db:
            rascunhos.criar(db)
        backup.diario()
        self.assertEqual(len(list((self.p/"backups").glob("*.zip"))),2)

    def test_concorrencia(self):
        verificar=backup.verificar
        def mudar(*args):
            verificar(*args)
            with self.e.begin() as db:
                rascunhos.criar(db)
        with patch.object(backup,"verificar",side_effect=mudar),self.assertRaisesRegex(ValueError,"mudaram"):
            backup.criar()
        self.assertFalse(list((self.p/"backups").glob("*.zip")))

    def test_repetido(self):
        pacote=backup.criar()
        with warnings.catch_warnings(),ZipFile(pacote,"a") as z:
            warnings.simplefilter("ignore",UserWarning)
            z.writestr("manifesto.json",b"{}")
        with self.assertRaises(ValueError):
            backup.restaurar(pacote,self.p/"destino")
