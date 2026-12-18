# JCX Local • etapa 4 • orçamentos de venda

Entrega local de 17/12/2026. [Abrir Orçamentos](http://127.0.0.1:8040/?area=orcamentos).
A página respondeu HTTP 200 com a entrada de XML. A demonstração começou
vazia, com diretórios separados da suíte, da etapa 3.1 e da base habitual.

## Reabrir a mesma demonstração

O servidor já foi iniciado. Para reiniciar depois de encerrar o processo da
porta 8040, use a raiz do projeto e mantenha os dois caminhos abaixo.

```sh
source .venv/bin/activate
umask 077
export JCX_BANCO=/tmp/jcx4-local-lQafCSkI/jcx.sqlite3
export JCX_EXPORTACOES=/tmp/jcx4-local-lQafCSkI/exportacoes
export JCX_TEMPLATE_VENDA="$PWD/../leitor-xml/template-venda/JCX.docx"
test -f "$JCX_BANCO" && test -d "$JCX_EXPORTACOES" && test -f "$JCX_TEMPLATE_VENDA" &&
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8040 --no-access-log --no-proxy-headers
```

O sistema pode limpar /tmp. Para desenvolvimento durável, use banco e
exportações em pasta privada, mantendo a estrutura relativa. Faça backup de
ambos e do modelo. Utilize somente cadastros fictícios. A consulta automática
da etapa 3.1 continua disponível. Para trabalhar sem consultas aos provedores,
desmarque a opção na ficha ou exporte `JCX_OFFLINE=1` antes de iniciar o
servidor. Mantenha um único processo do Uvicorn.

## Preparação e dependências

A branch inicial era feature/orcamentos-venda no commit 3a44a82, também
apontado por feature/melhorias-interface. O código, os testes e a identificação
HTTP da correção do 403 estavam presentes. Apenas o prompt da etapa 4 estava
fora do Git. A árvore da etapa 3.1 foi usada diretamente, sem reaplicar patches,
trocar de branch ou modificar a demonstração da porta 8031.

Ambiente validado com Python 3.13.5, python-docx 1.2.0, lxml 6.2.1 como
dependência transitiva e LibreOffice 25.2.3.2. O python-docx foi acrescentado
ao requirements.txt para editar o modelo mantendo a estrutura do Word.
No Debian, se necessário, instale Writer e as ferramentas de inspeção com
`sudo apt install libreoffice-writer fonts-liberation2 poppler-utils`.
Playwright e Chromium foram usados apenas na automação auxiliar.

Para uma instalação de teste isolada e reprodução da suíte, execute:

```sh
source .venv/bin/activate
python -m pip install -r requirements.txt
(
  set -e
  umask 077
  export JCX_BANCO="$(mktemp -d)/suite.db"
  export JCX_EXPORTACOES="$(mktemp -d)"
  unset JCX_OFFLINE
  alembic upgrade head
  alembic current
  alembic check
  python -m pip check
  python -m unittest discover -v
  git diff --check
)
```

A suíte simula a rede dos provedores. Na tentativa inicial, definir
JCX_OFFLINE=1 bloqueou o transporte antes do simulador do teste de cabeçalhos,
resultando em 74 aprovações e um erro. Com a configuração padrão e os
simuladores, os 75 testes originais passaram antes das edições. Nenhum
identificador foi enviado a provedores reais nos ensaios. Os testes HTTP
e o LibreOffice foram executados com autorização fora do sandbox. A tentativa
de conversão dentro do sandbox falhou.

## Resultados por bloco

| Bloco | Verificação | Resultado |
| --- | --- | --- |
| Continuidade | 75 testes anteriores, revisão inicial e correção HTTP 403 | 75 passaram antes das alterações |
| Entradas e vínculos | Banco vazio, atualização da 0001 com rascunho, amostras, XML inválido, conversão independente | 4 testes de serviço passaram. Na integração, duas falhas por incremento indevido de versão foram corrigidas mantendo a modalidade inicial do editor. 79 testes passaram |
| Renderização | Conversão real do modelo JCX em 1, 9 e 50 linhas | Texto e paginação conferidos, margens ajustadas após a primeira inspeção |
| Versões e falhas | DOCX sintético TESTE com marcadores divididos, falha de conversão, repetição, simultaneidade, dados alterados, caminho malicioso e bloqueio de serviço | 85 testes passaram |
| Revisão final | Imutabilidade, adulteração de PDF, identificação válida, divergência de endereço, frete e fração de centavo | **88 testes aprovados, zero falhas e zero erros** |
| Infraestrutura | Alembic current, Alembic check, pip check, git diff --check | 0002 head, sem divergência, dependências consistentes e sem erro de espaços |

O aviso de descontinuação do adaptador HTTPX do TestClient permaneceu sem
impacto nos resultados. Os testes anteriores foram preservados. A validação
real de arquivos foi separada dos testes que simulam sucesso ou falha do
conversor.

## Comportamento implementado

- O mesmo editor atende criação manual, Excel/CSV, colagem, XML de venda
  e nota importada individualmente. NCM é opcional no orçamento. A venda
  continua exigindo conferência fiscal. A quantidade e os valores financeiros
  são validados no servidor. Não há conversão monetária por ponto flutuante.
- O leitor existente devolve Nota imutável. XML é limitado a 4 MiB e 1.000
  produtos, com DTD e entidades externas bloqueadas. A leitura local não
  comprova autorização. A tabela nota_local guarda a projeção comercial,
  avisos e valores originais como texto, sem copiar o XML integral. Preserve
  o arquivo original. Uma chave repetida reutiliza o registro e uma leitura
  divergente com a mesma chave é recusada. Sem chave usa-se resumo dos dados.
- O CPF/CNPJ validado e a designação são comparados com cadastros ativos.
  A revisão mostra endereços e divergências antes da cópia. Identificadores
  fictícios inválidos não geram cadastros. Preço com fração de centavo
  permanece na origem, mas o preço editável fica pendente até aprovação.
  O valor declarado e os subtotais originais ficam acessíveis. O orçamento
  usa a soma exata dos produtos e destaca diferenças com a nota.
- A tabela vinculo associa o orçamento a uma NF-e de origem ou a uma venda
  independente. Uma nota importada pode alimentar vários orçamentos. Uma
  segunda conversão retorna o vínculo existente. Se já houver NF-e de origem
  não se cria outra venda. Um cliente PJ direto precisa de confirmação de
  modalidade e escola para entrar no fluxo fiscal suportado. O nome e endereço
  avulsos digitados na revisão pertencem à versão e não criam ficha fiscal.
- Revisão e exportação conferem versão, cadastros, itens, vínculo, destinatário
  e resumo SHA-256 do modelo. A interface aguarda a gravação e impede avançar
  com falha ou conflito. A tabela exportacao conserva cada cópia, a identidade
  da empresa cadastrada quando houver, o modelo JCX, os valores em centavos,
  a data, os caminhos relativos e os resumos dos arquivos. A única atualização
  prevista é concluir o PDF que faltava. Alterações nas fichas não reescrevem
  o conteúdo anterior. Os eventos de origem, venda, geração, falha e download
  incluem referências internas, sem o XML ou documentos completos.
- Os diretórios usam ano de criação em Brasília, designação e nome saneado
  da escola, Venda, ID interno e versão com identificador aleatório. Uma
  escola apenas do XML usa designação seguida de XML. Existem pastas próprias
  para Avulsos e CPF-sem-escola. O navegador informa apenas IDs e formatos
  permitidos. O servidor confere a raiz e a integridade para cada download.
- O DOCX é persistido antes da conversão. A gravação não sobrescreve arquivos
  e usa ligação física local no mesmo diretório. A geração simultânea tem
  trava por grupo de IDs no processo e unicidade de conteúdo por orçamento.
  A repetição idêntica reutiliza uma versão. Se a conversão falhar, o botão
  Repetir conversão usa os bytes verificados do DOCX original. O LibreOffice
  usa um perfil temporário exclusivo por execução, sem shell, com limite
  de 60 segundos e validação do início e do fim do PDF recém-produzido.

## Modelo, arquivos e inspeção

Foi lido somente o modelo necessário em
`../leitor-xml/template-venda/JCX.docx`. O legado não foi importado e o acervo
privado não foi aberto. Foram confirmados nome, endereco, data e valor entre
chaves duplas, a segunda tabela Table Grid com cinco colunas e o prefixo R$
no total. A renderização mantém cabeçalhos, logotipo e marca d'água. A imagem
ancorada à despedida foi removida da cópia para cumprir a regra sem assinatura.
Não há número comercial ou condições de pagamento adicionados. A identidade
impressa é a do modelo da JCX. A data vem da criação local do orçamento,
independente da emissão do XML. O documento informa validade de 15 dias.

| Caso real com dados fictícios | Itens | Total | Páginas em PDF |
| --- | ---: | ---: | ---: |
| Amostra 88, designação 0000088 | 1 | R$ 1.998,95 | 1 |
| Amostra 87, designação 0000087, 73 unidades | 9 | R$ 2.466,64 | 1 |
| Descrições longas, código com zeros iniciais | 50 | R$ 37.542,00 | 3 |
| Ordem alterada no navegador, 49 repetidos e uma linha distinta | 50 | R$ 1.000,00 | 3 |
| Avulso sem NCM, duas versões | 1 por versão | R$ 3,50 e R$ 4,25 | 1 por versão |

As três páginas de cada caso de 50 itens foram inspecionadas visualmente.
Os cabeçalhos se repetiram. Após a primeira renderização, a tabela foi
centralizada com margem para reduzir o risco de corte na impressão.
O texto extraído confirmou totais, validade, ausência de marcadores, moeda
duplicada e texto fiscal no endereço das amostras. Também foram conferidas a
preservação da imagem do cabeçalho e a remoção da imagem da despedida.

## Navegador e reprodução manual

Chromium em 1366 × 768, com regressão adicional em 1280 × 720 e zoom CSS.
Foram enviados arquivos CSV com vírgula decimal e XLSX de duas abas, com
amostra, mapeamento e confirmação. Também passaram a colagem, cadastros
rápidos com CNPJ e CEP simulados, busca, trocas de modalidade, conflito entre
abas, falha de salvamento e retomada. A automação abriu todas as entradas de
orçamento, conferiu a lista vazia e a reutilização de NF-e, gerou versões,
baixou os dois formatos e confirmou que uma venda sem NCM aponta a pendência.

Para repetir, abra Orçamentos e use Abrir XML de NF-e com as amostras 87 e
88. Confira as pendências, crie a cópia e use Revisar e exportar. Confirme
o destinatário, compare as somas e baixe ambos os formatos. Em outro orçamento,
cole uma tabela com 50 linhas, crie uma escola e um CEC pelo diálogo rápido,
mova a linha distinta da última para a primeira posição e aguarde Salvo.
Reabra e compare o documento com a tela. O ensaio automatizado verificou
a sequência no DOCX, o texto do PDF e os totais. Use Versões para acessar
arquivos anteriores após mudar os itens.

Evidências privadas temporárias fora do Git:

- `/tmp/jcx4-gLSAWM2G/` contém a prova do modelo, documentos, imagens das
  páginas e o roteiro auxiliar navegador.py.
- `/tmp/jcx4-qa-fkhj7xzb/` contém as capturas e os arquivos efetivamente
  baixados na execução final. São documentos de teste com cabeçalho da
  empresa. Não publicar nem versionar.

Para repetir os ensaios auxiliares enquanto esses diretórios existirem:

```sh
source .venv/bin/activate
PYTHONPATH=. python /tmp/jcx4-gLSAWM2G/prova.py
python /tmp/jcx4-gLSAWM2G/navegador.py
pdfinfo /tmp/jcx4-qa-fkhj7xzb/ordenado.pdf
pdftotext -layout /tmp/jcx4-qa-fkhj7xzb/ordenado.pdf /tmp/jcx4-qa-fkhj7xzb/conferencia.txt
```

## Inventário e limites

Novos módulos orcamentos.py, documentos.py e exportacoes.py em jcx, revisão
0002_orcamentos.py, templates notas.html e exportar.html, script orcamentos.js,
testes test_orcamentos.py e test_exportacoes.py e este relatório. Alterações
em README.md, docs/ROTEIRO.md, requirements.txt, jcx/modelos.py, importacao.py,
web.py, static/app.js, static/estilo.css e templates inicio.html, editor.html e
itens.html. O prompt do usuário foi preservado.

O modelo é configurado pelo operador e deve ser o arquivo confiável da própria
JCX. Não há substituição automática por template comercial alternativo.
Não foi ensaiada impressora física, Word em Windows, queda de energia ou
operação em múltiplos processos. Falha abrupta entre publicação no disco
e confirmação no SQLite pode deixar arquivo órfão, exigindo conferência
manual. Não se testou disponibilidade real dos provedores externos.
A etapa 5 não foi iniciada. Sem exportação de serviços, emissão, consulta
à SEFAZ, certificados, pagamento, publicação, commit ou push.
