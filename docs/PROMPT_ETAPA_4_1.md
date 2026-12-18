# JCX Local • Etapa 4.1 • Três layouts e download em lote

Implemente esta extensão dos orçamentos de venda sobre o código existente no Debian. Leia AGENTS.md, README, requisitos, roteiro, prompt e relatório da etapa 4 quando disponíveis. Verifique o Git e rode os testes com banco e diretório de saída temporários e dados fictícios. Preserve alterações locais, documentos antigos e o fluxo atual de JCX. Não faça commit ou push. Não avance para serviços ou emissão fiscal.

## Modelos e origem

- Localize JCX.docx, JULEVI.docx e CET.docx em template-venda do leitor-xml ou em caminhos configuráveis. Use apenas esses arquivos como referências visuais. Preserve os originais. Não execute o app legado.
- Manter JCX como padrão e oferecer três apresentações visuais do mesmo orçamento da JCX. Para as variações baseadas em JULEVI e CET, aproveitar tipografia, cores, organização e tabela em cópias próprias, reconstruindo as partes necessárias com a identidade da JCX. Verificar também imagens, logotipos, marcas d’água, caixas de texto, metadados, links, cabeçalhos e rodapés. Na dúvida sobre identidade residual, impedir a exportação daquela variação e avisar. Não alterar o modelo antigo em disco.
- Apresentar na interface nomes descritivos dos layouts. Indicar que são versões visuais de uma única proposta. Manter o mesmo emitente, data real, validade de 15 dias, destinatário, escola, itens, ordem, preços e total. Não gerar cotações independentes em nome de outros fornecedores, retroceder datas ou alterar preços por modelo.
- Permitir anexar separadamente propostas originais recebidas de fornecedores, preservando os arquivos sem edição. Identificar como anexos externos. Incluir no pacote apenas quando solicitado, em pasta separada. Validar tipo, tamanho e nome. Não executar conteúdo dos anexos.

## Interface e exportação

1. No orçamento de venda, criar seção Modelos com caixas de seleção, Selecionar todos, Gerar selecionados e Gerar todos. Preservar a geração de um único modelo. Mostrar progresso e situação de cada formato. Permitir baixar DOCX e PDF individualmente.
2. Oferecer Baixar todos (ZIP) com opções Somente PDF, Somente DOCX e Ambos (padrão). O lote completo contém três PDFs e três DOCX, organizados por layout. Identificar o arquivo por escola ou cliente, data e versão interna, com nomes seguros. Após geração bem-sucedida, permitir baixar novamente sem recriar versões.
3. Gerar a partir de uma única versão salva. Bloquear durante conflito ou gravação pendente. Identificar arquivos por orçamento, versão, layout e formato. Não misturar versões nem substituir exportações antigas. O ZIP deve ser montado de uma lista explícita dos arquivos da versão selecionada, sem varrer diretórios ou aceitar caminhos enviados pelo navegador.
4. Reutilizar conversão pelo LibreOffice, validar saída e manter DOCX se o PDF falhar. Permitir repetir somente as falhas. Exibir a quantidade pronta e os ausentes. Em falha parcial, oferecer Baixar disponíveis com identificação clara. Impedir duplicação por duplo clique. Registrar geração e download separadamente em HIS-01.
5. Se necessário, criar migração Alembic incremental e verificar preservação de orçamentos JCX antigos. Manter dados e modelos privados fora do Git.

## Aceitação

- Testar 1, 9 e 50 itens, códigos com zeros iniciais, moeda única, nomes longos, paginação e totais iguais. Conferir visualmente os três PDFs e a identidade do emitente em todas as páginas. Verificar ausência de dados residuais dos modelos de referência.
- Testar exportação individual, múltipla e completa. Abrir ZIP e conferir arquivos esperados, integridade e ausência de outras versões, XMLs ou anexos não selecionados. Simular modelo indisponível, falha parcial, nova tentativa, edição concorrente e repetição do download.
- Executar testes de serviço, HTTP e navegador, suíte completa, alembic check, pip check e git diff --check. Atualizar documentação e entregar docs/RELATORIO_ETAPA_4_1.md com resultados, limitações e comandos de reprodução. Distinguir testes simulados de validação dos layouts reais.
