# JCX local • etapa 3.1

Interface local para notas fiscais em rascunho, orçamentos de venda e serviço,
cadastros e conferência. A prévia imprimível não tem validade fiscal.
O leitor da etapa 1 continua independente do banco e da interface.

## Início rápido no Debian

Na raiz do projeto, use Python 3.11 ou superior e o ambiente virtual existente.
Em instalação limpa, crie o ambiente uma vez com `python3 -m venv .venv`.

```sh
source .venv/bin/activate
python -m pip install -r requirements.txt
umask 077
export JCX_BANCO="$(mktemp -d)/jcx-etapa31.sqlite3"
alembic upgrade head
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8031 --no-access-log --no-proxy-headers
```

Abra [http://127.0.0.1:8031/](http://127.0.0.1:8031/) no próprio computador.
Use somente dados fictícios. Pare com Ctrl+C. Para reabrir a mesma base, execute
apenas o comando do Uvicorn no mesmo terminal, ou exporte de novo o caminho anterior.
Consulte o caminho com `echo "$JCX_BANCO"`. Cada execução de `mktemp -d` cria outro
diretório. Arquivos temporários podem ser removidos pelo sistema. Para conservar
uma base de desenvolvimento, escolha um caminho novo dentro de `privado/`.
Sem a variável, o padrão é `privado/jcx.sqlite3`. Evite usar a base normal em testes.

## Novidades da etapa 3.1

- **01, 02, 04 e 12** · Clientes começam em PJ. A ficha separa identificação, endereço e contato. Após cerca de 400 ms, um CNPJ válido de novo cliente é procurado localmente, inclusive entre os inativos. Se não existir e for numérico, somente o CNPJ vai à [Minha Receita](https://docs.minhareceita.org/como-usar/). CPF nunca é consultado externamente. CNPJ alfanumérico continua com preenchimento manual. Digitar um CEP completo envia apenas os oito dígitos ao [ViaCEP](https://viacep.com.br/). Confira a fonte ao lado de cada valor. Diferenças exigem aceite. Nenhuma sugestão salva a ficha automaticamente.
- **03** · No CEC salvo, use **Cadastrar escola vinculada**. Revise nome e endereço, digite a designação e escolha o município responsável. Cancelar mantém o cliente. Se houver vínculo, use **Abrir escola**.
- **05 e 06** · Pesquise pelo nome ou identificador. Use ↑, ↓ e Enter para selecionar, Escape ou Tab para sair sem trocar e × para limpar. Use **+ Cliente** e **+ Escola** sem sair do editor. O cadastro rápido de escola permite criar o CEC ou o município no mesmo fluxo. Salvar um cadastro é independente de salvar o documento.
- **07, 08 e 13** · Listagens mostram escola, destinatário, valor e horário de Brasília. Um traço indica valor ainda indisponível. **Todas** inclui notas não arquivadas. Por enquanto só existem rascunhos. Autorizadas e Canceladas ficam desativadas e não aparecem em orçamentos.
- **09 a 11** · A descrição cresce com o texto. Mova um produto pela alça, pelos botões ou por Alt + ↑/↓ com a alça em foco. Escape cancela o arraste. A ordem é salva junto com as edições. Reordenar invalida a prévia e impede desfazer um ajuste anterior. Use **Ajustar ao valor total** junto ao total fixo.

Consultas automáticas vêm ligadas. Desmarque **Consultas automáticas** antes de digitar para usar apenas os botões de consulta. A preferência é local ao navegador. Para impedir inclusive consultas manuais aos provedores, defina `export JCX_OFFLINE=1` antes de iniciar o servidor. Para voltar ao padrão use `unset JCX_OFFLINE` e reinicie. Não há consulta externa ao abrir uma página. A aplicação e os cadastros manuais funcionam sem internet.

Veja o [relatório da etapa 3.1](docs/RELATORIO_ETAPA_3_1.md) para reabrir a base desta demonstração, conferir os ensaios e localizar capturas.

## Usar a interface

1. Em **Cadastros**, preencha a empresa e cadastre os clientes. Escolha natureza
   jurídica e o papel Município ou CEC antes de vinculá-los a uma escola.
2. Em **Notas fiscais**, inicie uma venda e selecione a escola. A modalidade
   determina o destinatário. Para CPF, escolha a pessoa e informe a escola
   manualmente se necessário. Em **Orçamentos**, há também a modalidade Direta.
3. Adicione linhas com Tab entre os campos ou importe uma planilha de produtos.
   Confira a amostra, o cabeçalho e o mapeamento antes de confirmar. A colagem
   tabulada aceita Ctrl+V. Corrija linhas inválidas na origem antes de reaplicar.
4. Aguarde **Salvo**. Em falha, mantenha a aba aberta e tente **Salvar agora**.
   Em conflito, copie as mudanças locais que deseja conservar antes de recarregar.
   Após reiniciar o servidor, recarregue as abas para renovar o token.
5. Em uma venda, simule o ajuste de preços, revise e confirme se aplicável.
   Em **Conferir e visualizar**, siga os links para pendências ou abra a prévia.
   Use **Imprimir prévia** para verificar novamente a versão antes da impressão.

Consulte as [decisões e os limites da etapa 3](docs/RELATORIO_ETAPA_3.md).

## Ambiente e testes

SQLAlchemy Core e Alembic gerenciam o SQLite. FastAPI e Uvicorn servem as páginas
Jinja2. O defusedxml bloqueia DTD e entidades na leitura de XLSX. HTTPX atende aos
testes das rotas. CSS e JavaScript são locais.

```sh
source .venv/bin/activate
python -m pip check
export JCX_BANCO="$(mktemp -d)/teste.sqlite3"
alembic upgrade head
alembic current
alembic check
python -m unittest discover -v
git diff --check
```

Os testes criam bases próprias, mesmo com a variável configurada.
Faça backup antes de migrar uma base existente.

## Exemplo dos serviços

Com o ambiente ativo, execute o exemplo abaixo na raiz. Ele usa dados fictícios em
uma pasta temporária. A saída esperada é `0.30` e `valores`.

```sh
python - <<'PYTHON'
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from jcx.banco import conectar, migrar
from jcx.cadastros import salvar_cliente, salvar_escola, buscar_escolas
from jcx import rascunhos as r

with TemporaryDirectory() as pasta:
    engine = conectar(Path(pasta) / "exemplo.sqlite")
    migrar(engine)
    endereco = dict(logradouro="Rua Fiscal", numero="01", bairro="Centro",
                    municipio="Exemplo", uf="RJ", cep="00000001", ibge="0000001")
    with engine.begin() as db:
        municipio = salvar_cliente(db, nome="Prefeitura Exemplo", natureza="PJ",
                                   papel="MUNICIPIO", documento="00000001000136", **endereco)
        escola = salvar_escola(db, nome="Colégio Exemplo", designacao="0000001",
                               municipio_id=municipio, **dict(endereco, logradouro="Rua Escolar"))
        assert buscar_escolas(db, "colegio")[0]["id"] == escola
        nota = r.criar(db, escola_id=escola)
        versao = r.carregar(db, nota)["versao"]
        r.salvar(db, nota, versao=versao, autor="local",
                 itens=[dict(descricao="Papel", quantidade=3, unitario=Decimal("0.10"))])
    with engine.connect() as db:
        print(r.carregar(db, nota)["itens"][0]["total"])
        print(r.historico(db, nota)[-1]["tipo"])
    engine.dispose()
PYTHON
```

Use `engine.begin()` por operação ou grupo atômico. Trate exceções **fora** do
bloco para garantir rollback. Dados inválidos ou ausentes geram `ValueError`.
Violações de unicidade e de referências geram `sqlalchemy.exc.IntegrityError`.
Em caso de conflito de versão ou banco ocupado, recarregue antes de decidir
sobre uma nova tentativa. Evite registrar os dados da operação.

- `salvar_empresa(db, razao_social=..., cnpj=..., crt=..., **endereco)` cria o emitente.
  Os serviços de cadastro retornam o ID. Para editar, informe o ID como segundo
  argumento e apenas os campos alterados. Exemplo de inativação em uma transação
  é `salvar_cliente(db, municipio, ativo=False)`.
- `r.salvar(db, nota, modalidade="CEC")` exige o vínculo com o CEC da escola.
  Use `modalidade="PF", cliente_id=cpf_id` para pessoa física. Para orçamentos
  avulsos, use `r.criar(db, "ORC_VENDA", modalidade="DIRETA", cliente_id=cliente)`
  ou `ORC_SERVICO`. Omitir itens preserva a lista, passar `itens=[]` limpa as linhas.
- `r.duplicar(db, nota)` cria uma cópia independente. `r.arquivar(db, nota)`
  bloqueia edições. `r.preservar(db, nota, empresa_id)` arquiva com cópia histórica
  local. Nenhuma dessas operações gera número fiscal.

Consulte a [modelagem](docs/BANCO_DE_DADOS.md) e o [relatório da etapa 2](docs/RELATORIO_ETAPA_2.md).

## Leitor de NF-e • etapa 1

Leitor de NF-e de venda para conferência no terminal. Usa somente a biblioteca
padrão do Python 3.10 ou posterior. No Debian, se necessário, instale com
`sudo apt install python3`. Execute na raiz do projeto.

```sh
python3 --version
python3 -m unittest discover -v
python3 -m leitor_nfe amostras/teste-87.xml
python3 -m leitor_nfe amostras/teste-88.xml
```

Para outro arquivo, substitua o último argumento pelo caminho do XML.
A prévia exibe dados pessoais no terminal. Mantenha arquivos privados e
saídas fora do Git. Erros de leitura ou conteúdo inválido encerram o comando
com código 2. Avisos permitem conferir os dados extraídos.

Para uso em Python, importe `ler_nfe` de `leitor_nfe` e passe um caminho ou
arquivo binário aberto. O retorno é uma `Nota` imutável com `itens`, `avisos`
e o conteúdo de `infCpl` em `texto_complementar`. A função pode lançar
`OSError` ou `ValueError`. O XML original permanece intacto.

### Verificação local da etapa 1

Com Python 3.13.5, os 12 testes passaram e as duas prévias exibiram os
resultados abaixo.

| Amostra | Designação | Itens | Unidades | Total |
| --- | --- | ---: | ---: | ---: |
| 87 | 0000087 | 9 | 73 | R$ 2.466,64 |
| 88 | 0000088 | 1 | 1 | R$ 1.998,95 |

Na 87, o primeiro item tem código 0000000000001, NCM 01234567 e
3 UN × R$ 250,28 = R$ 750,84. Na 88, MUNICIPIO FICTICIO tem endereço
fiscal Rua Fiscal e a escola fica em Rua Escolar, 88.

### Alcance da leitura

- Aceita NFe e nfeProc sem namespace ou com o namespace padrão da NF-e.
  Rejeita DTD e entidades externas. Testes com dados fictícios, incluindo
  um terceiro cenário com CPF, abreviações e preços diferentes.
- A escola depende do marcador PCRJ/E/CRE com sete algarismos entre
  parênteses. A separação procura ponto seguido de logradouro conhecido
  e interrompe a leitura na mensagem de ME ou EPP das amostras. Outros
  formatos podem exigir conferência no texto complementar original.
- Quantidades inteiras positivas de até 12 dígitos. Valores em Decimal
  com ponto no XML, até 15 dígitos inteiros e 10 decimais. Frações de
  centavo aparecem com aviso e precisão original.
- A conferência simples compara os subtotais com vNF. Quando detecta
  desconto, frete, seguro, outras despesas, IPI ou ST nos campos lidos,
  sinaliza a limitação e preserva o total declarado. Outros componentes
  podem explicar divergências.
- Não valida esquema, assinatura, chave, autorização ou regras fiscais.
  Não determina pagamento, fonte de verba ou situação fiscal.
