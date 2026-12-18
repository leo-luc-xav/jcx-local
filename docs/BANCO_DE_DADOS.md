# Banco de dados • etapa 2

SQLite local, revisão Alembic `0001`. A configuração em `jcx/config.py` lê
`JCX_BANCO` ou usa `privado/jcx.sqlite3` na raiz. Mantenha o arquivo em diretório
privado com permissões restritas. O banco contém dados pessoais em texto claro.

## Relacionamentos

```mermaid
erDiagram
    CLIENTE ||--o{ ESCOLA : municipio
    CLIENTE o|--o| ESCOLA : cec
    CLIENTE o|--o{ DOCUMENTO : destinatario
    ESCOLA o|--o{ DOCUMENTO : atendida
    DOCUMENTO ||--o{ ITEM : contem
    DOCUMENTO ||--o{ EVENTO : registra
    DOCUMENTO ||--o| SNAPSHOT : preserva
    EMPRESA {
        int id PK
        string cnpj UK
    }
    CLIENTE {
        int id PK
        string documento UK
    }
    ESCOLA {
        int id PK
        string designacao UK
        int municipio_id FK
        int cec_id FK,UK
    }
    DOCUMENTO {
        int id PK
        int cliente_id FK
        int escola_id FK
    }
    ITEM {
        int id PK
        int documento_id FK
        int posicao
    }
    EVENTO {
        int id PK
        int documento_id FK
    }
    SNAPSHOT {
        int documento_id PK,FK
    }
```

O emitente é independente. Ao preservar um documento, o serviço recebe o ID da
empresa e copia seus dados para o snapshot. Não há relação dinâmica entre essa
cópia e o cadastro atual. O diagrama representa as relações físicas.

## Dicionário

As tabelas têm chave primária inteira `id`, exceto `snapshot` e a tabela técnica
do Alembic. Identificadores externos são texto. As datas de controle
`criado_em`, `atualizado_em` e `instante` são DateTime em UTC sem sufixo de fuso.
Nenhuma delas representa data de emissão.

O endereço ocupa colunas próprias em cada cadastro para evitar alterações
compartilhadas. Os campos são `logradouro`, `numero`, `complemento`, `bairro`,
`municipio`, `uf`, `cep` e `ibge`. Complemento é opcional. CEP e código IBGE
podem faltar na escola. `municipio` é o nome da localidade do endereço.

| Tabela | Atributos além da chave | Finalidade e restrições |
| --- | --- | --- |
| empresa | razao_social, fantasia, cnpj, ie, im, porte, regime, crt, endereço, telefone, email, serie, configuracoes | CNPJ único. Porte ME e regime Simples Nacional como padrões distintos. Informar CRT explicitamente. JSON reservado vazio até definição de opções permitidas. |
| cliente | nome, fantasia, natureza, papel, documento, ie, endereço, telefone, email, ativo, criado_em, atualizado_em | Documento único inclusive após inativação. PF admite apenas COMUM. PJ admite também MUNICIPIO ou CEC. |
| escola | nome, designacao, cre, endereço, municipio_id, cec_id, ativo, criado_em, atualizado_em | Designação única com sete dígitos ASCII. Ambas as FKs apontam a cliente.id. Município obrigatório, CEC opcional e único. |
| documento | tipo, modalidade, cliente_id, escola_id, escola_manual, adicionais, versao, arquivado, criado_em, atualizado_em | FKs opcionais para cliente.id e escola.id. Um cabeçalho comum para NFE, ORC_VENDA e ORC_SERVICO. Sem numeração fiscal. |
| item | documento_id, posicao, codigo, descricao, ncm, unidade, quantidade, unitario, total | FK obrigatória para documento.id. Posição positiva e única dentro do documento. Código e NCM são texto. Não há catálogo obrigatório. |
| evento | documento_id, instante, tipo, autor, antes, depois | FK obrigatória para documento.id. Autor opcional. Diferenças em JSON. |
| snapshot | documento_id, instante, dados | PK e FK para documento.id, uma cópia JSON por documento preservado. |
| alembic_version | version_num | Chave textual da revisão instalada. Gerenciada pelo Alembic. |

## Integridade e pesquisa

- `jcx.banco.conectar` ativa `foreign_keys` e `recursive_triggers` por conexão,
  inclusive nas migrações. As FKs não apagam registros em cascata. Os serviços
  oferecem inativação e arquivamento. A aplicação deve usar esses serviços para
  observar regras de negócio que não são restrições SQL.
- Os serviços normalizam documentos com máscara convencional ou sem máscara,
  verificam os dois dígitos e rejeitam sequências uniformes. Para CNPJ
  alfanumérico, seguem o [exemplo da Receita Federal](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/perguntas-e-respostas/cnpj/cnpj-alfanumerico.pdf#page=6).
  Isto não verifica existência ou situação cadastral. CEP e IBGE recebem
  respectivamente oito e sete dígitos sem máscara. Ausência opcional usa NULL.
- A natureza e o papel ficam fixos após o cadastro. O serviço valida os papéis
  dos vínculos e a situação ativa para novas seleções. Várias escolas podem
  compartilhar o município. Um CEC vinculado não pode ser reutilizado em outra
  escola, mesmo inativa. O CEC ausente impede a seleção federal.
- Restrições UNIQUE indexam CNPJ do emitente, documento do cliente, designação,
  cec_id e o par (documento_id, posicao). Outros índices cobrem escola.municipio_id,
  documento.cliente_id, documento.escola_id e evento.documento_id. A chave do
  snapshot já indexa o documento.
- A função SQLite `chave` normaliza caixa e acentos para busca parcial. A busca
  inclui inativos para consulta e trata curingas como texto. A pesquisa por
  trecho percorre os cadastros, uma escolha para o volume local esperado.

## Ciclo do rascunho

A modalidade MUNICIPAL usa o cliente do município. CEC usa o conselho. PF
exige pessoa física quando o cliente for informado e limpa a seleção anterior
ao mudar para essa modalidade. Uma escola explicitamente associada à PF não gera
texto automático. A mensagem manual fica em `escola_manual`, separada de
`adicionais`. DIRETA permite selecionar cliente livremente em orçamento avulso.
O endereço de faturamento vem do cliente. A função em `vendas.py` monta a parte
escolar em uma linha, sem presumir mensagens fiscais.

A aplicação pode salvar só os campos alterados. A lista de itens, quando enviada,
representa a ordem completa desejada. Posições começam em 1. Desde a etapa 3.1, o editor envia também a sequência de IDs persistidos, com NULL para linhas novas. Ao reordenar, o serviço desloca temporariamente as posições no mesmo documento para evitar colisões na chave única, reposiciona os IDs validados e remove as linhas excluídas, tudo na mesma transação. Chamadas sem sequência mantêm a atualização por posição. Os totais são sempre recalculados. A duplicação
recebe novo ID e linhas próprias. Para evitar sobrescrita, envie `versao` lida
com o rascunho. Cada alteração real incrementa a versão. Mudança de vínculo
municipal ou federal exige nova seleção antes de aceitar a troca de destinatário.

Dados incompletos podem ficar pendentes, inclusive quantidade, preço e NCM.
Quando presentes, devem ser válidos. Salvar, recuperar, arquivar e preservar
não validam aptidão para emissão ou exportação. `preservar` arquiva e congela
cabeçalho, itens, emitente, cliente, escola e informações adicionais em uma
transação. Consulte `recuperar_snapshot` para reconstruir essa cópia. O arquivo
simples sem snapshot apenas bloqueia a edição do rascunho. A futura finalização
deverá congelar os dados na mesma transação que definir a versão final.

## Valores monetários

A entrada de preço é Decimal finito não negativo. A conversão usa a razão
inteira do decimal e rejeita qualquer resto na divisão em centavos. Quantidade
é inteiro positivo. Preço e subtotal são inteiros de até 2⁶³ − 1 centavos.
O subtotal é o produto exato dos dois campos, ou NULL se faltar um deles.
O banco verifica o produto e o tipo inteiro. A leitura pelo serviço devolve
Decimal com duas casas. Eventos e snapshots mantêm centavos inteiros.
Não há ajuste proporcional nesta etapa.

## Transações, histórico e manutenção

Use uma conexão de `engine.begin()` por unidade de trabalho. O SQLAlchemy emite
BEGIN explícito inclusive para DDL. Os serviços não fazem commit. Propague a
exceção para fora do bloco para desfazer a operação inteira. Os parâmetros
SQL ficam ocultos nos erros do motor. Não registre o conteúdo dos documentos.

HIS-01 registra criação, modalidade, escola, destinatário, valores por posição,
versão das alterações de texto e itens, origem da cópia e arquivamento.
A consulta ordena os eventos pelo ID do documento selecionado e pela sequência
de inserção dos eventos. Campos livres dos documentos não entram nas diferenças.
Use somente um identificador curto como autor. Nunca forneça segredos ou
certificados. Triggers rejeitam UPDATE e DELETE em evento e snapshot. Isso
protege contra edições normais, sem impedir ações administrativas no arquivo.

A revisão `0001` contém o esquema independente dos modelos atuais. Para alterações
futuras, gere uma revisão em base de desenvolvimento com `alembic revision
--autogenerate -m descricao`, revise restrições e triggers manualmente e teste
em base isolada. `alembic check` compara metadados, sem verificar os triggers.
O downgrade inicial remove as tabelas e não deve ser executado em dados de uso.

## Revisão 0005 · Serviços

```mermaid
erDiagram
    documento ||--o| servico : detalha
    nfse o|--o{ servico : origina
    documento ||--o{ lote : agrupa
    documento ||--o{ exportacao : preserva
    lote ||--o{ anexo : inclui
```

- nfse armazena id inteiro, referencia única indexada, resumo JSON e
  importada_em. A referência usa o Id nacional ou um hash do resumo.
  O mesmo identificador com dados divergentes exige conferência.
  A importação guarda os campos extraídos e a descrição original.
- servico usa documento_id como chave primária e estrangeira e nfse_id
  opcional como chave estrangeira. Nome, endereco, descricao e data ISO
  aceitam texto vazio durante a edição. Valor é inteiro positivo em centavos
  ou nulo. Os campos gerais e observações ficam em documento.
- O salvamento é transacional com a versão de documento e HIS-01.
  O evento contém versões e valores, sem texto livre. A exportação congela
  os cadastros, a origem e o conteúdo para DOCX, PDF e TXT. O download
  direto do TXT registra evento sem criar uma exportação.
- A revisão mantém itens existentes. Para serviço antigo sem ficha, o
  editor recupera descrições e soma subtotais completos. A primeira edição
  dos campos específicos cria a ficha separada. Confira o resultado antes
  de exportar. O downgrade removeria as tabelas novas e seus dados.

## Revisão 0006 • Acervo

A revisão acrescenta duas tabelas sem reescrever as projeções JSON em
`nota_local` e `nfse`. Cada uma tem PK inteira `id` e FKs únicas
`venda_id → nota_local.id` e `servico_id → nfse.id`. Um CHECK exige
exatamente uma dessas referências. Cada nota admite zero ou um original e
zero ou uma classificação, independentemente.

```mermaid
erDiagram
    nota_local |o--o| original : venda
    nfse |o--o| original : servico
    nota_local |o--o| classificacao : venda
    nfse |o--o| classificacao : servico
    cliente |o--o{ classificacao : cliente
    escola |o--o{ classificacao : escola
```

- `original` guarda `arquivado_em` e `sha256` único. O nome do arquivo é
  derivado do hash sob JCX_ORIGINAIS. O arquivo precede o commit. Uma
  interrupção pode deixar um órfão que a conferência aponta sem remover.
- `classificacao` guarda FKs opcionais escola_id e cliente_id, modalidade,
  situacao, evidencia e atualizado_em. A revisão manual prevalece sobre sugestões
  por designação e documento. Cancelamento ou substituição exige evidência.
  A classificação local não modifica o XML nem as versões.
- Os índices únicos das referências protegem a importação concorrente.
  NF-e usa chave com dígito válido e NFS-e combina prestador e identificador.
  Sem identidade forte, o hash dos bytes distingue entradas e projeções
  semelhantes exigem revisão. Referências legadas permanecem consultáveis.
- A consulta agrupa centavos declarados por ano, designação, modalidade e tipo
  antes da paginação de 20 linhas. Conta a projeção uma vez, independentemente
  de vínculos, versões e arquivos. Exclui canceladas e substituídas conhecidas.
  Datas antigas sem hora mantêm o dia salvo. A confirmação de venda distinta
  fica em evento com assinatura da conferência e das coincidências.
