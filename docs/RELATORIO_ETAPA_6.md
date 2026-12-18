# Etapa 6 • Histórico, originais e recuperação

## Ponto de partida e isolamento

Branch feature/historico-backup, base 46b4bdb, com alterações da etapa 5 já
no índice. Foram preservadas. A suíte inicial passou com 101 testes.
Os relatórios 4, 4.1 e 5 foram comparados ao código. A sequência efetiva é
0001_inicial, 0002_orcamentos, 0003_lotes, 0004_fornecedor, 0005_servico e
agora 0006_acervo, cabeça única. A 0004 permanece na cadeia. Os modelos de
geração são exclusivamente JCX. As projeções nota_local e nfse não continham
os bytes integrais. A revisão incremental mantém os dados anteriores.

Usei Python 3.13 no ambiente virtual existente, sem novas dependências.
Ensaios em diretórios temporários, sem usar a demonstração 5, bases de uso,
acervo legado ou portas 8043 e 8050. A demonstração nova está em
http://127.0.0.1:8060 com dados separados em privado/demo-etapa6.
Histórico e Configurações retornaram HTTP 200. A inicialização está no README.

## Entregas e resultados executados

1. Primeiro, backup SQLite e restauração de 0005 fictícia em WAL com um
   documento e um evento preservados. Suíte intermediária com 105 testes.
   Repeti pela CLI com base vazia 0005, restaurei em pasta nova e migrei
   apenas a cópia até 0006. Veja o [guia](BACKUP_E_RESTAURACAO.md).
2. Acervo com prévia e confirmação por arquivo, XML opcional por hash,
   identificação forte e revisão de conflitos. Testes com lote misto,
   repetição, associação posterior e comparação exata de bytes.
3. Histórico geral e por escola, filtros, versões, vínculos e linha do tempo.
   NF-10 compara itens sem depender da ordem e preserva repetições. A decisão
   é auditada e perde validade após alteração relevante. A janela padrão
   inclui hoje e os 30 dias anteriores. Testes com duas escolas do mesmo
   município, CEC, pessoa física sem escola, múltiplos orçamentos e virada
   de ano em Brasília. Valores conferidos em centavos, 246664 e 199895 em
   vendas e 150000 em serviço. Após exclusão da primeira venda por situação,
   restaram 199895 em vendas.
4. Suíte intermediária com 112 testes. Resultado final de **113 aprovados,
   zero falhas**. Migração limpa, alembic check, pip check e git diff --check
   passaram. A execução avulsa do teste de virada travou sob restrição do
   ambiente. O mesmo teste passou na execução completa com HTTP local.
   Starlette emitiu aviso de depreciação do cliente de testes com httpx.
5. Chromium e LibreOffice com dados fictícios. Testei geração, busca,
   eventos, alerta e backup. Capturas temporárias fora do Git em
   /tmp/jcx6-provas-a535t2cv (busca.png, eventos.png, alerta.png e backup.png).
   Com a origem sintética indisponível, abri a aplicação restaurada e
   comparei 14 downloads, incluindo DOCX, PDF, CSV, TXT, XML, anexo e
   conteúdo dos ZIPs. Nenhuma diferença nos conteúdos.

### Contagens do ensaio completo

| Tabela | Cópia | Restaurada |
|---|---:|---:|
| alembic_version | 1 | 1 |
| cliente | 1 | 1 |
| empresa | 0 | 0 |
| escola | 1 | 1 |
| documento | 7 | 7 |
| evento | 56 | 56 |
| item | 14 | 14 |
| snapshot | 0 | 0 |
| nota_local | 2 | 2 |
| exportacao | 3 | 3 |
| vinculo | 1 | 1 |
| lote | 3 | 3 |
| anexo | 1 | 1 |
| nfse | 1 | 1 |
| servico | 3 | 3 |
| original | 1 | 1 |
| classificacao | 0 | 0 |

## Reprodução na raiz do projeto

```sh
source .venv/bin/activate
raiz=$(mktemp -d)
export JCX_BANCO="$raiz/suite.db" JCX_EXPORTACOES="$raiz/exports"
export JCX_ORIGINAIS="$raiz/xml" JCX_BACKUPS="$raiz/backups"
alembic upgrade head
alembic check
python -m pip check
python -m unittest discover -v
PLAYWRIGHT_BROWSERS_PATH=/tmp/jcx-pw python -m scripts.validar_lotes
git diff --check
```

O comando de navegador pressupõe Chromium instalado no caminho indicado,
porta 18979 livre, modelos JCX e LibreOffice Writer disponíveis.

## Simulações e limites

Falhas induzidas de escrita, permissão, interrupção, alteração concorrente,
pacotes adulterados ou incompletos, destino ocupado e retomada da rotina
diária. Consultas de cadastro foram simuladas ou desligadas nos testes.
Não houve esgotamento físico de disco, queda real de energia, ensaio em
base de produção nem verificação de disponibilidade dos provedores externos.

A paginação ocorre em memória. Falta medir acervos grandes. Proteja as
cópias, confira órfãos e faça ensaios periódicos em outro dispositivo.
A rotina diária depende do servidor e começa desativada. Notas antigas
sem original exigem o arquivo fornecido pelo usuário. A comparação de
NFS-e com exemplo real anonimizado segue pendente. Totais são declarados
nos XMLs e a situação é local. Nenhuma integração fiscal, etapa 7, emissão,
commit ou push.
