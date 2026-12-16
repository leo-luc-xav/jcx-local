Execute somente a etapa 1 do roteiro. Leia AGENTS.md, docs/REQUISITOS.md, docs/ROTEIRO.md e referencia/extratores.py.txt. Implemente, sem alterar os arquivos de referência, o leitor de NF-e de venda em Python 3 no Debian. Crie um módulo importável, testes automatizados e um comando local de prévia textual que aceite o caminho de um XML. Documente a instalação e a execução no README. Use apenas as dependências necessárias. Sem servidor, banco, download de notas, geração de documentos ou transmissão fiscal nesta etapa.

Aceite nfeProc e NFe, com e sem namespace. Extraia número, série, data, chave quando presente, destinatário e endereço fiscal, escola, designação e endereço escolar, itens e total. Guarde o texto complementar original separadamente. Preserve código, NCM e unidade. Não descarte o último caractere de um endereço legítimo. Retorne avisos para dados opcionais ausentes e erros claros para valores inválidos. Não presuma pagamento confirmado, fonte de verba ou situação fiscal.

Critérios de aceitação para testes:
- teste-87.xml deve produzir designação 0000087, 9 itens, 73 unidades e R$ 2.466,64. Primeiro item com código 0000000000001, NCM 01234567, 3 unidades de R$ 250,28 e subtotal R$ 750,84.
- teste-88.xml deve produzir designação 0000088, destinatário MUNICIPIO FICTICIO, 1 item e R$ 1.998,95. Separar Rua Fiscal de Rua Escolar, 88 sem mensagem fiscal ou ponto solto.
- Testar também XML malformado, ausência de escola, item único, quantidade fracionária, valor inválido, divergência entre soma e total e nomes de escola com ponto. Não forçar a igualdade quando houver desconto ou frete. Sinalizar situações ainda não suportadas.
- Não codificar respostas específicas para essas amostras. Provar com teste de terceiro cenário de valores diferentes.

Execute os testes e as duas prévias. Mostre comandos, saída resumida, arquivos alterados, limitações e como verificar no Debian. Pare antes da etapa 2.
