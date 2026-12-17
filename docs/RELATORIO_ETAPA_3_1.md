# JCX Local • relatório da etapa 3.1

**Acesso local** em [http://127.0.0.1:8031/](http://127.0.0.1:8031/).
O servidor respondeu com Nova venda e os filtros da etapa 3.1. A porta é
distinta da usada na etapa 3. O arquivo de demonstração foi inicializado vazio
em `/tmp/jcx-teste31-MKCWfTzA/jcx.sqlite3`, separado da base de uso e da automação.

## Ponto de partida

A branch atual `feature/melhorias-interface` apontava para o commit inicial
`1e79859`. O único arquivo local indicado pelo Git era o prompt novo em docs.
A implementação anterior estava em `feature/interface-web` no commit `33c122b`.
Depois da conferência com git diff e git apply --check, a diferença foi aplicada
à árvore de trabalho, preservando o prompt, a branch e o histórico. Por isso o
Git mostra também arquivos das etapas anteriores como novos. Nenhuma alteração
foi preparada para commit. Não houve commit ou push. O inventário ao final
compara a entrega com a implementação da etapa 3.

## Resultado por melhoria

| Nº | Entrega | Verificação e limites |
| --- | --- | --- |
| 01 | CNPJ com máscara ou sem, consulta local antes da Minha Receita, espera de 400 ms, repetição por botão e fonte por campo | Duplicidade inclusive de inativo, resposta atrasada descartada, número manual preservado e diferenças com confirmação. CNPJ alfanumérico aceita preenchimento manual. CPF não é enviado. |
| 02 | ViaCEP nos quatro contextos de ficha, sem alterar número ou complemento | CEP com zero inicial, máscara, respostas incompletas, erro textual e booleano. O CEP vindo do CNPJ não dispara outra consulta. |
| 03 | CEC salvo oferece escola vinculada, proposta de nome e endereço editáveis e confirmação separada do município | Criação, correção de endereço e abertura da escola existente. Exclusividade garantida pela restrição UNIQUE já instalada. |
| 04 | Fichas compartilhadas com identificação, endereço, contato quando aplicável e situação interna | Campos por natureza, erros próximos ao campo e ações de gravação. |
| 05 | Busca local acessível por trecho sem acento, designação, documento, bairro e CRE | Seleção por setas e Enter, limpar, Escape e Tab. O ID persiste separado do texto. |
| 06 | Diálogos rápidos e cadastro de CEC ou município a partir da escola | CPF criado e selecionado. Escola criada com CEC em diálogo secundário. Cancelamento, versão, seleção e 50 itens preservados. |
| 07 | Listas com ID interno, escola, destinatário, valor, atualização e ações | Uma consulta por lista, soma em centavos no Python. Sem itens ou com subtotais ausentes aparece um traço. Zero aparece como R$ 0,00. |
| 08 | UTC convertido na apresentação com America/Sao_Paulo | 16/12/2026 22:35 UTC resulta em 16/12/2026 19:35. 17/12/2026 01:20 UTC resulta em 16/12/2026 22:20. A função agora da etapa 2 já grava UTC sem fuso. |
| 09 | Cartão vazio menor, ajuste próximo do total e estado fixo | Chromium em 1366 × 768 e 1280 × 720, com ensaio adicional de zoom CSS de 125%. |
| 10 | Descrição expansível com cerca de 40% da tabela, números alinhados e ações compactas | NCM com oito dígitos e total visíveis. Tabela com rolagem própria em larguras reduzidas. |
| 11 | Arraste pela alça, botões e Alt + setas | A linha 50 passou à primeira posição. Comparados IDs e conteúdo das 50 linhas após recarregar. Versão obsoleta e IDs indevidos são recusados. |
| 12 | PJ como padrão de novo cliente, respeitando contexto PF ou CEC | Cadastro rápido contextual e preservação da natureza e do papel de existentes. |
| 13 | Filtros Rascunhos e Todas para notas | Ambos mostram rascunhos não arquivados nesta fase. Autorizadas e Canceladas desativadas. Arquivamento não equivale a cancelamento. Orçamentos sem estados fiscais. |

## Ensaios por bloco

| Momento | Testes aprovados | Falhas e erros finais |
| --- | ---: | ---: |
| Antes da implementação, base da etapa 3 | 61 | 0 |
| Bloco A, cadastros | 66 | 0 |
| Bloco B, editor e navegação | 71 | 0 |
| Bloco C, suíte final | 74 | 0 |

Foram preservados os 61 testes anteriores. A revisão Alembic continua em
0001 (head). Alembic check não encontrou diferenças, pip check confirmou
dependências consistentes e git diff --check passou. O aviso do pip sobre
cache desativado não afeta as dependências. Os testes HTTP rodaram fora do
sandbox com autorização, usando bancos descartáveis.

O Chromium com Playwright usou um servidor de teste em loopback e respostas
simuladas determinísticas. Foram exercitados a criação de CEC por CNPJ, a troca
de CNPJ durante uma consulta lenta, o preenchimento manual concorrente, a
consulta de duplicidade local, a opção de desligar automatismos, a escola vinculada,
a busca sem acento e por CNPJ do conselho, as trocas Municipal/CEC/CPF, os
diálogos rápidos e o cancelamento por Escape. Uma gravação interrompida manteve
o texto para nova tentativa. Duas abas produziram conflito sem sobrescrita.

O navegador enviou CSV e XLSX sintéticos, selecionou a segunda aba e fez colagem
tabulada. Foram testados ajuste e reversão, prévias de 1 e 50 itens e impressão
em PDF temporário com a marca de rascunho em uma e duas páginas respectivamente.
A venda com itens repetidos manteve R$ 1.000,00 após o arraste. O orçamento
mostrou R$ 7,50. A identificação de Brasília foi conferida nas tabelas e a
conversão de datas foi verificada em testes automatizados.

No primeiro ensaio, a rolagem entre pressionar a alça e iniciar o arraste fazia
o Chromium identificar a linha 5 em vez da 50. A correção captura a linha ao
pressionar a alça. O teste completo foi repetido com sucesso. A gravação move
temporariamente as posições para fora do intervalo ocupado, valida o conjunto
de IDs do documento e reposiciona as linhas na mesma transação. O histórico
registra uma edição efetiva, sem evento por movimento intermediário. Uma nova
ordem invalida a prévia e bloqueia reversão de ajuste anterior aos itens alterados.

As capturas da última execução estão em `/tmp/jcx31-ct1zgupq/` nos arquivos
`cliente.png`, `escola.png`, `editor.png`, `produtos.png`, `zoom.png`,
`notas.png` e `orcamentos.png`. São dados fictícios fora do Git. O roteiro
auxiliar local está em `/tmp/jcx31qa.py`. Os artefatos de /tmp são temporários.

## Consultas, dados e limites

Foram conferidos o [contrato Minha Receita](https://docs.minhareceita.org/como-usar/),
o [dicionário](https://docs.minhareceita.org/dicionario/) e a
[documentação ViaCEP](https://viacep.com.br/). A validação de documentos da
etapa 2 foi mantida. Não houve teste de disponibilidade real nem envio de
identificadores reais. A automação substituiu o transporte externo. Não há
garantia de cobertura ou atualização dos dados de terceiros.

Na instância de demonstração, as consultas automáticas estão habilitadas por
padrão. Desmarque a opção antes da digitação para consultar apenas por botão.
O servidor aceita somente consultas unitárias por POST local com controle de
origem, host e CSRF. O caminho HTTPS é fixo para cada provedor. Só o identificador
normalizado vai no caminho, sem redirecionamentos, com validação TLS, timeout
de 5 segundos por operação de rede e limite de leitura de 512 KiB. A busca
local encerra a conexão antes da espera externa. O servidor projeta campos
permitidos, descarta o JSON bruto e não grava eventos de consulta. O código
IBGE vem de codigo_municipio_ibge, sem usar o código interno da Receita.

Para impedir toda consulta externa, inclusive manual, inicie o servidor com
`JCX_OFFLINE=1`. Para restaurar o modo normal, execute `unset JCX_OFFLINE`
e reinicie. A preferência da caixa de seleção fica no navegador. A aplicação
continua destinada apenas ao computador local. A busca em memória é adequada
ao volume local previsto. Não foram ensaiados outros navegadores, impressora
física ou carga simultânea elevada. Sem etapa 4, emissão, SEFAZ, certificado,
pagamento ou exportação definitiva.

## Debian e reprodução

Não há nova dependência de execução. ZoneInfo usa a base de fusos do Debian
e urllib usa a biblioteca padrão. Foram mantidos FastAPI, Jinja2, SQLAlchemy
Core, SQLite, Alembic e as versões do requirements.txt. O Playwright e o
Chromium foram ferramentas auxiliares, dispensáveis para executar o site.

Para repetir a validação sem tocar na demonstração, na raiz do projeto use:

```sh
source .venv/bin/activate
python -m pip install -r requirements.txt
(
  set -e
  export JCX_BANCO="$(mktemp -d)/suite.db"
  alembic upgrade head
  alembic check
  python -m pip check
  python -m unittest discover -v
  git diff --check
)
```

Para reutilizar a base de demonstração **depois de parar o servidor atual**,
mantenha o caminho abaixo. Não execute mktemp novamente para reabrir esta base.

```sh
source .venv/bin/activate
export JCX_BANCO=/tmp/jcx-teste31-MKCWfTzA/jcx.sqlite3
test -f "$JCX_BANCO" && uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8031 --no-access-log --no-proxy-headers
```

O teste de existência evita iniciar uma base vazia por engano. A limpeza de
/tmp pelo sistema pode remover a demonstração. Para uma base durável de
desenvolvimento, siga o README com um caminho privado separado.

## Arquivos da etapa 3.1 em relação à etapa 3

- Novos serviços e interface em `jcx/consultas.py`, `jcx/listagem.py`,
  `jcx/static/buscas.js`, `jcx/static/cadastros.js`, `jcx/static/ordem.js`
  e `jcx/templates/ficha.html`.
- Alterados `jcx/web.py`, `jcx/rascunhos.py`, `jcx/static/app.js`,
  `jcx/static/estilo.css` e os templates cadastros.html, editor.html,
  inicio.html e itens.html.
- Novos testes em `tests/test_consultas.py` e `tests/test_editor31.py`.
- Documentação em `README.md`, `docs/REQUISITOS.md`, `docs/ROTEIRO.md`,
  `docs/BANCO_DE_DADOS.md` e neste relatório. O prompt recebido permaneceu
  intacto.

## Correção posterior da consulta de CNPJ

O transporte padrão do urllib recebeu HTTP 403 da Minha Receita. Com os
cabeçalhos User-Agent do JCX e Accept application/json, a mesma amostra da
suíte recebeu HTTP 200. Após reiniciar a porta 8031, um POST local protegido
em /consulta/cnpj retornou 200 e nome preenchido, sem salvar o cadastro.
O ensaio externo pontual não valida todos os CNPJs nem o ViaCEP.
A mensagem de recusa passou a distinguir o status 403. Na base temporária,
`alembic check`, `python -m pip check` e `python -m unittest discover -v`
passaram, com 75 testes aprovados. Ao atualizar uma aba após o reinício,
preserve primeiro qualquer texto ainda não salvo.
