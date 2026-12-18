# JCX local • etapa 6

Interface local para notas fiscais em rascunho, orçamentos de venda e serviço,
cadastros, conferência e exportação de orçamentos JCX em DOCX e PDF. A prévia imprimível não tem validade fiscal.
O leitor da etapa 1 continua independente do banco e da interface.

## Histórico e preservação

Abra [Histórico](http://127.0.0.1:8060/historico) ou use a ficha da escola.
Selecione até 30 XMLs locais de até 4 MiB cada. Confira a prévia, marque a
preservação se quiser guardar os bytes originais e confirme. Cada arquivo
é independente. Revise conflitos e vínculos pendentes. Uma nota importada
pode ter apenas dados extraídos. Para completar o acervo, selecione o XML
compatível na linha correspondente. Importar em lote não cria orçamentos.

Consulte eventos e versões pelo documento. Os totais mostram valores declarados
nas notas importadas, sem consulta fiscal. A conferência compara vendas recentes
do mesmo cliente e escola por descrição, quantidade e preço, inclusive repetições.
O padrão é de 30 dias anteriores até hoje em Brasília. Ajuste
`JCX_DIAS_SEMELHANTES` entre 1 e 3650 e reinicie. Confirme uma venda distinta
após conferir o aviso. Alterar os dados pode exigir nova confirmação.

Em [Configurações](http://127.0.0.1:8060/configuracoes), confira os arquivos,
faça uma cópia manual ou ative a rotina diária. Consulte o
[relatório da etapa 6](docs/RELATORIO_ETAPA_6.md) para reproduzir os testes.

## Iniciar ou retomar a demonstração da etapa 6

No Debian com Python 3.11 ou superior e LibreOffice Writer, use o ambiente
virtual do projeto. Para instalação limpa, execute `python3 -m venv .venv`
e `.venv/bin/python -m pip install -r requirements.txt`. Instale o conversor
com `sudo apt install libreoffice-writer fonts-liberation2` se necessário.

Na raiz do projeto, com a porta 8060 livre, execute os comandos abaixo.
Reutilize estes caminhos após reiniciar o computador.

```sh
source .venv/bin/activate
umask 077
export JCX_BANCO="$PWD/privado/demo-etapa6/jcx.sqlite3"
export JCX_EXPORTACOES="$PWD/privado/demo-etapa6/exportacoes"
export JCX_ORIGINAIS="$PWD/privado/demo-etapa6/originais"
export JCX_BACKUPS="$HOME/Backups/JCX-etapa6"
unset JCX_OFFLINE
alembic upgrade head
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8060 --no-access-log --no-proxy-headers
```

Acesse [Orçamentos](http://127.0.0.1:8060/?area=orcamentos). Ctrl+C encerra
o servidor. Use dados fictícios. Esta base é separada da instalação anterior.
Antes de migrar outra instalação, siga o [guia de backup e restauração](docs/BACKUP_E_RESTAURACAO.md). A demonstração
permite consultas de CNPJ e CEP. A pesquisa local continua disponível.

## Orçamento de serviço

1. Crie em branco ou escolha **Abrir XML de NFS-e** ou **Escolher NFS-e do sistema**.
   Confira a prévia antes de importar. Apenas o padrão nacional com DPS interna
   é reconhecido. Para outros leiautes use a entrada manual.
2. Confira o tomador e o local do serviço. Selecione escola ou cliente ou
   informe nome e endereço avulsos. Use o valor aprovado. A sugestão vem de
   vServ. Base de cálculo e líquido são apenas referências. Sem sugestão,
   preencha o valor. A data do orçamento deve estar entre a criação e hoje.
3. Edite descrição e observações e aguarde **Salvo**. Em **Revisar e exportar**,
   confirme a proposta e escolha **Baixar TXT** ou **Gerar DOCX e PDF**.
   O TXT em UTF-8 contém cliente, endereço, escola, descrição, valor, observações
   e referências da nota, quando disponíveis. Guarde-o em local privado.
4. Em **Versões**, recupere o TXT ou documentos da versão escolhida. O ZIP
   inclui DOCX e/ou PDF e os anexos marcados. O TXT é um download separado.

O modelo exclusivo é `../leitor-xml/template-servico/JCX.docx`. Configure
`JCX_TEMPLATE_SERVICO` com o caminho do DOCX original se necessário.
A conferência verifica a presença do modelo mesmo para o TXT direto.
Não há emissão ou transmissão fiscal. Consulte o
[relatório da etapa 5](docs/RELATORIO_ETAPA_5.md).

## Orçamentos de venda • etapa 4.1

1. Abra **Orçamentos** e escolha **Criar do zero**, **Excel ou CSV**,
   **Colar células**, **Abrir XML de NF-e** ou **Escolher nota do sistema**.
   Cada XML importado entra no acervo local como leitura individual. Confira
   a origem, os avisos, as fichas sugeridas e os itens antes de criar a cópia.
   A leitura não atesta autorização. Preserve o arquivo original.
2. Revise os itens e os vínculos. Nome e endereço escolares têm prioridade.
   Para cliente sem escola, escolha **Direta**. Sem cadastro, preencha os
   dados avulsos na revisão e clique em **Conferir dados avulsos**. Esses
   campos pertencem à versão gerada. Não criam uma ficha. NCM é opcional
   no orçamento e exigido na conferência da venda.
3. Aguarde **Salvo** e clique em **Revisar e exportar**. Confira endereço,
   lista, preços, avisos e total. Marque a confirmação e clique em
   **Gerar DOCX e PDF** ou **Baixar CSV**. A criação usa a data local do orçamento e validade
   de 15 dias. Cada download é de uma versão específica.
4. Acesse **Versões** para baixar de novo. Se o LibreOffice falhar, o DOCX
   continua disponível. Use **Repetir somente as falhas** para o mesmo DOCX. Não
   edite os arquivos gerenciados na pasta de exportação. Edite uma cópia.
5. **Criar rascunho de venda** exige revisão fiscal posterior. O vínculo
   existente é mostrado para evitar nova criação. Não há transmissão.

O modelo padrão é `../leitor-xml/template-venda/JCX.docx`. Configure
`JCX_TEMPLATE_VENDA` apenas com o modelo próprio de confiança. O cabeçalho
impresso vem do modelo. A pasta padrão é `privado/exportacoes/`. Ao reiniciar
mantenha tanto `JCX_BANCO` quanto `JCX_EXPORTACOES`. Guarde cópias de ambos.
O servidor usa um único processo local. Antes de atualizar uma instalação
existente, preserve cópias do banco e das exportações, pare o servidor e use
`alembic upgrade head` com os caminhos dessa instalação. A migração 0003
associa versões anteriores ao modelo original JCX, sem regravar documentos.

### Documentos e pacotes

O único modelo usado nas novas propostas é JCX.docx. Em **Revisar e exportar**,
confirme os dados e clique em **Baixar CSV** para obter a planilha diretamente,
sem gerar DOCX ou PDF. Em **Versões**, o mesmo botão exporta a cópia histórica
da JCX, mesmo após alterações no rascunho.

O CSV usa UTF-8 com BOM, ponto e vírgula, data DD/MM/AAAA e valores em reais
com vírgula decimal. Cada linha repete os dados do orçamento e traz um produto
na ordem original. Para calcular o total, some a coluna **Subtotal**.
Ao importar no Excel, defina **Código** como texto para preservar zeros iniciais.

As versões históricas continuam disponíveis no lote de origem. Se houver
um DOCX histórico sem PDF, a conversão pode ser repetida a partir daquele
arquivo. Modelos descontinuados não permitem criar novos DOCX.

Em **Versões**, baixe cada formato ou escolha **Baixar todos (ZIP)**.
O padrão inclui ambos os formatos. Também é possível escolher somente PDF
ou somente DOCX. Em lote incompleto, use **Baixar disponíveis** ou repita
as falhas. Mantenha a página aberta durante a geração. Se fechar, reabra
o orçamento e retome em **Versões**.

Em **Anexos externos**, anexe originais PDF ou DOCX de até 4 MiB cada.
Os bytes ficam no banco local. Marque os desejados antes de baixar o ZIP
(até dez por pacote). Trate os arquivos recebidos como conteúdo de terceiros.
Veja o [relatório da etapa 4.1](docs/RELATORIO_ETAPA_4_1.md).

## Novidades da etapa 3.1

- **01, 02, 04 e 12** · Clientes começam em PJ. A ficha separa identificação, endereço e contato. Após cerca de 400 ms, um CNPJ válido de novo cliente é procurado localmente, inclusive entre os inativos. Se não existir e for numérico, somente o CNPJ vai à [Minha Receita](https://docs.minhareceita.org/como-usar/). CPF nunca é consultado externamente. CNPJ alfanumérico continua com preenchimento manual. Digitar um CEP completo envia apenas os oito dígitos ao [ViaCEP](https://viacep.com.br/). Confira a fonte ao lado de cada valor. Diferenças exigem aceite. Nenhuma sugestão salva a ficha automaticamente.
- **03** · No CEC salvo, use **Cadastrar escola vinculada**. Revise nome e endereço, digite a designação e escolha o município responsável. Cancelar mantém o cliente. Se houver vínculo, use **Abrir escola**.
- **05 e 06** · Pesquise pelo nome ou identificador. Use ↑, ↓ e Enter para selecionar, Escape ou Tab para sair sem trocar e × para limpar. Use **+ Cliente** e **+ Escola** sem sair do editor. O cadastro rápido de escola permite criar o CEC ou o município no mesmo fluxo. Salvar um cadastro é independente de salvar o documento.
- **07, 08 e 13** · Listagens mostram escola, destinatário, valor e horário de Brasília. Um traço indica valor ainda indisponível. **Todas** inclui notas não arquivadas. Por enquanto só existem rascunhos. Autorizadas e Canceladas ficam desativadas e não aparecem em orçamentos.
- **09 a 11** · A descrição cresce com o texto. Mova um produto pela alça, pelos botões ou por Alt + ↑/↓ com a alça em foco. Escape cancela o arraste. A ordem é salva junto com as edições. Reordenar invalida a prévia e impede desfazer um ajuste anterior. Use **Ajustar ao valor total** junto ao total fixo.

Consultas automáticas vêm ligadas. Desmarque **Consultas automáticas** antes de digitar para usar apenas os botões de consulta. A preferência é local ao navegador. Para impedir inclusive consultas manuais aos provedores, defina `export JCX_OFFLINE=1` antes de iniciar o servidor. Para voltar ao padrão use `unset JCX_OFFLINE` e reinicie. Não há consulta externa ao abrir uma página. A aplicação e os cadastros manuais funcionam sem internet.

Veja o [relatório da etapa 3.1](docs/RELATORIO_ETAPA_3_1.md) para reabrir a base desta demonstração, conferir os ensaios e localizar capturas.

## Usar a interface

1. Em **Cadastros**, preencha a empresa e cadastre os clientes. Escolha natureza
   jurídica e o papel Município ou CEC antes de vinculá-los a uma escola.
2. Em **Notas fiscais**, inicie uma venda e selecione a escola. A modalidade
   determina o destinatário. Para CPF, escolha a pessoa e informe a escola
   manualmente se necessário. Em **Orçamentos**, há também a modalidade Direta.
3. Adicione linhas com Tab entre os campos ou importe uma planilha de produtos.
   Confira a amostra, o cabeçalho e o mapeamento antes de confirmar. A colagem
   tabulada aceita Ctrl+V. Corrija linhas inválidas na origem antes de reaplicar.
4. Aguarde **Salvo**. Em falha, mantenha a aba aberta e tente **Salvar agora**.
   Em conflito, copie as mudanças locais que deseja conservar antes de recarregar.
   Após reiniciar o servidor, recarregue as abas para renovar o token.
5. Em uma venda, simule o ajuste de preços, revise e confirme se aplicável.
   Em **Conferir e visualizar**, siga os links para pendências ou abra a prévia.
   Use **Imprimir prévia** para verificar novamente a versão antes da impressão.

Consulte as [decisões e os limites da etapa 3](docs/RELATORIO_ETAPA_3.md).

## Ambiente e testes

SQLAlchemy Core e Alembic gerenciam o SQLite. FastAPI e Uvicorn servem as páginas
Jinja2. O defusedxml bloqueia DTD e entidades na leitura de XLSX. HTTPX atende aos
testes das rotas. CSS e JavaScript são locais.

```sh
source .venv/bin/activate
python -m pip check
export JCX_BANCO="$(mktemp -d)/teste.sqlite3"
alembic upgrade head
alembic current
alembic check
python -m unittest discover -v
git diff --check
```

Os testes criam bases próprias, mesmo com a variável configurada.
Faça backup antes de migrar uma base existente.

## Exemplo dos serviços

Com o ambiente ativo, execute o exemplo abaixo na raiz. Ele usa dados fictícios em
uma pasta temporária. A saída esperada é `0.30` e `valores`.

```sh
python - <<'PYTHON'
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from jcx.banco import conectar, migrar
from jcx.cadastros import salvar_cliente, salvar_escola, buscar_escolas
from jcx import rascunhos as r

with TemporaryDirectory() as pasta:
    engine = conectar(Path(pasta) / "exemplo.sqlite")
    migrar(engine)
    endereco = dict(logradouro="Rua Fiscal", numero="01", bairro="Centro",
                    municipio="Exemplo", uf="RJ", cep="00000001", ibge="0000001")
    with engine.begin() as db:
        municipio = salvar_cliente(db, nome="Prefeitura Exemplo", natureza="PJ",
                                   papel="MUNICIPIO", documento="00000001000136", **endereco)
        escola = salvar_escola(db, nome="Colégio Exemplo", designacao="0000001",
                               municipio_id=municipio, **dict(endereco, logradouro="Rua Escolar"))
        assert buscar_escolas(db, "colegio")[0]["id"] == escola
        nota = r.criar(db, escola_id=escola)
        versao = r.carregar(db, nota)["versao"]
        r.salvar(db, nota, versao=versao, autor="local",
                 itens=[dict(descricao="Papel", quantidade=3, unitario=Decimal("0.10"))])
    with engine.connect() as db:
        print(r.carregar(db, nota)["itens"][0]["total"])
        print(r.historico(db, nota)[-1]["tipo"])
    engine.dispose()
PYTHON
```

Use `engine.begin()` por operação ou grupo atômico. Trate exceções **fora** do
bloco para garantir rollback. Dados inválidos ou ausentes geram `ValueError`.
Violações de unicidade e de referências geram `sqlalchemy.exc.IntegrityError`.
Em caso de conflito de versão ou banco ocupado, recarregue antes de decidir
sobre uma nova tentativa. Evite registrar os dados da operação.

- `salvar_empresa(db, razao_social=..., cnpj=..., crt=..., **endereco)` cria o emitente.
  Os serviços de cadastro retornam o ID. Para editar, informe o ID como segundo
  argumento e apenas os campos alterados. Exemplo de inativação em uma transação
  é `salvar_cliente(db, municipio, ativo=False)`.
- `r.salvar(db, nota, modalidade="CEC")` exige o vínculo com o CEC da escola.
  Use `modalidade="PF", cliente_id=cpf_id` para pessoa física. Para orçamentos
  avulsos, use `r.criar(db, "ORC_VENDA", modalidade="DIRETA", cliente_id=cliente)`
  ou `ORC_SERVICO`. Omitir itens preserva a lista, passar `itens=[]` limpa as linhas.
- `r.duplicar(db, nota)` cria uma cópia independente. `r.arquivar(db, nota)`
  bloqueia edições. `r.preservar(db, nota, empresa_id)` arquiva com cópia histórica
  local. Nenhuma dessas operações gera número fiscal.

Consulte a [modelagem](docs/BANCO_DE_DADOS.md) e o [relatório da etapa 2](docs/RELATORIO_ETAPA_2.md).

## Leitor de NF-e • etapa 1

Leitor de NF-e de venda para conferência no terminal. Usa somente a biblioteca
padrão do Python 3.10 ou posterior. No Debian, se necessário, instale com
`sudo apt install python3`. Execute na raiz do projeto.

```sh
python3 --version
python3 -m unittest discover -v
python3 -m leitor_nfe amostras/teste-87.xml
python3 -m leitor_nfe amostras/teste-88.xml
```

Para outro arquivo, substitua o último argumento pelo caminho do XML.
A prévia exibe dados pessoais no terminal. Mantenha arquivos privados e
saídas fora do Git. Erros de leitura ou conteúdo inválido encerram o comando
com código 2. Avisos permitem conferir os dados extraídos.

Para uso em Python, importe `ler_nfe` de `leitor_nfe` e passe um caminho ou
arquivo binário aberto. O retorno é uma `Nota` imutável com `itens`, `avisos`
e o conteúdo de `infCpl` em `texto_complementar`. A função pode lançar
`OSError` ou `ValueError`. O XML original permanece intacto.

### Verificação local da etapa 1

Com Python 3.13.5, os 12 testes passaram e as duas prévias exibiram os
resultados abaixo.

| Amostra | Designação | Itens | Unidades | Total |
| --- | --- | ---: | ---: | ---: |
| 87 | 0000087 | 9 | 73 | R$ 2.466,64 |
| 88 | 0000088 | 1 | 1 | R$ 1.998,95 |

Na 87, o primeiro item tem código 0000000000001, NCM 01234567 e
3 UN × R$ 250,28 = R$ 750,84. Na 88, MUNICIPIO FICTICIO tem endereço
fiscal Rua Fiscal e a escola fica em Rua Escolar, 88.

### Alcance da leitura

- Aceita NFe e nfeProc sem namespace ou com o namespace padrão da NF-e.
  Rejeita DTD e entidades externas. Testes com dados fictícios, incluindo
  um terceiro cenário com CPF, abreviações e preços diferentes.
- A escola depende do marcador PCRJ/E/CRE com sete algarismos entre
  parênteses. A separação procura ponto seguido de logradouro conhecido
  e interrompe a leitura na mensagem de ME ou EPP das amostras. Outros
  formatos podem exigir conferência no texto complementar original.
- Quantidades inteiras positivas de até 12 dígitos. Valores em Decimal
  com ponto no XML, até 15 dígitos inteiros e 10 decimais. Frações de
  centavo aparecem com aviso e precisão original.
- A conferência simples compara os subtotais com vNF. Quando detecta
  desconto, frete, seguro, outras despesas, IPI ou ST nos campos lidos,
  sinaliza a limitação e preserva o total declarado. Outros componentes
  podem explicar divergências.
- Não valida esquema, assinatura, chave, autorização ou regras fiscais.
  Não determina pagamento, fonte de verba ou situação fiscal.
