# Plano incremental para o Codex CLI

Sugestão de arquitetura para uso individual no Debian: núcleo Python, SQLite, FastAPI e páginas renderizadas no servidor. O primeiro passo precisa apenas de Python e testes. A cada etapa, revisar a demonstração antes de avançar.

| Etapa | Entrega | Como verificar |
| --- | --- | --- |
| 1 | Leitura de NF-e de venda isolada | Critérios em PRIMEIRO_PROMPT.md e testes reproduzíveis |
| 2 | Cadastros e rascunhos locais | Alternar município, CEC e CPF sem misturar endereços. Recuperar após reiniciar |
| 3 | Tela de itens, Excel, CSV e colagem | Importar 50 itens, trocar ordem das colunas, avisar sobre preços impossíveis e salvar |
| 3.1 | Melhorias de uso após a interface inicial | Validar os 13 itens da rodada, inclusive CNPJ e CEP simulados, cadastro rápido e arraste com repetidos |
| 4 | Orçamentos de venda | Criar do zero, por tabela, nota salva ou XML. Conferir DOCX e PDF JCX, validade de 15 dias, valores e paginação |
| 5 | Orçamentos de serviço | Validar com NFS-e e modelo autorizados. Conferir descrição e valor. Sem emissão de serviço |
| 6 | Histórico, duplicação, backup e restauração | Evitar duplicatas e restaurar a base em pasta vazia. Acesso pelo Windows opcional após proteção da rede local |
| 7 | Emissão em homologação | Confirmar campos fiscais aplicáveis com o contador, testar rejeição, timeout e consulta antes de repetir |
| 8 | Eventos e transição para uso real | Ensaiar cancelamento e substituição em homologação, conferir série e última numeração no emissor ativo e validar contingência. Uso real exige decisão do responsável |

## Progresso

- Etapa 1 preservada. Leitor e testes originais permanecem independentes.
- Etapa 2 implementada e testada localmente. A revisão Alembic `0001` cria os cadastros, vínculos, rascunhos, itens, histórico inicial e cópias históricas. A duplicação cobre apenas rascunhos. A consulta técnica de eventos permite conferir HIS-01. Detalhes no [relatório da etapa 2](RELATORIO_ETAPA_2.md).
- Etapa 3 implementada e validada em três blocos. A interface local integra os cadastros e o salvamento versionado. O editor aceita Excel, CSV e colagem. NF-05, NF-08, a parte local de NF-09 e os eventos de alteração de preços de HIS-01 foram exercitados. Consulte o [relatório da etapa 3](RELATORIO_ETAPA_3.md).
- Etapa 3.1 implementada. Bloco A cobre 01–04 e 12 (CNPJ, CEP, escola vinculada, organização e PJ padrão). Bloco B cobre 05–11 e 13 (busca, fichas rápidas, listagens, Brasília, layout, produtos, ordem e filtros). Bloco C cobre regressão e navegador. As integrações foram simuladas na entrega inicial. Uma consulta pontual à Minha Receita foi validada na correção posterior. Consulte o [relatório da etapa 3.1](RELATORIO_ETAPA_3_1.md).
- Etapa 4 implementada e testada. A revisão 0002 inclui acervo individual de NF-e, vínculo com rascunho de venda e versões de orçamentos de mercadorias com DOCX e PDF JCX. A validação incluiu o navegador, LibreOffice e inspeção das páginas com 50 produtos. Veja o [relatório da etapa 4](RELATORIO_ETAPA_4.md).
- Etapa 4.1 com geração exclusiva JCX e download CSV na conferência e nas versões. Permanecem DOCX, PDF, ZIP, anexos externos e histórico. Veja o [relatório da etapa 4.1](RELATORIO_ETAPA_4_1.md).

- Etapa 5 implementada com entrada manual, NFS-e nacional, histórico, DOCX, PDF, TXT e ZIP JCX. Consulte o [relatório da etapa 5](RELATORIO_ETAPA_5.md).
- Etapa 6 implementada. Acervo com originais opcionais, histórico por escola, HIS-01, NF-10 com janela inicial de 30 dias e backup verificável. Veja o [relatório](RELATORIO_ETAPA_6.md). Etapas 7 e 8 pendentes.

## Conferência e histórico • versão 0.8

A etapa 1 permanece intacta. Preservar a função `ler_nfe` e seu retorno `Nota` imutável. A prévia de terminal lê um XML existente. A prévia da NF-08 parte de uma venda em rascunho.

| Etapa | Entrega adicional | Como verificar |
| --- | --- | --- |
| 2 | Iniciar HIS-01 nos cadastros e rascunhos | Trocar o destinatário, reiniciar e conferir os dados anteriores e novos no evento persistido. |
| 3 | Integrar HIS-01, NF-08 e NF-09 ao editor local | Conferir o histórico de preços e ajustes proporcionais. Visualizar e imprimir prévias com 1 e 50 itens sem transmissão. Verificar a marca em todas as páginas e a invalidação após editar. Aceitar CPF válido sem escola e apontar NCM ausente como erro impeditivo na linha e no campo corretos, separado dos avisos. |
| 4 | Registrar versões de orçamentos de venda (HIS-01) | Alterar um orçamento e conferir a preservação da versão anterior. |
| 5 | Registrar versões de orçamentos de serviço (HIS-01) | Revisar a descrição e conferir as duas versões. |
| 6 | Disponibilizar a linha do tempo por documento (HIS-01) e a comparação de vendas (NF-10). Definir o intervalo antes de implementar a busca. | Conferir a persistência após reiniciar e impedir a edição de eventos pela interface. Testar dois pedidos legítimos iguais com linhas em ordem diferente. Conferir número, data e total da venda encontrada, confirmar a venda distinta e verificar o registro da decisão. |
| 7 | Integrar NF-08, NF-09, NF-10 e o registro da emissão (HIS-01) ao fluxo de homologação | Conferir a prévia final e revalidar no servidor as regras configuradas e os dados da venda. Simular A1 vencido, duplo clique e resposta incerta sem credenciais reais. Verificar o bloqueio por certificado vencido, a consulta antes de repetir e a ausência de reenvio indevido. |
| 8 | Conferir cancelamento e substituição (HIS-01 e NF-06) | Consultar os eventos de ambas as notas e verificar o vínculo, os protocolos separados e a preservação do original. |

## Materiais posteriores

O pacote já contém o necessário para começar a etapa 1. Nas etapas 4 e 5, consultar localmente o leitor-xml completo e modelos próprios. Usar um XML de serviço anonimizado para validar a extração. Os arquivos amostras/teste-87.xml e teste-88.xml são fragmentos sintéticos de teste sem assinatura ou validade fiscal. Identificadores fictícios divergem dos reais por escolha deliberada.
