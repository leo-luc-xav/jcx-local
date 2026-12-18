# Etapa 5 · Orçamentos de serviço JCX

## Resultado

A demonstração está em [Orçamentos](http://127.0.0.1:8050/?area=orcamentos).
A instância anterior na porta 8043 permaneceu intacta. Para iniciar novamente
após encerrar o servidor, execute na raiz do projeto no Debian

```sh
source .venv/bin/activate
umask 077
export JCX_BANCO="$PWD/privado/demo-etapa5/jcx.sqlite3"
export JCX_EXPORTACOES="$PWD/privado/demo-etapa5/exportacoes"
unset JCX_OFFLINE
alembic upgrade head
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8050 --no-access-log --no-proxy-headers
```

O banco da demonstração é persistente e separado. O comando acima habilita
consultas de CNPJ e CEP. Os testes da etapa 5 usaram o modo offline.

## Diagnóstico e decisões

O Git inicial mostrava somente o prompt da etapa 5 fora do controle de versão.
A revisão 0004 tinha 95 testes aprovados. O editor de serviço usava a grade de
produtos. A venda já tinha exportação exclusiva JCX, CSV, versões, anexos,
auditoria, conversão recuperável e ZIP. A implementação reutiliza esses
mecanismos e mantém o CSV das vendas.

Comparei extrair_dados_servico nos trechos de referência e em
`../leitor-xml/app.py`, sem importar o aplicativo. A rotina antiga tomava
vBC como preço e dhEmi da DPS como data. A implementação usa
`NFSe/infNFSe/DPS/infDPS/valores/vServPrest/vServ` para a sugestão, conforme
a [NT 009 v1.02, página 21](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica/rtc/nt-009-se-cgnfse-v1-02.pdf#page=21)
do [portal nacional](https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica).
Na ausência de valor utilizável, exige revisão manual. Datas, base, líquido,
descontos e retenções são informativos. Não há cálculo de tributos.

O leitor em jcx/nfse.py limita o XML a 4 MiB e rejeita DTD e entidades.
A prévia não grava. A confirmação reutiliza uma origem já importada e cria
um rascunho independente. O texto integral de xDescServ inicia a edição.
Uma designação única permite procurar escola ativa sem dividir o nome em
pontos. O sistema não cria cadastros ao importar. Em jcx/servicos.py ficam
a ficha, o vínculo, o salvamento, a revisão e o TXT. A migração 0005 acrescenta
nfse e servico conforme [BANCO_DE_DADOS.md](BANCO_DE_DADOS.md).

Foram inspecionados os três originais da pasta template-servico. Apenas
`../leitor-xml/template-servico/JCX.docx` é usado. A variável
`JCX_TEMPLATE_SERVICO` aceita o caminho completo do arquivo. O SHA-256
do modelo permaneceu igual após os testes. A cópia preenchida conserva
cabeçalho, marca e estilo, remove a assinatura da despedida e apresenta
validade de 15 dias. O valor segue o orçamento editado e a data é local
de São Paulo. A pasta gerenciada segue ano/unidade/Serviço/Orcamento-ID/versão.
O TXT é baixado separadamente na conferência ou pela versão preservada.
O ZIP reúne os formatos gerados e os anexos explicitamente escolhidos.

## Validação reproduzível

Utilize uma sessão separada da demonstração. O teste opcional de navegador
requer Playwright, Chromium, LibreOffice Writer, poppler-utils e porta 18979
livre. Ajuste o caminho do Chromium se necessário.

```sh
source .venv/bin/activate
export JCX_BANCO="$(mktemp -d)/suite.db"
export JCX_EXPORTACOES="$(mktemp -d)"
alembic upgrade head
alembic check
python -m pip check
python -m unittest discover -v
PLAYWRIGHT_BROWSERS_PATH=/tmp/jcx-pw python -m scripts.validar_lotes
git diff --check
```

- Suíte final com 101 aprovações e zero falhas. Alembic, dependências e
  verificação do diff passaram. Há aviso de descontinuação no TestClient.
- Dados sintéticos com e sem namespace, CPF sem escola, descrição sem
  marcador ou ambígua, zeros iniciais, reenvio, identidade divergente,
  prestadores diferentes, XML inválido, DPS, NF-e e DTD. A sugestão foi
  R$ 1.500,00 com base R$ 1.200,00 e líquido R$ 1.425,00. Ausência e
  fração de centavo não produziram sugestão.
- Migração real de um banco temporário 0004 com serviço anterior e
  inicialização limpa. Os testes HTTP também cobriram reabertura, duplicação,
  alteração de escola e TXT histórico. A falha e recuperação do conversor
  foram simuladas com DOCX sintético. Consultas de cadastro externas foram
  simuladas na suíte.
- Chromium com servidor local isolado, preenchimento manual, recarga,
  conflito entre abas, clique repetido, XML, seleção no acervo, edição e
  exportação. Dois DOCX e dois PDFs reais de serviço, dois ZIPs abertos
  e conferidos e comparação byte a byte dos downloads e TXT histórico.
  O teste de vendas também verificou colagem, CSV, DOCX, PDF, ZIP e anexos.
- Inspeção visual de todas as quatro páginas de serviço. O caso manual
  de R$ 1.550,00 ocupou uma página. A descrição de 90 linhas ocupou três,
  com identificação JCX em todas e valor de R$ 1.500,00 na última.
  O script imprime o diretório temporário das provas. Na última execução
  foi `/tmp/jcx5-prova-98e5v0j7`. O servidor da demonstração respondeu HTTP 200.

## Limites

Pendente a comparação com uma NFS-e real anonimizada da empresa. A leitura
é restrita ao padrão nacional com DPS interna, sem validação de assinatura,
autorização ou leiautes municipais distintos. Não houve emissão, uso de
certificado, transmissão, publicação, commit ou push. A etapa 6 não foi iniciada.
