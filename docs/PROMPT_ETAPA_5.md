# JCX Local • Etapa 5 • Orçamentos de serviço

Implemente a etapa 5 no repositório atual do Debian. Entregue o fluxo completo de orçamento de serviço, da entrada manual ou XML de NFS-e ao download DOCX, PDF e ZIP. Não emitir NFS-e. Apresente um plano breve e prossiga com implementação, testes e revisão, sem commit, push ou publicação.

## 1. Diagnóstico antes de editar

Leia AGENTS.md, README.md, docs/REQUISITOS.md, docs/ROTEIRO.md, docs/BANCO_DE_DADOS.md e os relatórios disponíveis, inclusive das etapas 4 e 4.1. Inspecione o estado real do Git, serviços, migrações, editor e exportador. Não suponha que todo prompt anterior foi executado. Preserve alterações locais e não recrie os layouts de venda descartados. Não altere o leitor-xml original.

Use .venv, JCX_BANCO temporário, diretório de exportação de teste isolado, consultas externas simuladas e servidor em 127.0.0.1 numa porta livre. Não interrompa o servidor do usuário. Rode alembic upgrade head e python -m unittest discover -v. Registre a linha de base real. Use exclusivamente dados fictícios nos testes. Reaproveite os mecanismos de versão, auditoria, configuração de emitente, downloads e proteção de rotas. Se necessário, faça migração Alembic incremental e teste também atualização com registros anteriores.

## 2. Entrada e edição

- Em Orçamentos → Orçamento de serviço, permitir começar em branco, abrir XML local ou escolher NFS-e de serviço importada anteriormente. Se não houver histórico, exibir opção de importar. Preservar o fluxo de venda existente.
- Campos editáveis: cliente, escola quando aplicável, endereço, descrição multilinha, valor do serviço, observações e data real do orçamento. Exibir separadamente referência e datas da nota quando houver. Não exigir produto, quantidade, NCM ou nota anterior. Permitir rascunho incompleto. Exigir descrição, valor válido e identificação suficiente para exportar.
- Manter busca, cadastro rápido, Municipal/CEC/CPF, orçamento avulso, salvamento automático, recuperação após reinício e proteção contra conflito de versões. O município pode ser o tomador e a escola o local do serviço. Não misturar endereços. Para CPF, escola opcional.
- Preservar a descrição original e apresentar a versão editável separadamente. Ao reconhecer PCRJ/E/CRE (0515020), manter os sete algarismos como texto e procurar a escola por designação. Aceitar espaços adicionais e nomes com abreviações. Sem marcador ou se houver ambiguidade, manter o texto completo e permitir correção. Não cadastrar nem sobrescrever dados automaticamente.

## 3. Leitor de NFS-e

Consulte os trechos históricos em referencia/extratores.py.txt e, se disponível, ../leitor-xml/app.py, sem importar a interface Streamlit. Isole a leitura em módulo testável. Use os mecanismos seguros já existentes para limitar tamanho e rejeitar XML malformado, DTD e entidades externas. Não registrar XML integral ou dados pessoais nos logs. Não enviar arquivos a serviços externos.

- Comece pelo padrão nacional NFSe/infNFSe com DPS/infDPS, com ou sem namespace. Diferencie NFS-e de NF-e de produtos e DPS avulsa. Não declarar suporte universal a padrões municipais. Para layout inesperado, fornecer mensagem clara e alternativa manual.
- Extrair identificador, número da nota, prestador, tomador, descrição, endereços e valores disponíveis. Para a descrição nacional, observar DPS/infDPS/serv/cServ/xDescServ. Conservar datas com sua origem. Não apresentar a emissão da DPS como se fosse data da nota ou do orçamento.
- Sugerir o valor do serviço a partir de DPS/infDPS/valores/vServPrest/vServ quando aplicável. Conferir o leiaute usado na documentação técnica do portal nacional https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica e na NT 009, versão 1.02, página 21. A função antiga usava vBC. Manter base de cálculo, valor líquido e valor do serviço separados. Se vServ faltar, não substituir automaticamente por base, líquido ou zero. Pedir revisão. Mostrar diferenças, descontos e retenções disponíveis sem tentar recalcular tributos. Manter origem do valor e alterações.
- Usar Decimal e centavos inteiros, aceitar entrada brasileira e exibir R$ com duas casas. Não descartar frações de centavo silenciosamente.
- Mostrar prévia e avisos antes de importar. Não alterar o XML original. Evitar duplicação da mesma origem por reenvio. Não depender só do número da nota para identificação. Permitir associar apenas uma nota por orçamento. Nenhuma leitura local comprova autorização atual.

## 4. Modelos originais e geração

- Inspecionar a pasta template-servico do leitor-xml, por caminho local configurável. Há JCX.docx, JULEVI.docx e MAD.docx. CET pertence às vendas. Preservar os DOCX originais e não criar layouts alternativos.
- Reutilizar o mecanismo de seleção de modelo por emitente da aplicação. Cada proposta usa o modelo correspondente ao seu emitente autorizado, com seus próprios dados e valores confirmados. Para JCX usar JCX.docx. Manter propostas originais externas separadas. Não fabricar cotações concorrentes, aplicar aumentos automáticos por modelo ou sortear datas retroativas. Não gerar documentos de outras empresas a partir da mesma nota.
- Mapear {{ nome }}, {{ endereco }}, {{ descricao }}, {{ valor }} e {{ data }} em parágrafos e tabelas. Preservar cabeçalhos, rodapés, imagens, estilos, acentos, quebras de linha e caracteres como & e <. Tratar marcadores divididos em trechos. Não interpretar conteúdo do XML como instrução de template. Conferir ausência de marcadores residuais e moeda duplicada.
- Data efetiva do orçamento em America/Sao_Paulo, validade de 15 dias, sem numeração comercial, assinatura ou condições de pagamento. Manter a data de emissão da nota independente. Não sobrescrever versões anteriores.
- Usar a conversão local existente com LibreOffice ou soffice. Se o modelo faltar, explicar como configurá-lo. Testar com DOCX sintético marcado TESTE se necessário e registrar a limitação. Não exportar modelo de teste como documento comercial.

## 5. Downloads, histórico e pastas

- Manter o botão Baixar todos, download individual de DOCX e PDF e ZIP da versão selecionada, respeitando os formatos já disponíveis. Permitir incluir anexos externos originais selecionados, separados dos documentos próprios. Nova tentativa de download não deve criar outra versão.
- Usar ano/escola/Serviço/documento, sem divisão por verba. Tratar avulsos e CPF sem escola. Evitar colisões, caminhos externos e mistura entre vendas, serviços, clientes ou versões. Não incluir XML ou anexos indevidos no ZIP.
- Bloquear exportação em conflito ou salvamento pendente. Registrar versão, dados usados e resultado. Preservar DOCX em falha de PDF e permitir nova tentativa da mesma versão. Evitar duplicação por duplo clique. Não perder histórico ao editar cadastro da escola.

## 6. Testes de aceitação

1. Criar orçamento manual sem nota, salvar, fechar, reabrir, editar e exportar. Conferir versão anterior e validade.
2. Criar XML fictício nacional com e sem namespace. Testar um cenário com vServ 1500.00, vBC 1200.00 e vLiq 1425.00. A sugestão deve ser R$ 1.500,00. Testar também ausência de vServ, CPF sem escola, texto sem marcador, designação com zero inicial e nome abreviado.
3. Testar reimportação, nota com mesmo número de outro prestador, XML inválido, NF-e recebida por engano, descrição longa multipágina e caracteres especiais.
4. Testar os fluxos no navegador. Gerar DOCX, PDF e ZIP, abrir o ZIP e conferir destino, conteúdo, valores e versões. Inspecionar visualmente as páginas do PDF. Simular indisponibilidade do conversor, clique repetido e conflito entre abas. Garantir que venda, colagem, consulta de cadastros e download conjunto continuam funcionando.
5. Executar a suíte completa, alembic check, python -m pip check e git diff --check. Corrigir regressões. Informar quais testes foram reais, simulados ou não executados. Sem exemplo real de NFS-e, registrar a compatibilidade com o arquivo da empresa como pendente de conferência, sem bloquear o restante.

## 7. Entrega

Atualizar README, roteiro e documentação afetada. Criar docs/RELATORIO_ETAPA_5.md com linha de base, resultados, migrações, caminhos de configuração, modelos verificados, limitações e comandos de reprodução. Informar como iniciar a demonstração no Debian e retomar a mesma base. Não versionar dados privados, modelos comerciais ou saídas. Encerrar antes da etapa 6. Sem certificado, emissão fiscal, integração bancária ou acesso de rede à aplicação.
