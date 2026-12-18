# Sistema de notas fiscais e orçamentos

**Cópia de trabalho sem anexos fiscais e sem o roteiro anterior • Requisitos • Versão 0.8 com etapa 3.1 • 16/12/2026**

## Objetivo e contexto

Reunir em um site de uso local a emissão de notas de venda e a criação de orçamentos para escolas públicas. A empresa realiza reformas prediais e vende produtos diversos. O responsável confirmou o porte de microempresa (ME). Os dois XMLs analisados registram CRT 1, Simples Nacional. A empresa possui certificado A1 e emite cerca de dez notas por mês. O principal ganho esperado é eliminar a digitação repetida de itens já presentes em planilhas.

A empresa está registrada no município do Rio de Janeiro, possui inscrição estadual e vende somente dentro do estado do RJ. Revende mercadorias compradas de terceiros. A própria empresa entrega sem cobrar frete. Os pagamentos costumam ocorrer por Pix ou cartão. Atende escolas públicas, principalmente da capital, e pessoas físicas geralmente ligadas às escolas.

## Navegação e cadastros compartilhados

O site terá duas áreas principais, **Notas fiscais** e **Orçamentos**, e uma área de apoio, **Cadastros**. O uso pelo navegador local dispensa hospedagem pública. A transmissão fiscal exige conexão com o serviço autorizador.

- **CAD-01 — Clientes.** Cadastrar, consultar e editar pessoas jurídicas com CNPJ e pessoas físicas com CPF, com seus dados de faturamento.
- **CAD-02 — Escolas.** Manter uma ficha própria por escola, com nome, endereço completo, designação única de sete algarismos armazenada como texto para preservar zeros iniciais e vínculo com o CNPJ de um único CEC (Conselho Escola Comunidade) da unidade. A identidade da escola deve ser independente do CNPJ do cliente.
- **CAD-03 — Vínculos.** Permitir associar cliente e escola e reutilizar ambos nos dois módulos. A escolha da escola deve preservar os dados fiscais do cliente e vice-versa. O mesmo município pode atender várias escolas. Cada escola pode ser atendida pelo município ou pelo seu CEC, conforme a venda.

## Notas fiscais de venda

A primeira versão emitirá somente NF-e de mercadorias. A emissão de NFS-e fica para uma etapa futura. O módulo de orçamentos continua aceitando XML de serviços.

### Início de cada venda

| Opção | Destinatário | Comportamento |
| --- | --- | --- |
| Municipal (padrão) | Município | Usar o mesmo CNPJ municipal nas vendas habituais da capital. Para outra prefeitura, confirmar o destinatário antes de emitir. |
| CEC (verba federal) | CEC da escola | Buscar o CNPJ do CEC vinculado à escola selecionada. |
| Pessoa física | Pessoa identificada pelo CPF | Selecionar ou cadastrar a pessoa. Escola opcional, com inclusão manual dos dados nas informações adicionais. |

Ao trocar escola ou modalidade, atualizar o destinatário conforme o vínculo e a prévia das informações adicionais. Se faltar o CNPJ do CEC, indicar a pendência sem usar o município como substituto.

**Informações adicionais.** Preencher automaticamente nas vendas municipais e federais. Para CPF, permitir inserir os dados da escola manualmente sem alterar o destinatário. Preservar textos complementares do usuário. Exibir a designação entre parênteses, com os sete algarismos. Exemplo fictício

> PCRJ/E/CRE (0123456) Escola Municipal Exemplo. Rua Exemplo, 100, Rio de Janeiro – RJ.

### Preparação e emissão

- **NF-01 — Criação manual.** Abrir uma nota em branco, selecionar cliente e, quando aplicável, escola e preencher os itens sem importar arquivos. No uso habitual, priorizar os três campos que o usuário digita no Sebrae por produto — descrição, valor unitário e NCM. Manter a quantidade visível e editável e preservar sempre a quantidade importada. A quantidade pertence à linha da venda, não ao cadastro do produto. Informá-la na montagem da nota, exigindo inteiro positivo. Atender vendas com 1, 10 e 50 produtos distintos, sem estabelecer 50 como limite.
- **NF-02 — Importação.** Montar uma única nota com as linhas de uma planilha Excel ou CSV. Aproveitar descrição, valor unitário, quantidade e NCM. Solicitar os dados faltantes sem exigir a busca ou o cadastro manual de cada produto, mesmo quando ele já apareceu em outra venda.
  - Aceitar as quatro colunas em qualquer ordem, sem arquivo modelo ou cabeçalhos fixos. Aplicar o mesmo fluxo a notas, orçamentos e colagem pelo Ctrl+V.
  - Proposta de interação: sugerir correspondências pelos títulos quando presentes. Mostrar uma prévia e oferecer seletores de coluna se faltarem títulos ou houver ambiguidade. Permitir ignorar colunas extras. Não trocar quantidade e preço com base apenas no aspecto numérico.
  - Ler valores brasileiros como 1.998,95 e preservar os oito dígitos do NCM, inclusive zeros iniciais. Sinalizar valores ambíguos antes de importar.
- **NF-03 — Conferência.** Permitir incluir, alterar e remover itens antes da emissão, recalcular subtotais e total e indicar as linhas que precisam de correção.
- **NF-04 — Emissão própria.** Integrar a NF-e de venda diretamente à SEFAZ com certificado A1. Prever testes em homologação, confirmação de envio, consulta da autorização, tratamento de rejeições, prevenção de duplicidade (NF-10) e acesso ao XML autorizado e ao DANFE.

### NF-05 — Ajustar preços ao total acordado (opcional)

- Oferecer a opção em notas manuais e importadas, antes da emissão. Manter os preços originais se estiver desativada.
- Informar o total acordado para a venda. Preservar itens e quantidades. Calcular a proporção usando o valor de cada linha, considerando a quantidade. Exibir preços anteriores e propostos, subtotais e total para conferência. Permitir desfazer.
- Aplicar somente preços compatíveis com a venda e as condições da compra. Se os preços unitários já estiverem fixados no pedido ou contrato, sinalizar divergências antes de confirmar.
- Trabalhar com centavos inteiros ou aritmética decimal exata. Exibir preços, subtotais e totais com duas casas decimais em ambos os módulos. Sinalizar preços importados com frações de centavo. Não arredondar silenciosamente nem usar ponto flutuante binário.
- **Regra proposta para resíduos.** Buscar a distribuição de centavos que mais se aproxime da proporção original e feche exatamente o total. Cada variação de R$ 0,01 no preço unitário altera a linha de acordo com a quantidade. Destacar qualquer diferença de proporção para aprovação. Recalcular a nota inteira e conferir o total final.
- Se for impossível, manter o rascunho original, explicar o motivo e mostrar os totais viáveis mais próximos. Não aplicar um total diferente sem escolha explícita. Não inventar itens nem alterar quantidades. Impedir o cálculo proporcional se o valor de partida for zero.

### NF-06 — Substituir uma nota

1. Copiar os dados comerciais da nota para um rascunho editável, incluindo modalidade, cliente, escola, itens, valores e informações adicionais. Preservar o original. Gerar identificação fiscal própria para a nova nota, sem copiar chave, protocolo, assinatura ou autorização.
2. Validar o rascunho e verificar a possibilidade de cancelamento da original, incluindo prazo e circulação da mercadoria. Mostrar número, destinatário, valores e alterações. Pedir justificativa e confirmação explícita antes de qualquer efeito fiscal. Desistir mantém a original intacta.
3. **Sequência proposta.** Solicitar o cancelamento e aguardar a confirmação da SEFAZ antes de transmitir a nova NF-e. Se houver rejeição ou dúvida sobre o resultado, interromper e consultar a situação antes de repetir.
4. Vincular os documentos e registrar os protocolos separadamente. Se a original foi cancelada e a nova foi rejeitada, exibir “Original cancelada — nova nota pendente”, preservar o rascunho para correção e evitar novo cancelamento. Só concluir quando a nova nota for autorizada.

### NF-07 — Preenchimento automático

O usuário mantém os demais valores sugeridos pelo Sebrae. Reproduzir a simplicidade dessa rotina. Comparar XMLs autorizados de operações representativas e identificar quais campos se repetem e quais dependem do produto, do destinatário ou da venda. Documentar a origem dos valores e validar as regras fiscais antes de usá-las. Não presumir que um valor observado é universal. Solicitar apenas informações pendentes ou inconsistentes, com acesso aos detalhes antes da emissão.

### NF-08 — Prévia do DANFE

Antes do envio, gerar a prévia a partir do rascunho da venda. Mostrar destinatário, escola quando houver, itens, totais e informações adicionais. Marcar cada página com “RASCUNHO — SEM VALIDADE FISCAL”. Qualquer alteração na venda invalida a prévia anterior. Visualizar ou imprimir a prévia nunca transmite a nota.

### NF-09 — Validação antes do envio

No editor, conferir CPF ou CNPJ do destinatário, designação da escola quando aplicável, NCM, quantidades e totais. Separar erros que impedem o envio de avisos e indicar o campo e a linha correspondente, quando houver. Na etapa fiscal, verificar também as regras fiscais configuradas e a validade do certificado A1. Revalidar a versão final no servidor antes da transmissão.

### NF-10 — Detecção de duplicidade

Comparar a venda com vendas recentes pelo destinatário, escola quando houver, itens, quantidades e valores, independentemente da ordem das linhas. Mostrar número, data e total de cada possível duplicata. Permitir que o usuário confirme que se trata de uma venda distinta e registrar a decisão em HIS-01.

Proteger a mesma transmissão contra reenvio, inclusive por duplo clique. Se a resposta for incerta, bloquear nova tentativa até esclarecer a situação por consulta à SEFAZ. A confirmação de venda distinta não libera a repetição de uma transmissão incerta.

## HIS-01 — Histórico de alterações

Manter uma linha do tempo consultável por documento. Registrar data e hora, documento, ação, autor quando disponível e diferenças relevantes entre os dados anteriores e os novos. Preservar as versões anteriores e os eventos após reiniciar. A interface deve permitir apenas a consulta dos eventos.

Cobrir trocas de destinatário, mudanças de preços, ajustes proporcionais, versões de orçamentos de venda e serviço, confirmações de alertas de duplicidade, emissão, cancelamento e substituição. Preservar o vínculo entre as notas da substituição. Excluir dos eventos senhas, certificado e XML integral.

## Orçamentos

Ao iniciar, oferecer **Criar do zero**, **Escolher nota do sistema**, **Abrir XML do computador** e **Importar Excel ou CSV**. Todas as opções levam à revisão e à exportação em DOCX e PDF.

- **ORC-07 — Regras comerciais.** Cada orçamento corresponde a uma única nota quando houver vínculo. Pode ser preparado antes ou, mais frequentemente, depois da emissão. Permitir orçamento sem nota prévia. Registrar a data real de criação do orçamento e preservar a data da nota separadamente. Validade de 15 dias, sem numeração comercial, assinatura ou condições de pagamento. Cada proposta pertence ao respectivo emitente e depende de seus próprios dados comerciais e autorização. A edição manual serve principalmente para corrigir problemas de importação.
- **ORC-08 — Planilhas.** Importar Excel e CSV no editor de orçamento. Aceitar também colagem de células.
- **ORC-09 — Converter em venda (02).** Gerar rascunho de NF-e a partir de orçamento de mercadorias, reaproveitar escola, destinatário, produtos, quantidades e valores, conferir campos fiscais e exigir confirmação de emissão. Se já houver nota vinculada, mostrar o vínculo para evitar duplicidade.

- **ORC-06 — Nota do sistema.** Selecionar uma nota já gerada e aproveitar seus dados, escola, cliente e itens em uma cópia editável sem baixar e reenviar o XML. Manter a nota original intacta.
- **ORC-01 — Criação manual.** Abrir um orçamento em branco, selecionar cliente e escola, inserir produtos ou serviços e valores e gerar os documentos sem exigir planilha, XML ou nota anterior.
- **ORC-02 — Criação a partir de XML.** Incorporar o fluxo do leitor-xml ao site. Aceitar XML de NF-e e NFS-e, inclusive XML de venda gerado pela própria empresa. Identificar o tipo, extrair e normalizar dados da nota, das partes, dos itens ou serviços e dos valores.
- **ORC-03 — Revisão.** Apresentar os dados em formulário editável, sinalizar ausências e permitir complementos e ajustes antes da exportação. As alterações do orçamento devem preservar o XML fiscal original.
- **ORC-04 — Documentos.** Usar os modelos DOCX existentes com seus marcadores, gerar o DOCX editável e converter automaticamente para PDF. Disponibilizar as mesmas saídas para orçamentos manuais e importados.
- **ORC-05 — Arquivos e erros.** Permitir configurar pastas de origem e destino, organizar os documentos gerados e identificar falhas por arquivo. Uma entrada malformada não deve interromper o processamento das demais.

## Integração do leitor-xml • análise de 16/12/2026

O ZIP original, externo a este repositório, contém app.py, requirements.txt, seis modelos e orçamentos anteriores. O código examinado usa Streamlit. A interface e as funções de extração e exportação convivem no mesmo arquivo. Não importar app.py diretamente no site, pois isso executa a interface. Preservar a pasta orcamentos/ como acervo privado, fora dos testes e do Git.

| Função ou recurso | Aproveitamento e correções |
| --- | --- |
| extrair_dados_venda | Aproveitar o tratamento de um ou vários itens. Conservar a designação de sete dígitos, o código completo, NCM, unidade, chave e destinatário. Atualmente remove a designação, reduz o código aos quatro últimos caracteres e deixa um ponto solto no endereço. |
| extrair_dados_servico | Aproveitar a leitura da descrição e da escola. Sugerir vServ e separar vBC, líquido, data da DPS e data do orçamento. Validar com XML real. Preservar descrição quando faltar o marcador da escola. |
| Leitura do XML | A interface identifica raízes que os extratores não cobrem. Normalizar nfeProc/NFe e NFSe/infNFSe, tratar ausências e informar formatos incompatíveis. |
| safe_float | Substituir por decimal exato, validar vírgula brasileira, inteiros positivos e campos vazios. Não converter erros em zeros silenciosamente. |
| gerar_tabela_docx | Os três modelos de venda têm uma segunda tabela com cinco colunas. Validar a estrutura antes de inserir código, descrição, quantidade, preço e subtotal. Corrigir moeda duplicada e testar paginação com 50 itens. |
| salvar_orcamentos | Reutilizar a renderização de serviços via python-docx, sem dependência de componentes visuais. Aplicar a organização de pastas aprovada e evitar sobrescritas de orçamentos avulsos. |
| conversao_pdf_segura | Reutilizar a chamada local ao LibreOffice ou soffice, com retorno de erro independente do Streamlit. Verificar se o PDF existe, tem conteúdo e é da execução atual. Preservar o DOCX se houver falha. |

### Serviço na etapa 5

O orçamento usa apenas o modelo JCX de serviço, com descrição multilinha e
valor em centavos, sem produto obrigatório. Permitir TXT do cliente e do
serviço na conferência e no histórico, além de DOCX, PDF e ZIP. Manter
o tomador separado do local do serviço e as datas da NFS-e e DPS separadas
da data efetiva da proposta. Não emitir NFS-e.

### Modelos e integridade

- Venda somente com JCX.docx, marcadores nome, endereco, data e valor, validade de 15 dias e preços originais sem multiplicadores.
- CSV da conferência ou da versão JCX salva com escola ou destinatário, endereço, data, total, código, descrição, unidade, quantidade, preço unitário e subtotal por item. Preservar a ordem e os dados históricos.
- O ajuste comercial opcional da NF-05 continua separado da escolha de modelo. Cada orçamento tem data própria e mantém referência à nota de origem.

## Funcionalidades aprovadas

A numeração entre parênteses remete à lista de sugestões. A conversão de orçamento em nota (02) consta em ORC-09.

- **Colagem (01).** Aceitar Ctrl+V do Excel em notas e orçamentos, com conferência das colunas e erros por linha.
- **Histórico por escola (03).** Reunir notas, orçamentos, produtos fornecidos, última venda, totais gerais e anuais e filtro municipal ou federal. Excluir canceladas dos totais e evitar dupla contagem de substituições.
- **Rascunhos (05).** Salvar automaticamente e recuperar o trabalho após fechar o navegador ou reiniciar o computador. A recuperação nunca deve transmitir nota.
- **Busca de escolas (06).** Pesquisar por nome parcial, designação, CNPJ do CEC, bairro e CRE quando disponíveis. Aproveitar os dados existentes sem exigir campos adicionais.
- **Arquivos (09).** Organizar por ano, escola, tipo de nota e documento. Exemplo de caminho sugerido: `2026/Escola Exemplo/Venda/NF-000125/`. Manter também `Serviço/` desde a primeira versão para documentos importados. Municipal e CEC compartilham a pasta do mesmo tipo. Guardar XML, representação em PDF e orçamentos DOCX/PDF relacionados. Permitir baixar o conjunto em ZIP. Para CPF sem escola e orçamentos avulsos, prever pastas próprias sem exigir uma nota.
- **Backup (10).** Cópias automáticas do banco, XMLs, orçamentos, modelos e documentos, com destino configurável, proteção de dados sensíveis e teste de restauração.
- **Duplicação (11).** Copiar nota ou orçamento para rascunho independente, sem cancelar ou alterar o original, sem reutilizar identificadores fiscais e sem transmitir automaticamente.

## Pagamento na nota e limites do escopo

O Sebrae preenche automaticamente a forma de pagamento. Prever sugestão automática revisável conforme a operação. Preservar os valores históricos ao importar XMLs. Não fixar tPag 90 como padrão para novas vendas só porque aparece nos exemplos.

A funcionalidade 04 foi descartada. Sem baixa manual, consulta de recebimentos, conciliação, integração bancária ou com maquininhas. O histórico apresenta valores das vendas, sem classificá-las como pagas ou em aberto.

## Ambiente e expansão

Uso principal por Leonardo em notebook Debian, com possível uso futuro pelo pai. Priorizar acesso pelo navegador do Windows na rede local se viável, com o Debian ligado e acesso protegido. Acesso pelo iPhone em etapa posterior. Avaliar importação em lote do histórico do Sebrae se o esforço for baixo, evitando duplicatas pela chave de acesso e sem retransmitir documentos.

Os códigos NF-08, NF-09, NF-10 e HIS-01 pertencem à rodada 0.8. As sugestões 07, 08, 12 e 13 da lista anterior ficaram fora do escopo aprovado. Permanecem o uso dos modelos existentes e a leitura de NFS-e.

## Pontos a verificar

1. Para escolas de outros municípios, qual entidade deve ser faturada em cada modalidade?
2. Confirmar os indicadores do destinatário e consumidor final, pagamento, entrega, série, numeração, regras fiscais e credenciamento antes de produção. O importador pode ser testado com tabelas de formatos variados reproduzindo os dois exemplos.
3. Validar NFS-e de serviço, a validade impressa e a paginação. Definir destino de backup.
4. Definir o intervalo de vendas recentes da NF-10 antes de implementar a busca na etapa 6.

## Cenários para conferir o resultado

- Colar 50 linhas, recuperar o rascunho e conferir as quantidades. Rejeitar quantidade fracionária com indicação da linha.
- Gerar orçamento antes e depois da venda. Verificar validade de 15 dias e independência entre as datas dos documentos.
- Confirmar que CPF sem escola não herda dados da operação anterior. Verificar que duplicar não cancela a nota.
- Importar o item da nota 88 em ordens diferentes e sem cabeçalho, com seleção de colunas. Conferir o total de R$ 1.998,95 e o vínculo correto com a escola 0000088.

- Importar uma venda com 30 linhas e conferir os 30 itens na mesma nota sem pesquisar individualmente os produtos.
- Criar uma nota e um orçamento do zero sem selecionar arquivo algum.
- Selecionar a escola e o cliente e conferir separadamente os dados da unidade atendida e da entidade faturada.
- Importar um XML de cada tipo, ajustar os dados do orçamento e gerar DOCX e PDF preservando os originais.
- Processar um XML inválido junto de um válido e identificar o erro sem perder o resultado válido.
- Iniciar com Municipal e alternar para CEC na mesma escola. Conferir a mudança de CNPJ e a preservação da designação 0123456. Alternar para pessoa física e verificar que o CPF substitui o CNPJ.
- Ajustar 2 unidades de R$ 10,00 e 1 de R$ 30,00 para R$ 60,00. Esperar preços unitários de R$ 12,00 e R$ 36,00.
- Com apenas 3 unidades iguais e sem outros componentes, solicitar R$ 100,00. Mostrar R$ 99,99 e R$ 100,02 como alternativas, sem aplicar nenhuma automaticamente.
- Desistir da substituição antes da confirmação e verificar que nenhum evento fiscal foi transmitido. Simular rejeição da nova nota após cancelamento e conferir a pendência.

- Conferir se a designação 0123456 aparece como (0123456) nas informações adicionais, sem perder o zero inicial.
- Gerar orçamentos pela nota salva e pelo mesmo XML aberto no computador. Conferir itens e totais equivalentes, editar uma cópia e verificar que a nota original permanece inalterada.


## Etapa 3.1 • complementos de usabilidade

Os números desta seção são locais à rodada 3.1. Permanecem os códigos e as decisões das rodadas anteriores.

| Melhoria | Regra de aceite |
| --- | --- |
| 01 | Procurar o CNPJ válido localmente, incluindo inativos. Em novo PJ, aguardar 400 ms e sugerir campos da Minha Receita se o CNPJ numérico não existir. Validar a resposta, identificar a fonte, ignorar respostas antigas e preservar edições. Não enviar CPF nem inferir IE ou situação interna. |
| 02 | Consultar CEP manualmente digitado no ViaCEP após oito dígitos, inclusive nas fichas rápidas. Proteger número e complemento. CEP sugerido pelo CNPJ não dispara nova consulta. Permitir desligar automatismos e concluir offline. |
| 03 | No CEC salvo, propor escola independente, com nome revisável, endereço copiado, designação única e município explícito. Abrir a escola se já houver vínculo. Cancelar não desfaz o cadastro do CEC. |
| 04 | Agrupar identificação, endereço e contato. Exibir apenas campos aplicáveis e erros com foco. Manter natureza e papel fixos nos existentes. |
| 05 | Selecionar por busca local sem distinção de caixa e acentos, com identificadores e teclado. Texto livre não altera o ID. |
| 06 | Criar cliente, escola e CEC em diálogos compartilhados com retorno ao rascunho, respeitando modalidade, dados pendentes, versão e seleção. |
| 07 | Listar documento com ID interno, escola e designação, destinatário, valor em reais, atualização e ações. Diferenciar valor ausente de zero. |
| 08 | Apresentar instantes em Brasília com America/Sao_Paulo. Preservar UTC no banco e datas civis sem conversão. |
| 09 | Reduzir espaços vazios. Total, ajuste da venda e estado de salvamento permanecem acessíveis no rodapé. |
| 10 | Priorizar a descrição expansível, preservar NCM e preços e limitar a rolagem horizontal à tabela. |
| 11 | Permitir arraste por alça, botões e teclado. Preservar IDs, ordem e valores na transação versionada. Alteração real invalida prévia e reversão anterior. |
| 12 | Iniciar novo cliente como PJ, exceto quando houver contexto explícito como PF. Ao mudar natureza, cancelar sugestões pendentes. |
| 13 | Abrir notas em Rascunhos. Todas lista documentos de venda não arquivados. Autorizadas e Canceladas indisponíveis até a integração fiscal. Orçamentos não usam esses filtros. |

Consultas externas são opcionais e unitárias. Usar somente HTTPS para provedores fixos, com limites de resposta e tempo, sem seguir redirecionamentos ou registrar dados brutos. Exigir revisão e salvamento explícito. A etapa não inclui transmissão ou qualquer operação fiscal.
