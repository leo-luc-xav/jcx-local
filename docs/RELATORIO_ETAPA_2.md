# Relatório da etapa 2 • JCX Local

**Resultado local em 16/12/2026** — 44 testes aprovados, 0 falhas, 0 erros.
O Git estava limpo antes da execução. Os 12 testes do leitor passaram antes
das edições e novamente na suíte final. Foram adicionados 32 testes de
persistência e regras de negócio, cobrindo os 28 cenários solicitados.

## Entrega

Os serviços Python usam SQLAlchemy Core e SQLite, sem dependência de interface.
Alembic instala a revisão inicial. A empresa tem porte e regime separados.
Clientes têm natureza e papel comercial próprios. A escola referencia um
município e até um CEC exclusivo. O destinatário é resolvido pela modalidade
e o endereço fiscal permanece separado do escolar.

Um cabeçalho com versão atende aos três tipos de rascunho. Itens são ordenados
e admitem repetições. A entrada monetária usa Decimal e o banco guarda centavos
inteiros. O histórico inicial HIS-01 registra diferenças na mesma transação.
O arquivamento com snapshot conserva os dados dos cadastros e do documento.
Veja o [diagrama, dicionário e decisões de modelagem](BANCO_DE_DADOS.md).

## Estrutura e inventário

A árvore mostra os arquivos do projeto. **+** indica criação e **M** indica
modificação. Os demais foram preservados. O ambiente virtual e os caches
locais ficam fora do inventário.

```text
.
├── .gitignore                         M
├── ADENDO_0.8.md
├── AGENTS.md
├── PRIMEIRO_PROMPT.md
├── README.md                          M
├── alembic.ini                        +
├── requirements.txt                   +
├── leitor_nfe.py
├── test_leitor_nfe.py
├── amostras/
│   ├── teste-87.xml
│   └── teste-88.xml
├── docs/
│   ├── BANCO_DE_DADOS.md              +
│   ├── RELATORIO_ETAPA_2.md           +
│   ├── REQUISITOS.md
│   └── ROTEIRO.md                     M
├── jcx/
│   ├── __init__.py                    +
│   ├── banco.py                       +
│   ├── cadastros.py                   +
│   ├── config.py                      +
│   ├── modelos.py                     +
│   ├── rascunhos.py                   +
│   ├── validacoes.py                  +
│   └── vendas.py                      +
├── migracoes/
│   ├── README                         +
│   ├── env.py                         +
│   ├── script.py.mako                 +
│   └── versions/
│       └── 0001_inicial.py            +
├── referencia/
│   └── extratores.py.txt
└── tests/
    ├── __init__.py                    +
    └── test_etapa2.py                 +
```

Foram criados 18 arquivos e modificados 3. O adendo disponível na raiz foi
consultado. A API `ler_nfe`, a `Nota` imutável e as amostras foram preservadas.
Não houve commit ou push.

## Reprodução em banco temporário

Na raiz, com a rede disponível apenas se precisar instalar as dependências,
execute em um subshell para não alterar a configuração do terminal principal.

```sh
(
  set -e
  source .venv/bin/activate
  python -m pip install -r requirements.txt
  python -m pip check
  export JCX_BANCO="$(mktemp -d)/limpo.sqlite3"
  alembic upgrade head
  alembic current
  alembic check
  alembic upgrade head
  python -m unittest discover -v
  python - <<'PY'
from jcx.banco import conectar
with conectar().connect() as db:
    assert db.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
    assert not db.exec_driver_sql("PRAGMA foreign_key_check").all()
    assert db.exec_driver_sql("SELECT count(*) FROM documento").scalar() == 0
    assert db.exec_driver_sql("SELECT count(*) FROM sqlite_master WHERE type='trigger'").scalar() == 4
PY
  git diff --check
  git status --short --untracked-files=all
)
```

Para uma demonstração manual, execute o [exemplo do README](../README.md#exemplo-dos-serviços).
Ele cria um município fictício, uma escola e um rascunho, salva itens e lê o
resultado em outra transação.

| Verificação executada | Resultado |
| --- | --- |
| Ambiente existente | Python 3.13.5, SQLAlchemy 2.1.10 e Alembic 1.20.1. Dependências consistentes pelo pip check. |
| Migração e repetição | Banco vazio inicializado em 0001 (head). Segundo upgrade sem mudanças. Alembic check sem divergência. |
| SQLite | Integridade ok, zero referências inválidas, quatro triggers. A suíte deixou o banco de conferência sem documentos. |
| Cadastros e vendas | CPF e CNPJ, duplicidade, acentos, papéis, zeros, CEC, endereços e mudança de modalidade aprovados. |
| Rascunhos | Recuperação em novo motor, cópia, edição incremental, reordenação, 50 produtos, valores exatos e rejeição de dados inválidos aprovados. |
| Histórico | Troca de destinatário persistida, ausência de eventos redundantes, proteção contra edição, rollback por falha de auditoria e preservação após alteração cadastral aprovados. |
| Demonstração do README | Saída 0.30 e evento valores, com dados fictícios. |
| Revisão | git diff --check sem erros. Leitor, testes originais e requisitos sem diferenças. Conferidos também os arquivos novos. |

## Decisões e limites

- A etapa 2 requer Python 3.11 ou superior pela versão escolhida do SQLAlchemy.
  O leitor independente conserva os requisitos anteriores. Validação apenas
  no ambiente Debian disponível, sem ensaio de carga ou acesso simultâneo em rede.
- Natureza e papel são fixos no cadastro. DIRETA permite orçamento avulso.
  A escolha de destinatário para outros municípios ainda requer confirmação
  operacional. A série, o CRT e as opções de emissão precisam de validação fiscal.
- A validação dos identificadores é local e matemática. Nenhum serviço externo
  de consulta cadastral foi utilizado. O banco local depende das permissões do
  sistema de arquivos. Use somente dados fictícios durante o desenvolvimento.
- O salvamento incremental depende da chamada ao serviço. A futura interface
  definirá frequência e tratamento de conflitos. O histórico atual registra
  ações do rascunho. Versões completas de orçamento e linha do tempo visual
  permanecem para as etapas previstas. O snapshot local não emite nem autoriza nota.
- Sem etapa 3, importação de planilhas, ajuste proporcional, geração de arquivos,
  certificado, SEFAZ, produção, pagamentos ou recebimentos. Não foram executados
  testes fiscais nem testes com bases reais.
