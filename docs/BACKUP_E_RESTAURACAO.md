# Cópia e recuperação local

## Antes de atualizar

Pare as edições e confira os caminhos de JCX_BANCO, JCX_EXPORTACOES,
JCX_ORIGINAIS e dos modelos no terminal da instalação. Use o ambiente
virtual na raiz do projeto. Escolha JCX_BACKUPS fora do projeto e das árvores
de dados, em disco protegido com espaço para cópia, ZIP e extração. O padrão
é ~/Backups/JCX. O diretório deve ter modo 0700 e suportar links físicos.

```sh
source .venv/bin/activate
umask 077
python -m jcx.backup conferir
python -m jcx.backup criar
```

Guarde o caminho impresso. A tela Configurações oferece a mesma cópia e
conferência. Verifique as pendências. Arquivos referenciados ausentes ou
alterados impedem a cópia. Recupere a versão exata de uma fonte confiável e
confira novamente. Trate órfãos separadamente, sem apagar ou associar por
semelhança. Uma projeção antiga sem original não permite reconstruir o XML.

A rotina opcional verifica ao abrir e a cada hora se falta a cópia do dia
em Brasília. Se o inventário não mudou e o último pacote existe, evita
repetição. Sem servidor, retoma na próxima abertura. A configuração e o
último resultado ficam ao lado do banco em arquivo de estado local. Reative
a rotina após a troca. Não há expurgo automático. Se faltar espaço ou
permissão, corrija o destino e repita manualmente.

A API SQLite inclui transações confirmadas em WAL. O bloqueio por base evita
duas capturas concorrentes. Alterações detectadas durante a captura exigem
nova tentativa. O ZIP privado só é publicado depois da extração de prova.
O manifesto v1 contém revisão, data, contagens, caminhos relativos, tamanhos
e SHA-256. Abrange banco, anexos persistidos no banco, exportações de todas
as versões, originais arquivados e modelos JCX disponíveis. Seleções
temporárias, órfãos, ambiente, configuração de execução e programas ficam
fora. Mantenha Python, dependências e LibreOffice disponíveis separadamente.
Use somente pacotes de procedência confiável. SHA-256 detecta alterações
acidentais, sem autenticar a origem ou criptografar dados. Mantenha outra
cópia em dispositivo distinto protegido e ensaie restaurações periódicas.

## Ensaio reproduzível em terminal separado

Este exemplo cria uma base fictícia 0005. Para restaurar uma cópia já
existente pule a criação e forneça o caminho exato do ZIP e um diretório
inexistente com pai existente. Nunca escolha a instalação ativa.

```sh
set -e
source .venv/bin/activate
umask 077
d=$(mktemp -d)
export JCX_BANCO="$d/ativo/jcx.sqlite3" JCX_ORIGINAIS="$d/ativo/originais"
export JCX_EXPORTACOES="$d/ativo/exportacoes" JCX_BACKUPS="$d/backups"
alembic upgrade 0005
python -m jcx.backup conferir
python -m jcx.backup criar
python -m jcx.backup restaurar "$d"/backups/*.zip "$d/recuperado"
```

A restauração valida caminhos, entradas, tamanhos, hashes, revisão, contagens,
integridade SQLite e chaves estrangeiras antes de publicar a pasta nova.
Limites de 8 GiB descompactados e manifesto de 16 MiB. Confira as contagens
antes de migrar a cópia. Para abrir isoladamente com a porta 8061 livre use

```sh
p="$d/recuperado"
export JCX_BANCO="$p/jcx.sqlite3" JCX_ORIGINAIS="$p/originais"
export JCX_EXPORTACOES="$p/exportacoes" JCX_BACKUPS="$d/novas-copias"
export JCX_TEMPLATE_VENDA="$p/modelos/venda.docx"
export JCX_TEMPLATE_SERVICO="$p/modelos/servico.docx"
export JCX_OFFLINE=1
alembic upgrade head
alembic check
python -m jcx.backup conferir
uvicorn jcx.web:criar_app --factory --host 127.0.0.1 --port 8061 --no-access-log --no-proxy-headers
```

Em http://127.0.0.1:8061/historico compare clientes, versões, anexos e
downloads com os esperados. Uma base vazia serve apenas para validar a
migração. O ensaio com conteúdo está no relatório. Se faltarem modelos,
reponha os DOCX próprios antes de gerar novos arquivos.

## Troca e retorno

Não use /tmp para operação durável. Restaure novamente em diretório privado
permanente. Pare o servidor, preserve a instalação anterior e suas variáveis,
confira se não houve novas escritas desde a captura e aponte todos os caminhos
para a nova árvore. Migre somente essa cópia, revise a opção offline, escolha
destino permanente de backup e reinicie. Para voltar, pare o servidor, guarde
as novas alterações separadamente e retome a versão anterior do programa
com seus caminhos originais. Escritas feitas após a troca não são mescladas.
