# Plano incremental para o Codex CLI

Sugestão de arquitetura para uso individual no Debian: núcleo Python, SQLite, FastAPI e páginas renderizadas no servidor. O primeiro passo precisa apenas de Python e testes. A cada etapa, revisar a demonstração antes de avançar.

| Etapa | Entrega | Como verificar |
| --- | --- | --- |
| 1 | Leitura de NF-e de venda isolada | Critérios em PRIMEIRO_PROMPT.md e testes reproduzíveis |
| 2 | Cadastros e rascunhos locais | Alternar município, CEC e CPF sem misturar endereços. Recuperar após reiniciar |
| 3 | Tela de itens, Excel, CSV e colagem | Importar 50 itens, trocar ordem das colunas, avisar sobre preços impossíveis e salvar |
| 4 | Orçamentos de venda | Criar do zero, por tabela, nota salva ou XML. Conferir DOCX e PDF JCX, validade de 15 dias, valores e paginação |
| 5 | Orçamentos de serviço | Validar com NFS-e e modelo autorizados. Conferir descrição e valor. Sem emissão de serviço |
| 6 | Histórico, duplicação, backup e restauração | Evitar duplicatas e restaurar a base em pasta vazia. Acesso pelo Windows opcional após proteção da rede local |
| 7 | Emissão em homologação | Confirmar campos fiscais aplicáveis com o contador, testar rejeição, timeout e consulta antes de repetir |
| 8 | Eventos e transição para uso real | Ensaiar cancelamento e substituição em homologação, conferir série e última numeração no emissor ativo e validar contingência. Uso real exige decisão do responsável |

## Materiais posteriores

O pacote já contém o necessário para começar a etapa 1. Nas etapas 4 e 5, consultar localmente o leitor-xml completo e modelos próprios. Usar um XML de serviço anonimizado para validar a extração. Os arquivos amostras/teste-87.xml e teste-88.xml são fragmentos sintéticos de teste sem assinatura ou validade fiscal. Identificadores fictícios divergem dos reais por escolha deliberada.
