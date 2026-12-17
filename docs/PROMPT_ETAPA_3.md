# JCX Local • Etapa 3 • Interface, editor de itens e conferência

Implemente a etapa 3 no repositório atual do Debian. Leia AGENTS.md, README.md, docs/REQUISITOS.md, docs/ROTEIRO.md, docs/BANCO_DE_DADOS.md, docs/RELATORIO_ETAPA_2.md e ADENDO_0.8.md na raiz ou em docs, conforme disponível. Confira as APIs reais de jcx/ e a suíte. Mostre um plano breve e prossiga até terminar os blocos A, B e C, com testes após cada um. Não faça commit ou push.

## Preparação

- Confira git status e alterações presentes. A etapa 2 pode estar sem commit. Preserve arquivos rastreados e novos. Não restaure nem descarte trabalho anterior.
- Ative o ambiente virtual existente. Use JCX_BANCO apontando para banco temporário separado, migre com Alembic e rode python -m unittest discover -v. A referência do relatório é 44 testes. Investigue divergências. Não use dados reais. Não sobrescreva o banco de uso normal.
- Reutilize serviços, validações, transações, histórico e versões da etapa 2. Mantenha SQLAlchemy Core, SQLite e Alembic. Evite duplicar regras no navegador. Preserve ler_nfe e Nota. Se precisar alterar o esquema, crie migração incremental e teste também atualização a partir da 0001 com rascunho fictício existente.

## A • Aplicação local e cadastros

1. Use FastAPI, Jinja2, HTML, CSS e JavaScript simples, com recursos locais. Registre dependências compatíveis e um comando de inicialização no README. Escute em 127.0.0.1 por padrão. Valide host e origem das operações de escrita, proteja contra CSRF, escape texto e limite uploads. Não exponha diretórios do computador.
2. Interface em português brasileiro para notebook. Abra em Notas fiscais. Navegação clara entre Notas fiscais, Orçamentos e Cadastros, sem painel de indicadores. Use rótulos visíveis, foco por teclado, erros junto aos campos e bom contraste. Verifique a 1366 × 768.
3. Disponibilize ficha da empresa, criação, busca, edição e inativação de clientes e escolas usando serviços existentes. Permita selecionar município e CEC separados, buscar escola por nome, designação e CNPJ e preservar zeros iniciais. Não invente CRE a partir da designação.
4. Liste, abra, duplique e arquive rascunhos com confirmação de arquivamento. Permita iniciar venda, orçamento de venda e orçamento de serviço. Respeite os campos disponíveis em cada tipo. Mantenha DIRETA para orçamento avulso conforme serviço existente.
5. Na venda, Municipal é padrão. Alternar para CEC mantém a escola e troca o destinatário. Falta de CEC gera pendência visível, sem escolher a prefeitura automaticamente. CPF permite escola opcional e dados escolares manuais. Preserve textos manuais ao recalcular informações adicionais. Mostre endereço fiscal e endereço da escola separadamente. Não presuma que outras prefeituras usam o CNPJ do Rio.
6. Implemente salvamento automático após breve pausa, com indicador de alterações, salvamento, sucesso, erro e conflito. Use a versão do documento na escrita atômica. Serializar as próprias gravações, evitar sobrescrita por duas abas e preservar conteúdo local em falha. Permitir tentar novamente e recarregar com confirmação. Aceitar rascunho incompleto, impedir que linha inválida apague dados válidos silenciosamente. Testar reinício do servidor, falha de gravação e conflito entre abas.

## B • Editor e importação

1. Tabela editável com descrição, quantidade, preço unitário, NCM e subtotal. Permitir inserir, excluir, repetir e reordenar linhas sem cadastro prévio. Aplicar campos conforme o tipo de documento. Permitir navegação com Tab. Manter total e ações acessíveis com 50 itens.
2. Aceitar Excel .xlsx, CSV e Ctrl+V tabulado em vendas e orçamentos de produtos. Detectar títulos e ordem, oferecer mapeamento manual mesmo sem cabeçalho e ignorar colunas extras. Mostrar amostra antes de aplicar. Se houver várias abas, permitir selecionar. Não executar fórmulas ou macros. Sinalizar fórmulas sem valor utilizável. Limitar tamanho, expansão do XLSX e quantidade de linhas com mensagem clara.
3. Interpretar UTF-8 com ou sem BOM, vírgula, ponto e vírgula e tabulação. Testar R$ 1.998,95, 1.998,95 e 1998.95. Pedir revisão quando ambíguo. Preservar NCM de oito dígitos como texto. Não inventar classificação quando o Excel já perdeu zeros. Identificar linhas inválidas pelo número original. Se existir coluna de total, usá-la para conferir e sinalizar diferenças. Não somar rodapés como itens.
4. Permitir acrescentar ou substituir linhas mediante confirmação. Cancelar deve preservar os dados. Impedir importação silenciosa de linhas incompletas ou válidas em duplicidade por duplo clique. Toda operação confirmada usa transação e histórico compatível com HIS-01.

## C • Ajuste proporcional e prévia

1. Para vendas de mercadorias, oferecer NF-05 com prévia antes/depois, confirmação e desfazer persistente. Manter itens e quantidades. Calcular em centavos inteiros e Decimal, sem float monetário. A soma de quantidade × preço unitário deve coincidir exatamente com o total aprovado. Não alterar preços fixados em pedido sem revisão explícita. Manter histórico da alteração e da reversão.
2. Buscar preços proporcionais com distribuição determinística dos centavos. Documentar a métrica de desvio e critérios de desempate. Validar quantidades inteiras positivas, preço admissível pelo domínio e total de partida positivo. Não corrigir somente o subtotal. O ajuste não pode criar itens, descontos, fretes ou frações ocultas. Distinguir impossibilidade matemática de limite computacional. Oferecer alternativas próximas verificadas se não houver solução exata. Não aplicar alternativa sem nova confirmação.
3. Testar 2 × R$ 10,00 e 1 × R$ 30,00 para R$ 60,00 (R$ 12,00 e R$ 36,00). Testar 3 unidades para R$ 100,00 (alternativas R$ 99,99 e R$ 100,02). Testar ainda duas linhas de 2 e 3 unidades, cada uma a R$ 1,00, para alvo R$ 5,01 (R$ 0,99 e R$ 1,01). Este terceiro cenário exige compensar em sentidos opostos. Conferir ajuste para baixo, repetição, desfazer, 50 linhas e total zero.
4. Implementar NF-08 como prévia HTML imprimível da venda com “RASCUNHO — SEM VALIDADE FISCAL” em todas as páginas. Mostrar identificação, escola, produtos, totais e informações adicionais. Não criar chave, protocolo ou número fiscal. Alterações invalidam prévias anteriores. Conferir visualmente 1 e 50 itens, inclusive impressão multipágina.
5. Implementar somente a parte local de NF-09. Separar avisos e erros com links para os respectivos campos. Validar identificação, designação quando aplicável, formato do NCM, quantidades e totais. Permitir salvar incompletos. Indicar verificações fiscais ainda indisponíveis. Nenhum botão de transmissão ativo.

## Validação e entrega

- Testar serviços e rotas HTTP com dados fictícios e banco descartável. Verificar isolamento, rollback, duas abas, histórico sem eventos redundantes e preservação das 44 verificações anteriores. Executar alembic check, pip check, suíte completa e git diff --check.
- Exercitar no navegador o fluxo de cadastro até a prévia, troca Municipal/CEC/CPF, colagem, edição, salvamento e reabertura. Usar automação de navegador se disponível. Se não conseguir, informar o que não foi testado e fornecer roteiro manual. Não declarar testes não executados.
- Atualizar README e docs/ROTEIRO.md. Criar docs/RELATORIO_ETAPA_3.md com comandos de instalação e execução, URL, arquivos alterados, decisões, resultados, limitações e como reproduzir. Registrar o resultado de cada bloco separadamente. Não adicionar dados reais ao Git.
- Parar após a etapa 3. Sem exportação definitiva de orçamentos DOCX/PDF, emissão ou cancelamento fiscal, integração com SEFAZ, certificado, pagamentos, histórico completo de vendas ou acesso pela rede. Detecção de vendas semelhantes fica para a etapa 6.
