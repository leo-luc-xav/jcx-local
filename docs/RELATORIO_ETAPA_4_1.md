# JCX Local · Etapa 4.1 corrigida

## Documentos e emitentes

Novos orçamentos usam exclusivamente JCX.docx e os preços aprovados.
A conferência permite baixar o CSV sem executar o LibreOffice. O histórico
também permite baixar o CSV de cada versão JCX usando os dados congelados.
O formato é UTF-8 com BOM, delimitador ponto e vírgula, uma linha por item
e valores monetários com duas casas decimais. Campos textuais que podem ser
interpretados como fórmulas recebem apóstrofo inicial. O CSV é separado do ZIP.

## Compatibilidade

A migração 0003 continua válida. A correção não exige migração adicional.
A consulta utiliza os identificadores gravados no lote histórico. Os arquivos
existentes permanecem disponíveis individualmente e no ZIP. É possível
repetir a conversão de um DOCX antigo preservado. Se o DOCX nunca foi criado
e seu modelo foi descontinuado, a interface oferece os arquivos disponíveis
e não tenta reconstruí-lo. O serviço rejeita novos lotes com esses modelos.

## Regressão

95 testes passaram, incluindo validação de códigos, acentuação, aspas,
fórmulas, subtotal, ordem, conflito de edição e recuperação histórica.
O Chromium confirmou que o CSV direto e o histórico são idênticos para
a mesma proposta com nove itens. DOCX, PDF e ZIP foram gerados e baixados.
A importação no Excel não foi testada. Alembic, pip e git diff --check passaram.

## Reprodução

Na raiz do projeto, use o ambiente virtual, LibreOffice Writer e os três
modelos privados. Os scripts opcionais de validação usam também pdftotext
do poppler-utils e Playwright com Chromium instalado. Ajuste o caminho do
Chromium para o ambiente local. O servidor temporário usa a porta 18979.

```sh
source .venv/bin/activate
export JCX_BANCO="$(mktemp -d)/suite.db"
export JCX_EXPORTACOES="$(mktemp -d)"
alembic upgrade head
alembic check
python -m pip check
python -m unittest discover -v
python -m scripts.validar_modelos
PLAYWRIGHT_BROWSERS_PATH=/tmp/jcx-pw python -m scripts.validar_lotes
git diff --check
```

O primeiro script imprime a pasta temporária para revisão das páginas.
O segundo encerra seu próprio servidor e limpa a base de teste. Para iniciar a aplicação manualmente, siga o README.

## Limites

- Use um processo local e mantenha a página aberta durante a geração.
- A validação dos anexos verifica nome, tamanho e sinais de formato, sem
  executar conteúdo. Cada anexo aceita até 4 MiB e cada ZIP aceita até dez
  anexos selecionados. Não há verificação antivírus.
- O escopo continua restrito aos orçamentos de venda.
