# JCX Local • Etapa 3.1 • Cadastros automáticos e melhorias de uso

Implemente as 13 melhorias aprovadas abaixo no repositório atual, antes da etapa 4. Os números 01 a 13 referem-se exclusivamente a esta rodada. Apresente um plano breve e prossiga com a implementação, testes e revisão. Pare ao concluir a etapa 3.1. Não faça commit nem push.

## Preparação e limites

Leia AGENTS.md, README.md, docs/REQUISITOS.md, docs/ROTEIRO.md, docs/BANCO_DE_DADOS.md, docs/RELATORIO_ETAPA_3.md e ADENDO_0.8.md na raiz ou em docs, quando disponíveis. Confira o código atual, especialmente jcx/web.py, cadastros, vendas, rascunhos, validações, templates e JavaScript. Não dependa de capturas de tela externas. Preserve a navegação Notas fiscais, Orçamentos e Cadastros, a identidade JCX em azul-escuro e verde e o rodapé com total e estado de salvamento.

1. Confira git status e git diff. Preserve arquivos novos e edições locais. Não restaure o repositório nem recrie o banco. Use a .venv do Debian. Em subshell de testes, defina JCX_BANCO para um arquivo em diretório temporário exclusivo antes de inicializar a aplicação. Execute alembic upgrade head e python -m unittest discover -v. A referência é de 61 testes aprovados. Explique diferenças.
2. Mantenha FastAPI, Jinja2, recursos locais, SQLite, SQLAlchemy Core, Alembic e o leitor atual. Reutilize serviços e transações. Evite dependências e mudanças de esquema desnecessárias. Se precisar migrar, crie revisão incremental e teste base vazia e base 0001 com dados fictícios.
3. Preserve escuta local em 127.0.0.1, validação de host, origem e CSRF, limites, proteção de dados e controle de versão dos rascunhos. As consultas externas são opcionais e pontuais. O restante do site e o preenchimento manual devem funcionar sem internet.
4. Sem emissão, cancelamento ou consulta à SEFAZ, A1, pagamentos, geração definitiva de documentos, exportação de orçamentos, publicação ou acesso em rede. Não implemente a etapa 4.

## Bloco A • Cadastro de clientes e escolas

### 01 — Preencher pelo CNPJ

- No novo cliente PJ, ao digitar ou colar um CNPJ completo, normalizado e válido, aguarde cerca de 400 ms sem alteração e consulte automaticamente. Inclua botão Consultar CNPJ para repetir, com estado de carregamento e mensagem acessível. A consulta não exige clique nem aciona o salvamento.
- Valide no navegador e no servidor. Preserve zeros à esquerda. Aceite máscara ou texto sem pontuação. Não remova letras válidas de CNPJ alfanumérico. Respeite o formato e dígitos verificadores aceitos pelo projeto, verificando a especificação oficial antes de ampliar a validação. Se o provedor não suportar um formato válido, mantenha entrada manual. Nunca consulte CPF externamente.
- Consulte o cadastro local primeiro, inclusive inativos. Se existir, mostre o registro e ofereça abri-lo, sem criar cópia, reativar ou perder alterações. Na edição, desconsidere o próprio ID na verificação de duplicidade. Não dispare consulta externa ao apenas abrir um registro existente.
- Use adaptador no backend para Minha Receita, GET https://minhareceita.org/{cnpj}. Consulte https://docs.minhareceita.org/como-usar/ e https://docs.minhareceita.org/dicionario/ para conferir o contrato. Envie só o identificador normalizado. Confirme o CNPJ da resposta e aceite apenas campos previstos. Não exponha quadro societário nem armazene o JSON bruto.
- Mapear razao_social, nome_fantasia, ddd_telefone_1 ou ddd_telefone_2, email, descricao_tipo_de_logradouro e logradouro sem repetir prefixo, numero, complemento, bairro, municipio, uf, cep e codigo_municipio_ibge. Diferencie o código IBGE de sete dígitos do código interno do município na Receita. Valores ausentes ficam editáveis. Não preencher a inscrição estadual por suposição.
- Natureza PJ, papel comercial escolhido pelo usuário. A situação interna do novo registro inicia ativa. Não converter automaticamente situação cadastral externa em inativação interna. Mostrar origem da sugestão e permitir correção antes de Salvar cadastro.
- Em formulário novo e vazio, preencher imediatamente os campos disponíveis. Marcar a origem dos campos preenchidos. Preservar qualquer edição manual, inclusive enquanto aguarda a resposta. Para atualizar campos já preenchidos manualmente, mostrar diferenças e pedir confirmação. Ao trocar o CNPJ, limpar apenas sugestões vinculadas ao anterior e descartar respostas antigas, mesmo se chegarem depois. Nunca misturar dados de empresas diferentes.

### 02 — Preencher pelo CEP

- Nos formulários de cliente PF/PJ, escola, empresa e cadastro rápido, consultar após o usuário completar oito dígitos. Aceitar máscara e preservar zero inicial. Usar GET https://viacep.com.br/ws/{cep}/json/ no backend. Documentação em https://viacep.com.br/.
- Mapear logradouro, bairro, localidade para município, uf e ibge. Não trocar número ou complemento do imóvel por informação do CEP. Tratar CEP genérico, retorno incompleto, erro verdadeiro em booleano ou texto, HTTP 400, indisponibilidade e troca rápida de CEP.
- Um CEP inserido pela resposta de CNPJ não deve disparar consulta redundante nem substituir um endereço fiscal. Oferecer consulta complementar se faltarem dados. Permitir conferir divergências e continuar manualmente.

### 03 — Criar escola vinculada ao CEC

- Após salvar cliente PJ com papel CEC, ou ao abrir CEC já cadastrado, oferecer “Cadastrar escola vinculada”. Se já vinculado, mostrar “Abrir escola” e proteger a exclusividade no banco inclusive diante de requisições simultâneas.
- Sugerir nome com remoção conservadora apenas de prefixos conhecidos como “CEC DA”, “CEC DO” ou “CONSELHO ESCOLA COMUNIDADE”. Preservar acentos e siglas. Exibir o nome original e permitir correção. Copiar endereço como proposta editável independente do endereço fiscal.
- Preselecionar o CEC salvo. Solicitar designação única com exatamente sete algarismos, inclusive zeros iniciais. Confirmar município responsável em campo próprio. Não deduzir CNPJ municipal pelo endereço nem presumir Rio para todas as escolas. Alterações posteriores no CEC não sobrescrevem a escola.
- Informar claramente se o CEC já foi gravado mesmo que o usuário cancele a criação da escola. Permitir retomar sem duplicar.

### 04 — Reorganizar o formulário

- Organize em Identificação, Endereço e Contato. No topo, natureza, CPF/CNPJ em destaque, consulta junto do campo e papel comercial. Depois razão social ou nome, nome fantasia e inscrição estadual conforme a natureza. Endereço começa pelo CEP, seguido de logradouro, número, complemento, bairro, município, UF e IBGE. Contato reúne telefone e e-mail. Mantenha situação interna e ação de salvar fáceis de localizar.
- PF mostra CPF e nome, sem botão de consulta de CNPJ nem campos exclusivos de PJ. Respeitar os papéis fixos do cadastro existente. Exibir obrigatoriedade, erro junto ao campo, foco no primeiro erro e estado de consulta sem depender apenas de cores.

### 12 — Pessoa jurídica por padrão

- Abrir novos clientes em PJ. Respeitar contexto explícito de cadastro rápido, como CPF ou CEC. Não mudar registros existentes. Ao alternar para PF, interromper pesquisas de CNPJ, invalidar respostas pendentes e evitar reaproveitamento de dados exclusivos da PJ.

### Regras compartilhadas das integrações

Use rotas locais de escrita protegidas para solicitar consulta com o identificador no corpo. O servidor usa apenas URLs HTTPS fixas dos provedores, valida TLS, não aceita URLs externas do navegador e não segue redirecionamentos arbitrários. Não mantenha transação SQLite aberta durante a espera. Defina limites de resposta e tempo curto, por exemplo cinco segundos. Evite chamadas duplicadas, consultas em lote, repetição infinita e dados pessoais em logs. Trate 404, 429, 5xx, timeout, JSON inesperado e ausência de internet. Não salve cadastro, não crie dependência de rede no carregamento da tela e não envie dados a um segundo provedor sem configuração explícita. Indique na tela o serviço consultado e ofereça opção de desligar consultas automáticas. Teste com respostas simuladas determinísticas, sem enviar dados reais.

## Bloco B • Editor e navegação

### 05 — Pesquisa por digitação

- Substitua seletores longos de escola, cliente, CEC e município cadastrado por campos pesquisáveis que preservem o ID selecionado. Busque por trecho do nome sem diferenciar acentos ou caixa, CPF/CNPJ normalizado, designação e demais critérios já suportados. Mostre dados para desambiguar homônimos. Respeite papel, modalidade e inativos.
- Suporte setas, Enter, Escape, Tab, limpar e estado sem resultados. Mantenha rótulos acessíveis. Digitar texto livre não deve selecionar nem gravar registro incorreto. Filtre localmente ou use busca limitada no servidor, sem enviar texto aos provedores externos.

### 06 — Cadastro rápido sem sair do documento

- Ofereça “+ Cliente” e “+ Escola” junto aos campos, inclusive em busca vazia. Abra diálogo ou painel com formulários compartilhados. Preserve itens, ordem, modalidade, complemento, foco, rolagem e versão do rascunho. Escape ou cancelar devolve ao editor sem trocar a seleção. Evite formulários HTML aninhados.
- Após salvar, atualizar as opções sem recarregar a página. Selecionar o registro quando compatível e recalcular o destinatário com os serviços da etapa 2. No municipal, a prefeitura continua destinatária. No CEC, use o vínculo da escola. Em CPF, escola opcional e dados escolares manuais. Nunca atribuir CEC à prefeitura. Permitir cadastrar um CEC durante o cadastro rápido da escola e voltar ao ponto anterior.
- Integrar com o salvamento serializado existente e controle de versão. Não sobrescrever edição de outra aba, não perder texto em falha e não gerar alterações redundantes ao cancelar.

### 07 — Listagens de notas e orçamentos

- Exibir Documento, Escola, Destinatário, Valor, Atualização e Ações. Priorizar nome da escola e designação para diferenciar vendas ao mesmo município. Valor em reais alinhado à direita, sem float e sem confundir valor ausente com zero. Calcular pelos itens persistidos respeitando rascunhos incompletos. Evitar uma consulta por linha.
- Manter Abrir, Duplicar e Arquivar com confirmação. Exibir identificação interna sem apresentá-la como número fiscal ou número comercial de orçamento.

### 08 — Horário de Brasília

- Manter armazenamento e comparação em UTC. Converter só na apresentação com zoneinfo.ZoneInfo("America/Sao_Paulo") ou equivalente. Conferir se timestamps sem fuso armazenados no SQLite representam UTC antes de convertê-los. Não aplicar conversão dupla, deslocamento fixo ou fuso arbitrário do navegador. Manter datas civis sem hora intactas.
- Mostrar dd/mm/aaaa HH:MM e indicar horário de Brasília. Testar 16/12/2026 22:35 UTC → 16/12/2026 19:35 e 17/12/2026 01:20 UTC → 16/12/2026 22:20.

### 09 — Aproveitamento do espaço

- Compactar os cartões vazios altos de rascunhos e reduzir espaços ociosos sem prejudicar legibilidade. Manter ação principal evidente. Ajustar grades e espaçamento para notebook em 1366 × 768 e 1280 × 720. Evitar que o rodapé fixo cubra controles, linhas ou menus. Verificar zoom e navegação por teclado.
- Manter total fixo e colocar “Ajustar ao valor total” próximo dele nas vendas. Preservar simulação, confirmação, avisos e desfazer. Não incluir painel de indicadores.

### 10 — Colunas de produtos

- Dar a maior largura à descrição, idealmente cerca de 40% em desktop. Compactar quantidade, NCM e ações sem cortar oito dígitos do NCM, preços, totais ou mensagens. Alinhar números à direita. Permitir descrição longa e ajustar a altura. Em tela estreita manter rolagem horizontal apenas na tabela quando necessária. Preservar teclado, Ctrl+V, importação e edição de 50 itens.

### 11 — Arrastar e reordenar

- Adicionar alça de arraste por linha. Preservar botões de mover para cima e para baixo e opção por teclado. Arrastar não deve capturar seleção de texto ou cliques nos campos. Mostrar destino e permitir cancelar. Diferenciar linhas repetidas por identidade estável.
- Persistir ordem em operação atômica com verificação de versão, preservar valores e campos pendentes e registrar apenas mudança efetiva no histórico. Não gravar cada movimento do ponteiro. Em erro ou conflito, explicar como recuperar sem descartar o conteúdo. Invalidar a prévia antiga. Verificar a regra existente de desfazer ajuste após reordenação para não reaplicar valores à linha errada.

### 13 — Preparar separação futura das notas por situação

- Preparar filtros de listagem para Rascunhos, Autorizadas, Canceladas e Todas, com Rascunhos como entrada padrão. Na etapa atual oferecer somente filtros com semântica suportada. Os dois estados fiscais ainda indisponíveis podem aparecer desativados com indicação “Disponível após integração fiscal”. Não criar notas de exemplo na base do usuário, simular autorização ou cancelamento, nem classificar arquivado como cancelado. Manter arquivamento independente e documentar o comportamento de Todas. Não aplicar estados fiscais aos orçamentos.

## Bloco C • Verificação e entrega

- Acrescente testes de serviços e HTTP com respostas simuladas dos dois provedores. Inclua CNPJ mascarado e sem máscara, cliente existente, CPF sem consulta externa, edição manual durante a consulta, troca de identificador com resposta atrasada, CEP genérico, CEC já vinculado, campos ausentes, erros e modo offline. Verifique que logs, histórico e dados salvos não incluem a resposta bruta.
- Execute no navegador com banco fictício: criação de CEC pelo CNPJ, escola vinculada, busca sem acento, cadastro rápido com rascunho aberto, troca Municipal/CEC/CPF, falha de rede, conflito em duas abas, horário de Brasília, valores nas duas listagens, navegação por teclado, filtros e arraste da última linha para a primeira em 50 itens com repetidos. Reabrir e comparar ordem, total e conteúdo. Verificar 1 e 50 itens, ajuste e prévia. Testar também envio pelo navegador de CSV e XLSX e colagem.
- Se possível, capture telas com dados fictícios das listagens, formulário preenchido, escola vinculada e editor com itens. Guarde-as fora do Git. Se algum ensaio não puder ser realizado, relate a limitação e forneça passos de reprodução. Separe resultados simulados de qualquer validação real autorizada.
- Execute python -m unittest discover -v, alembic check, python -m pip check e git diff --check. Corrija regressões. Atualize README.md, docs/REQUISITOS.md e docs/ROTEIRO.md com as 13 melhorias e seus limites, preservando a numeração anterior. Registre este conjunto como etapa 3.1.
- Gere docs/RELATORIO_ETAPA_3_1.md com uma linha por melhoria, arquivos alterados, testes antes/depois, resultados, pendências, dependências, configuração das consultas e comandos para executar no Debian. Informe a URL local, o caminho do banco de teste e como reutilizá-lo sem recriar a pasta. Pare antes da etapa 4.
