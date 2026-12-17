# JCX local • Atualização do plano 0.8

## Conferência e histórico • quatro funcionalidades aprovadas

Os códigos abaixo identificam a nova rodada de sugestões. O controle de recebimentos continua fora do escopo.

| Requisito | Etapas | Comportamento e critério de aceite |
| --- | --- | --- |
| NF-08 • Prévia do DANFE | 3 e 7 | Mostrar destinatário, escola, itens, totais e informações adicionais antes do envio. Marcar cada página com “RASCUNHO — SEM VALIDADE FISCAL”. Testar 1 e 50 itens. Alterações invalidam a prévia anterior. Visualizar ou imprimir não transmite a nota. |
| NF-09 • Validação antes do envio | 3 e 7 | Conferir CPF ou CNPJ, designação quando aplicável, NCM, quantidades e totais. Na etapa fiscal, conferir também regras configuradas e validade do A1. Listar erros impeditivos e avisos separadamente, indicando linha e campo. Revalidar a versão final no servidor. Testar CPF sem escola, NCM ausente e certificado vencido simulado. |
| NF-10 • Detecção de duplicidade | 6 e 7 | Comparar vendas recentes por destinatário, escola quando houver, itens, quantidades e valores, independentemente da ordem. Mostrar número, data e total da candidata. Permitir confirmar uma venda distinta e registrar a decisão. Duplo clique ou resposta incerta de uma mesma transmissão exigem proteção contra reenvio. Testar dois pedidos iguais legítimos e uma tentativa repetida. |
| HIS-01 • Histórico de alterações | 2 a 8 | Registrar data e hora, documento, ação, autor quando disponível e diferenças relevantes. Cobrir preços, ajustes proporcionais, destinatário, versões de orçamento, confirmação de alerta, emissão, cancelamento e substituição. Consultar por documento e preservar versões anteriores. Não guardar senhas, certificado ou XML integral nos eventos. Testar persistência após reiniciar e impedir edição dos eventos pela interface. |

### Sequência de trabalho no Codex CLI

O README da etapa 1 registra 12 testes aprovados e duas prévias de terminal. Essa prévia lê XML existente. NF-08 parte de uma venda em rascunho. Preservar a função ler_nfe e o retorno Nota imutável. As etapas seguem o roteiro de oito etapas do pacote inicial.

- **2.** Criar cadastros, rascunhos e a base do histórico. Registrar e testar a troca de destinatário. 
- **3.** Integrar histórico de preços, prévia e validações locais ao editor.
- **4 e 5.** Registrar versões dos orçamentos de venda e serviço.
- **6.** Disponibilizar a linha do tempo por documento e a comparação com vendas recentes. Definir o intervalo de comparação antes de implementar a busca.
- **7.** Completar as verificações fiscais e exercitar o fluxo em homologação. Simular falhas sem usar credenciais reais nos testes.
- **8.** Conferir os eventos de cancelamento e substituição e o vínculo entre as notas.

### Prompt para atualizar o plano do repositório

```text
Leia AGENTS.md, README.md, docs/REQUISITOS.md, docs/ROTEIRO.md e este adendo. Incorpore NF-08, NF-09, NF-10 e HIS-01 aos requisitos e às etapas indicadas no roteiro. Preserve as alterações locais e a implementação da etapa 1. Evite duplicar requisitos. Atualize apenas a documentação e apresente o resumo das diferenças. Não implemente código nesta tarefa.
```
