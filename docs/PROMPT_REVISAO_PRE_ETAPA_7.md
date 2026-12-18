# JCX Local • Revisão técnica completa antes da etapa 7

Execute agora uma revisão técnica e funcional do projeto atual no Debian. O objetivo é entregar um relatório que permita a outro revisor entender o sistema inteiro, reproduzir as verificações e conhecer também as pequenas alterações que pedi diretamente no Codex CLI, inclusive as ausentes dos prompts e dos relatórios. Não se limite a propor um plano. Apresente a sequência brevemente e execute a revisão.

## 1. Escopo e preservação

- Revise as etapas 1, 2, 3, 3.1, 4, 4.1, 5, 6 e mudanças posteriores. Não implemente a etapa 7, não corrija o sistema nesta rodada e não altere os requisitos para fazê-los coincidir com o código. Registre recomendações e testes de regressão propostos. Não transmita documentos, não acesse SEFAZ, certificados ou serviços externos de CNPJ e CEP.
- Trabalhe na árvore atual, incluindo o índice, mudanças sem commit e arquivos novos. Não exija que eu faça commit antes. Não execute checkout, reset, stash, clean, add, commit, push ou troca de branch. Não aplique patches anteriores. Não apague ou sobrescreva alterações. Não pare servidores existentes.
- Única alteração persistente no repositório: docs/RELATORIO_VERIFICACAO_GERAL.md. Se já existir, preserve a versão anterior e use um sufixo de data e hora. Testes auxiliares, capturas fictícias e artefatos ficam em área temporária externa ao repositório. Execute preferencialmente sobre uma cópia isolada do código atual, incluindo arquivos novos relevantes, sem copiar .git, diretórios privados, configurações secretas ou dados reais. Use o Python da .venv existente e confira o caminho dos módulos efetivamente testados.
- Não leia bancos de uso, pasta privado, arquivos .env reais, chaves, certificados, documentos de clientes, histórico global de shell ou conversas de outros projetos. Não registre CPF, dados de contato, credenciais, XML real, caminhos pessoais ou valores secretos. Para arquivos sensíveis acidentalmente rastreados, reporte categoria e localização sanitizada sem conteúdo. Examine apenas modelos próprios autorizados quando necessários aos testes.
- Se uma verificação não puder ser executada, documente o motivo, o que foi possível testar e o comando de reprodução. Prossiga com as verificações independentes. Não considere ensaios anteriores como executados nesta revisão.

## 2. Reconstituição das decisões e mudanças extras

Leia AGENTS.md, README, requisitos, adendos, roteiro, banco, guia de backup, prompts, relatórios e notas de revisão disponíveis no projeto. Use o contexto desta sessão e pedidos diretos que estejam efetivamente disponíveis. Leia integralmente o código próprio atual de backend, templates, CSS, JavaScript, migrações, scripts e testes. Registre o inventário por componente e indique arquivos não revisados. Não confie apenas no diff recente.

Antes de criar o relatório, registre data e hora de Brasília, branch, HEAD completo, versões das ferramentas e estado local. Execute e interprete, sem publicar saídas brutas que exponham dados:

    git status --short --branch --untracked-files=all
    git branch -vv
    git log --all --graph --decorate --oneline
    git diff --stat HEAD
    git diff --cached --stat
    git diff --stat
    git ls-files --others --exclude-standard

Examine os diffs de código relevantes e seus testes, inclusive alterações preparadas e não preparadas no mesmo arquivo. Inspecione histórico por arquivo e função, renomeações e commits de correção. Compare com os marcos das etapas quando identificáveis. O relatório 3.1 menciona mudanças trazidas por patch e o 6 menciona a base 46b4bdb com parte da etapa 5 no índice. Confirme a situação atual, sem supor que esses marcos ainda descrevem a árvore. Diferencie conteúdo presente, mudança revertida, código legado e trabalho exclusivo de outra branch. Não misture arquivos de outra branch na execução.

### Capítulo obrigatório no início do relatório: Alterações adicionais solicitadas ou detectadas

Faça dois cruzamentos: de cada requisito para o código e de cada comportamento encontrado no código para sua origem. Procure inclusive pequenas mudanças em campos, defaults, atalhos, botões, mensagens, validações, filtros, horários, preços, exportações, nomes de arquivos, pastas, consultas, permissões, variáveis de ambiente e regras de negócio. Dê atenção especial a alterações posteriores a cada relatório e a pedidos feitos diretamente no CLI. Não agrupe alterações independentes numa única linha genérica.

Para cada mudança, use um ID EXTRA-001, EXTRA-002 etc. Informe:

- Etapa e área afetada, comportamento anterior quando demonstrável, comportamento atual, onde encontrar na interface e impacto prático.
- Origem: pedido direto comprovado, requisito documentado, ajuste técnico identificado ou origem desconhecida. Não atribua intenção ao usuário com base só no código. Cite a evidência disponível, sem copiar conversas privadas.
- Situação no Git: commit e data se rastreáveis, índice, árvore local, arquivo novo, somente outra branch ou revertida. Permita mais de uma quando necessário.
- Arquivo, função e linhas da versão revisada, teste que comprova ou lacuna, estado da documentação e necessidade de confirmação.

Se um pedido não estiver recuperável, escreva “origem não confirmada”. Se houver divergência entre documentação e comportamento atual, preserve ambos no relatório e indique qual decisão precisa ser confirmada. Não reverta ajustes por divergirem do planejamento. Inclua também mudanças removidas ou substituídas, sem contá-las como entregas ativas. Não afirme ter recuperado todas as conversas do CLI. Não interrompa a auditoria para pedir que eu relembre as mudanças.

## 3. Verificação reproduzível

1. Antes de importar a aplicação, inspecione a resolução dos caminhos e a configuração dos scripts. Em subshell isolado com umask 077, use diretório temporário exclusivo para JCX_BANCO, JCX_EXPORTACOES, JCX_ORIGINAIS, JCX_BACKUPS, temporários e quaisquer destinos adicionais encontrados. Use portas locais livres, bases descartáveis, dados fictícios e provedores simulados. Desative rotinas que possam operar sobre pastas reais. Respeite os mocks dos testes que requerem modo online, bloqueando saídas reais.
2. Verifique python --version, python -m pip check, alembic heads, alembic history, alembic upgrade head, alembic current, alembic check, nova execução de upgrade e python -m unittest discover -v. Na árvore original rode git diff --check e git diff --cached --check. Confira a integridade SQLite e as referências. Registre testes descobertos, executados, aprovados, pulados, falhas e erros, com duração e ambiente. A referência anterior de 113 aprovados é histórica. Explique diferenças, inclusive testes renomeados ou removidos. Não some resultados de execuções repetidas.
3. Analise scripts de validação disponíveis antes de executá-los. Quando viável, rode Chromium/Playwright e LibreOffice em ambiente local isolado. Confira geração e abra os arquivos reais produzidos com dados fictícios. Separe testes automatizados, demonstrações manuais, mocks e inspeção estática. Se necessário escreva testes auxiliares fora do projeto. Inclua no relatório dados de entrada e passos suficientes para repetir os casos novos.
4. Para cada bloco abaixo, informe evidência funcional, arquivo e função, teste associado, resultado e risco residual. Classifique como verificado em execução, verificado apenas em código, parcial, divergente, ausente, não testado ou fora do escopo. Teste a implementação pelos caminhos da interface e do serviço, sem se limitar a contar testes.

## 4. Cobertura funcional e de código

### Persistência, migrações e cadastros

Confira a cadeia real de migrações 0001 a 0006, inclusive 0004_fornecedor e revisões posteriores se existirem. Compare esquema, modelos, índices, restrições, gatilhos e transações. Teste base limpa e atualização de cópia sintética da revisão anterior com dados. Verifique rollback em falha e preservação dos eventos e versões. Identifique duplicação de lógica entre rotas e serviços.

Verifique vínculo escola–município–CEC, designação de sete dígitos e zeros iniciais, CPF sem escola, outras prefeituras, troca de modalidade, inativação, endereços distintos e texto PCRJ/E/CRE (0000087). Teste consultas simuladas CNPJ e CEP, duplicidade local, indisponibilidade, resposta atrasada e preservação de entrada manual. Registre o suporte efetivo ao CNPJ alfanumérico, sem presumir que funciona em todas as camadas.

### Editor, cálculo e interface

- Teste salvamento, recarga, duas abas, falha de rede, cadastro rápido, duplicação e arquivamento, troca de cliente, invalidação de prévia, histórico e versões congeladas. Confira navegação por teclado, filtros, fuso e rodapé em 1366 × 768. Confirme que a prévia de rascunho está identificada em todas as páginas.
- Importe CSV, XLSX com mais de uma aba e colagem. Verifique cabeçalhos variados e ausentes, colunas adicionais, NCM com zero, formatos brasileiros, fórmulas, linhas inválidas, rodapés, 50 itens, repetição e reordenação. Teste reenvio e cancelamento sem duplicar ou perder dados.
- Siga o dinheiro da entrada ao armazenamento e às saídas. Verifique centavos exatos, quantidades, valores nulos e zero, frações de centavo, limites e precisão nas camadas Python, SQLite e JavaScript. Compare ajuste proporcional com enumeração independente de pequenos casos. Inclua 2×10 + 1×30 para 60, 2×1 + 3×1 para 5,01 e 3 unidades para 100,00. Diferencie impossibilidade matemática de limite computacional. Verifique confirmação, desfazer, repetição e auditoria.

### Orçamentos e XML

- Use amostras sintéticas equivalentes às notas 87 e 88, totais de R$ 2.466,64 e R$ 1.998,95. Confira descrição, código completo, escola, endereço fiscal, valores e versões. Para NFS-e, diferencie vServ, vBC e vLiq, datas da DPS e da nota, marcador escolar ausente, texto extenso e prestadores distintos. Registre como pendente a compatibilidade com NFS-e real se não houver prova específica.
- Documente exatamente quais modelos de venda e serviço estão ativos, quais só permitem consulta histórica e quais arquivos são anexos externos. Confira identificação do emitente, data real, validade de 15 dias e preços aprovados. Não produzir propostas em nome de terceiros. Verifique a remoção dos layouts extras e a preservação do download conjunto. Não recrie funções antigas.
- Confira na prática DOCX, PDF, ZIP e anexos, CSV de venda e TXT de serviço, inclusive versões antigas. Teste recuperação do conversor e comportamento sem template. Verifique se o ZIP não inclui documentos de outro orçamento e se os dados de versões anteriores ficam inalterados.

### Acervo, histórico e recuperação

- Teste prévia sem gravação, lote misto, reimportação, mesma chave com conteúdo divergente, originais ausentes e associação posterior, preservação dos bytes e detecção de órfãos. Verifique risco de duplicação de vendas, serviços e orçamentos em totais, inclusive canceladas e substituições. Não confunda situação local com confirmação da SEFAZ.
- Para NF-10, verifique hoje e os limites de 29, 30 e 31 dias no fuso de Brasília. Documente se a janela efetiva cobre 31 datas contando hoje. Verifique configuração, itens iguais em outra ordem, repetições, decisão registrada e invalidação do alerta. Não altere a regra nesta revisão.
- Repita o teste de virada de ano isoladamente e na suíte, com tempo limitado, registrando se o travamento citado na etapa 6 é reproduzível.
- No ensaio completo anterior, empresa, snapshot e classificacao tinham zero registros. Crie casos sintéticos que preencham cada uma pelos mecanismos suportados e valide os respectivos dados após restaurar, incluindo histórico de um documento arquivado após alteração cadastral. Se uma tabela não puder ser preenchida por fluxo suportado, explique por quê. Compare conteúdo e vínculos, além de contagens.
- Faça backup com WAL e arquivos fictícios, restaure em diretório novo, torne indisponível apenas a origem sintética e abra a cópia. Confira hashes e conteúdo dos downloads, incluindo ZIP por entrada, modelos necessários, originais e anexos. Verifique se bancos ou caminhos absolutos ainda apontam para a origem. Simule backup interrompido, pacote incompleto, destino ocupado e falha de escrita sem afetar arquivos reais. Verifique agenda desativada por padrão, execução após reinício, alterações concorrentes, destino e proteção de cópias. Não ative rotinas reais.
- Meça busca, paginação em memória, tempo de resposta e uso de memória com dois tamanhos de acervo fictício, por exemplo 100 e 1.000 registros válidos. Registre método, volume, latência e limites da medição. Não extrapole para produção.

### Segurança, manutenção e preparação para a etapa 7

Revise defensivamente exposição de rede local, controle de origem/host e CSRF, escape de texto, parametrização SQL, validação de uploads, limites de recursos, confinamento de caminhos, integridade dos downloads, permissões, logs e separação entre dados privados e Git. Restrinja a revisão a código próprio e testes locais controlados. Não exponha segredos. Verifique o aviso do TestClient/httpx e o efeito prático. Liste gargalos, pontos únicos de falha, dívida técnica e refatorações justificadas.

Diferencie requisitos já devidos e tarefas futuras. Avalie as condições para começar desenvolvimento em homologação: segregação de ambientes, prevenção de reenvio, concorrência, numeração, recuperação após interrupção, armazenamento íntegro, auditoria e decisões fiscais a confirmar. Não tratar recurso planejado para a etapa 7 como regressão da etapa 6. Não afirmar aptidão fiscal ou autorizar produção.

## 5. Relatório único a entregar

Escreva em português brasileiro, com sumário navegável e tabelas legíveis. O relatório deve ser autossuficiente para análise externa. Não remeta a um arquivo local como única explicação.

1. Parecer executivo: pode iniciar o desenvolvimento da etapa 7 em homologação, pode com ressalvas ou deve corrigir antes. Explique bloqueios, limites e próximos passos. Separe situação de produção.
2. Alterações adicionais solicitadas ou detectadas, no formato EXTRA acima. Inclua também uma lista curta do que ainda depende da confirmação de Leonardo.
3. Estado do Git e da árvore efetivamente revisada, evidências disponíveis e lacunas de histórico. Inclua uma identificação reproduzível da cópia testada, como SHA-256 de um manifesto ordenado dos arquivos de código revisados, sem conteúdo privado.
4. Inventário funcional e técnico, mapa de módulos, rotas, serviços, tabelas, configurações e fluxo de dados. Matriz de requisitos originais e alterações, com cobertura e evidências. Registre o que só aparece no código.
5. Achados ordenados por gravidade. Para cada um: ID, gravidade, impacto concreto, arquivo e linhas, condição, reprodução, resultado esperado e observado, evidência, recomendação e teste de regressão. Separe defeitos confirmados de hipóteses e melhorias. Não invente problemas para preencher seções.
6. Execuções, resultados por bloco, restauração antes/depois e medições. Inclua comandos saneados, versões e verificações não realizadas com motivo. Indique se os 113 testes anteriores foram preservados.
7. Plano de correção priorizado, distinguindo o que bloqueia homologação, o que deve ocorrer antes de produção e o que pode esperar. Não faça as correções nesta execução.
8. Lista de arquivos efetivamente revisados por componente e exclusões justificadas. Compare o Git antes/depois e confirme se somente o relatório foi criado. Se houver mudanças inesperadas, informe sem apagar.

Ao final, responda no terminal com o caminho do relatório, o parecer, a quantidade de mudanças extras por categoria, resultados dos testes, riscos principais e itens que precisam de decisão. Pare antes da implementação fiscal.
