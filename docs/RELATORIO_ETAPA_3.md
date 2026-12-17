# JCX Local • relatório da etapa 3

Aplicação local em [http://127.0.0.1:8000/](http://127.0.0.1:8000/).
No Debian, a suíte final executou 61 testes com 61 aprovações, zero falhas e zero
erros. A etapa 4 permanece pendente.

## Instalação, validação e execução

Na raiz do repositório, com o ambiente virtual existente, execute em um terminal
novo. O comando de criação da pasta temporária isola a demonstração do banco normal.

```sh
source .venv/bin/activate
python -m pip install -r requirements.txt
umask 077
export JCX_BANCO="$(mktemp -d)/jcx-etapa3.sqlite3"
echo "$JCX_BANCO"
alembic upgrade head
alembic current
alembic check
python -m pip check
python -m unittest discover -v
git diff --check
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Use apenas dados fictícios. Para interromper, pressione Ctrl+C no terminal do
servidor. Para retomar a mesma base, mantenha o valor de JCX_BANCO e repita
somente o comando do Uvicorn. A limpeza do diretório temporário pelo sistema
pode remover a base. Recarregue as páginas após reiniciar o processo.

## Preparação

O Git já mostrava o prompt removido da raiz e uma cópia idêntica em docs.
Essa movimentação foi preservada. A migração de um banco temporário chegou à
revisão 0001 e os 44 testes originais passaram antes das alterações. Os serviços
de cadastro, a persistência, a versão e o histórico da etapa 2 foram reutilizados.
O leitor de NF-e e a Nota imutável ficaram intactos. Não houve alteração do
esquema nem necessidade de migração incremental.

## Bloco A • aplicação e cadastros

**48 testes aprovados** na primeira validação do bloco. As rotas exercitaram
cadastros, vínculos, escape de texto, troca de destinatário, CEC ausente, dois
tipos de orçamento, duplicação, arquivamento, conflito e reabertura.

FastAPI e Jinja2 usam recursos locais. A aplicação restringe host, confere a
origem e um token CSRF por processo nas escritas e limita o tamanho do corpo.
Há um único processo local, sem autenticação multiusuário. O formulário de empresa
opera sobre um emitente. O servidor usa transações e exige a versão em operações
sobre rascunhos. O editor aguarda 550 ms e serializa o salvamento. Em falha,
a aba mantém a edição. Em conflito, copie as alterações locais antes de recarregar.
Não há recuperação de texto ainda não salvo depois de fechar a aba.

## Bloco B • editor e importação

**55 testes aprovados** ao final do bloco. Foram verificados 50 itens, total
exato, números brasileiros e decimais com ponto, CSV UTF-8 com e sem BOM,
separadores, abas, fórmulas, DTD, limites, erros por linha, rodapés, divergência
de total e reaplicação com versão antiga.

O editor envia valores como texto. O servidor converte os preços em Decimal
e persiste centavos. A tela soma subtotais confirmados com BigInt. A importação
de produtos exige descrição, quantidade, preço e NCM válidos. No editor manual
é possível deixar campos ausentes. A amostra mostra até oito linhas. A revisão
e a confirmação validam a tabela inteira. A confirmação grava itens e evento
na mesma transação. Uma repetição com versão antiga recebe conflito.

O leitor usa zipfile e defusedxml para ler o XML interno do XLSX, sem extrair
arquivos no disco. Só lê o valor armazenado de fórmulas, que pode estar
desatualizado. Confira os dados na origem. Não executa macros, não interpreta
formatação de células e não completa NCM encurtado. Os limites são 4 MiB por
requisição, 16 MiB descompactados, 300 entradas ZIP, 50 colunas, 1.000 itens e
2 milhões de caracteres lidos. O JSON de revisão também deve caber no limite
de requisição. Títulos incomuns requerem mapeamento manual. Confira os rodapés
indicados e remova na origem os que não forem reconhecidos.

## Bloco C • ajuste, prévia e conferência

**61 testes aprovados** após o terceiro bloco. Os exemplos de R$ 60,00 e
R$ 5,01 produziram respectivamente R$ 12,00 e R$ 36,00, e R$ 0,99 e R$ 1,01.
Para três unidades e R$ 100,00, a rotina ofereceu R$ 99,99 e R$ 100,02.
Foram exercitados redução, repetição, 50 linhas, zero, limite de busca,
reversão após reinício, histórico e invalidação de prévia.

Para cada linha, sejam q a quantidade, p o preço original e x o preço proposto
em centavos. B é o total inicial e A o alvo. A programação dinâmica minimiza
a soma de `q × |x × B − p × A|` entre as soluções examinadas com total exato.
Empates favorecem a menor sequência lexicográfica de preços na ordem dos itens.
A busca expande janelas de 1 até 256 centavos em torno do piso proporcional,
com orçamento de 250 mil transições estimadas por cálculo. O domínio admite
preços não negativos. A base deve ser positiva. A rotina distingue impossibilidade
provada por divisibilidade, menor quantidade ou enumeração completa de esgotamento
do orçamento. Uma solução exata sem prova de desvio mínimo recebe aviso.
Alternativas são somas viáveis verificadas e podem não ser as mais próximas
globalmente quando a busca é limitada. Cada escolha exige nova simulação e
aprovação. O usuário deve conferir preços fixados no pedido. A reversão usa
o último ajuste do histórico enquanto os itens não tiverem outra edição.

A conferência local separa erros e avisos com links. A prévia HTML usa um resumo
dos dados e da versão para detectar mudanças, inclusive nos cadastros. A URL
antiga recebe 409. A aba revalida ao receber foco, a cada três segundos e antes
de imprimir pelo botão. Uma impressão já produzida não pode ser recolhida.
A prévia pode mostrar pendências e não tem validade fiscal.

## Reprodução da verificação no navegador

No Chromium headless com Playwright 1.66.0 e janela de 1366 × 768, foram
executados os passos abaixo usando servidor local e base descartável exclusivos.
O Playwright foi usado como ferramenta auxiliar, sem ser requisito da aplicação.

1. Cadastrar empresa fictícia, prefeitura, CEC, pessoa física e escola vinculada.
   Criar venda, alternar Municipal, CEC e CPF, conferir a limpeza da escola e
   retornar à venda municipal. Conferir os dois endereços e o complemento.
2. Colar uma tabela tabulada com títulos Produto, Qtd, Preço e NCM. Usar uma
   linha com 2 unidades, preço 10,00 e NCM 00112233. Conferir e substituir.
3. Abrir a prévia. Simular falha de rede na gravação, verificar o conteúdo local
   e tentar novamente. Informar quantidade zero, corrigir para 3, ajustar o
   total para 36,00, confirmar e desfazer.
4. Repetir a colagem com 50 linhas de duas unidades a 10,00. Conferir o total
   de R$ 1.000,00 e o acesso às ações no final da tabela.
5. Abrir o rascunho em uma segunda aba. Alterar a primeira e esperar Salvo.
   Editar a segunda, verificar o conflito e a manutenção do texto local.
   Reiniciar o servidor com a mesma base e conferir os 50 itens e o texto salvo.

A inspeção visual das prévias e da impressão A4 em PDF temporário mostrou
uma página para 1 item e duas para 50. Todas exibiram “RASCUNHO — SEM VALIDADE
FISCAL”. O PDF foi apenas evidência de teste. Não foram testados impressora
física, outros navegadores ou todos os formatos de planilhas do Excel. O envio
de CSV e a leitura de XLSX foram exercitados por testes HTTP e de serviço,
respectivamente. No navegador foi exercitada a colagem.

## Arquivos e verificações finais

- Modificados `README.md`, `docs/ROTEIRO.md` e `requirements.txt`.
- Criados `docs/RELATORIO_ETAPA_3.md`, `jcx/web.py`, `jcx/importacao.py`,
  `jcx/ajuste.py` e `jcx/conferencia.py`.
- Em `jcx/templates/`, criados inicio.html, cadastros.html, editor.html,
  itens.html, importar.html e previa.html.
- Em `jcx/static/`, criados app.js, estilo.css, previa.js e previa.css.
- Em `tests/`, criados test_web.py, test_importacao.py e test_ajuste.py.

Alembic check não encontrou diferenças. Pip check confirmou dependências
consistentes. Git diff --check passou. O cliente HTTP de testes ficou bloqueado
no sandbox e a suíte foi executada com autorização fora dele. Starlette emitiu
aviso de descontinuação do adaptador de testes HTTPX, ainda funcional nas versões
usadas. O servidor final respondeu em 127.0.0.1:8000 com a ação Nova venda.

Sem commit, push, rede externa para operação da aplicação, emissão, certificado,
SEFAZ, verificação fiscal completa, recebimentos ou geração definitiva de orçamentos.
