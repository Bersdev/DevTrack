# Alterações

## 2026-12-03 (substituir o Notion: exportar, resumo do Início e calendário)

### Adicionado (só API)

- **Exportar** (`GET /export`, R12): baixa um JSON com tudo o que é da conta (perfil e todas as tabelas com dono, inclusive as de ligação), para backup. Nunca inclui senha, sessões, tokens de redefinição nem o controle de limite de requisições.
- **Resumo do Início** (`GET /planning/overview`, R1): metas ativas; o plano de hoje (cronograma e minutos registrados); a semana (horas × metas e checklist); os atrasados (tarefas, fases, itens de pipeline, posts não publicados e semanas de curso pendentes com data passada); e o progresso geral (fases e semanas do curso concluídas).
- **Calendário** (`GET /planning/calendar?start=&end=`): fases, itens de pipeline, posts, tarefas e semanas de curso do período (até um ano).

- **Importar do Notion, pacote completo:** além de páginas, cursos e checklist, o pacote aceita `phases`, `pipeline`, `hour_targets`, `projects`, `posts`, `jobs` e `goals`, e os campos novos de curso (papel, custo, idioma, horas, por que assistir, fase). As ligações vêm por chave (`phase_key`) ou por nome (`project`), nunca por id. Fases, itens, metas de horas, posts e vagas usam `source_key`; projetos, metas e cursos, que não têm chave, são reconhecidos pelo nome (sem diferenciar maiúsculas). Valem as mesmas regras do app: um item ativo por pipeline, Estudo livre sem datas. A tela de importação mostra e conta os tipos novos.

### Telas novas e alteradas

- **Plano** (`/plano`, em "Mais"): fases com período, objetivo, entrega e "pronto quando"; quadro dos cinco pipelines (ativo no topo, ativar e concluir com um clique, arquivar); metas de horas com a comparação da semana.
- **Posts** (`/posts`): quadro por status (planejado, rascunho, publicado). **Vagas** (`/vagas`): tabela com busca sem acentos, filtro por status e prioridade e ordenação por prioridade, empresa ou data do status.
- **Calendário** (`/calendario`): mês de segunda a domingo com fases, itens, posts, tarefas e semanas de curso; cada evento leva à tela onde é editado.
- **Início:** novo bloco com o plano de hoje, as horas da semana × metas e a checklist, os atrasados e o progresso das fases e semanas do curso.
- Formulários: curso ganhou papel, fase, custo, idioma, carga horária e por que assistir; projeto ganhou requisitos e fase (o detalhe do projeto mostra os requisitos e os posts ligados); sessão de estudo ganhou a atividade, com sugestões vindas das metas de horas.
- **Busca** encontra também fases, itens de pipeline, posts e vagas. **Configurações** ganhou "Exportar meus dados".

### Verificação

- Backend: 419 testes (19 novos, inclusive isolamento entre contas). Frontend: 116 testes (funções puras de `lib/plan.ts` e da busca), typecheck e build.
- Não conferido no navegador nesta sessão: os servidores locais não puderam ser iniciados na execução automática.

## 2026-12-03 (substituir o Notion, fases 2 e 3: backend do plano)

### Adicionado (só API; as telas vêm na próxima parte)

- **Fases** (`/planning/phases`, R3): número, nome, período, duração calculada das datas, objetivo, entrega, "pronto quando" e status (não iniciada, em andamento, concluída). Reordenar pela posição. Excluir uma fase só solta o que estava ligado a ela.
- **Pipelines** (`/planning/pipeline`, R2): Tecnologias, Livros, Acadêmica, Estudo livre e Projetos. Só um item ativo por pipeline. Estudo livre recusa entrega e datas. Arquivar e restaurar.
- **Metas semanais de horas** (`/planning/hour-targets` e `/planning/hours?week_start=`, R11): meta por atividade com período de validade (as duas etapas, até 17/01 e a partir de 18/01), comparada com as sessões da semana. A sessão de estudo ganhou o campo `activity`.
- **Posts do LinkedIn** (`/posts`, R9) e **vagas** (`/jobs`, R10), com arquivar. O detalhe do projeto lista os posts ligados a ele.
- **Cursos** ganharam papel (principal, complemento, opcional), custo, idioma, horas, por que assistir e fase (R7). **Projetos** ganharam requisitos e fase (R8).
- Migração `0008`: só acrescenta tabelas e colunas que aceitam vazio. No SQLite, `phase_id` entra com `ALTER TABLE ADD COLUMN` para não recriar `courses` e `projects` (a recriação apagaria vídeos e semanas em cascata). Conferido num banco 0007 com dados: nenhuma linha perdida.

### Verificação

- Backend: 400 testes (24 novos, inclusive isolamento entre contas e exclusão de conta com tudo ligado a fases).

## 2026-12-03 (substituir o Notion, fase 1: CS50)

### Adicionado

- **Caderno** (`/caderno`, tecla na barra; Desempenho foi para "Mais"): páginas em Markdown (títulos, listas, tabelas, código) desenhadas com `react-markdown` + `remark-gfm`, sem executar HTML. Subpáginas, ícone, mover, reordenar, arquivar e excluir (as subpáginas sobem um nível). Tarefas `- [ ]` marcáveis com um clique, identificadas pela linha do texto. Links `[[Título]]` entre páginas; link para página inexistente a cria. Busca sem acentos no título e no texto, também na busca global.
- **Semanas do curso** (na página do curso): data de estudo, status e três marcas (aula, problem set, revisão), reordenar e criar a página da semana no Caderno.
- **Checklist da semana** no Cronograma (escopo `week:AAAA-MM-DD`, sempre uma segunda-feira); a API também aceita checklists de página (`note:<id>`).
- **Importar do Notion** (`/importar/notion`, link em Configurações): mostra o conteúdo do arquivo, confere sem gravar (`dry_run`) e só então importa. Cada item leva `source_key = "notion:<chave>"`: reimportar pula o que existe e não sobrescreve edições.
- Migração `0007`: só cria as tabelas `notes`, `checklist_items` e `course_weeks`.

### Corrigido

- Barra de navegação transbordava 15 px em telas de 375 px.

### Verificação

- Backend: 374 testes. Frontend: 107 testes e build. Fluxos conferidos no navegador local, inclusive em 375 px.

## 2026-12-02 (redesenho visual: teclado vintage)

### Alterado

- **Visual novo**, escolhido entre propostas do catálogo escape-the-slop (direção "Objetos de dev", do **Serenity UI**): o app é um teclado vintage sobre uma mesa bege. Detalhes em `docs/REDESIGN.md`.
- **Navegação como teclado:** uma fileira de teclas fixa na base da tela (uma tecla por área, **Alt+1 a Alt+7**, mais a tecla "Mais"); a tecla da página aberta fica pressionada e laranja. No celular, só os ícones.
- **Objetos no lugar de cartões:** botões são teclas com relevo que afundam ao apertar; cartões são placas com legenda serigrafada em mono; os números dos indicadores aparecem em **displays âmbar**; o progresso é uma **fileira de teclas acesas**; o medidor de metas e de roadmap é um **botão giratório** com marcas; o carregamento são três teclas que afundam em sequência; o nível e o XP ficam num display no cabeçalho.
- **Tipografia:** Instrument Serif nos títulos (grandes, com itálico no destaque), Instrument Sans no texto e JetBrains Mono nos rótulos e números.
- **Temas:** Bege (claro, padrão) e Grafite (escuro), com acento laranja (sem roxo, sem verde-limão, sem brilhos). Dependências: `@fontsource/instrument-serif` e `@fontsource-variable/instrument-sans` adicionadas; `@fontsource-variable/inter` removida.
- Landing com um teclado de teclas em que as letras de DEVTRACK estão pressionadas; Login refeito.
- Tema padrão de **novas contas** agora é o claro (`light`); contas existentes mantêm a escolha atual. Busca: o atalho `/` foca o campo. Botões aceitam atalho opcional (`keys="Alt+C"`).

### Verificação

- Sem rolagem horizontal em 390 px nas telas conferidas; build, testes do frontend (87) e do backend (345) passando.

## 2026-11-28 (renomeação completa para DevTrack)

### Alterado

- Projeto na Vercel renomeado para `devtrack`; o site agora fica em **https://devtrack-estudos.vercel.app** (o endereço antigo redireciona para ele). `FRONTEND_URL` atualizada.
- Caminhos padrão locais: banco em `%LOCALAPPDATA%\DevTrack\devtrack.db` e ambiente virtual em `%LOCALAPPDATA%\DevTrackenv`. Documentação, exercícios, nome do projeto de exemplo nos testes e `CLAUDE.md` atualizados.
- Pendente (feito pelo dono): renomear o repositório no GitHub para `DevTrack` e a pasta do projeto no computador.

## 2026-11-28 (cronograma automático: plano completo)

### Alterado

- Ao montar o cronograma, a tela **pula para a semana do plano** e o aviso diz quantas horas foram distribuídas e de que dia a que dia. O formulário estima o **conteúdo pendente em horas** e em **quantas semanas termina** no seu ritmo; a opção "Até terminar" planeja tudo (até 104 semanas). Dá para **começar hoje ou na próxima segunda-feira** (o padrão de sexta a domingo, para a semana vir inteira). O resumo informa o que não coube (`left_over_minutes`).

## 2026-11-28 (cronograma automático)

### Adicionado

- **Montar cronograma automaticamente** (`POST /api/v1/schedule/generate`, botão no Cronograma): distribui os vídeos pendentes dos cursos (com a duração deles) e os tópicos pendentes dos mapas de roadmap (minutos por tópico à escolha) pelos dias da semana, sem passar do tempo livre de cada dia. As fontes se alternam, então o dia mistura vídeo e tópico; um item maior que o dia entra sozinho num dia vazio; dias com 0 minuto ficam livres. Você escolhe as fontes, de 1 a 8 semanas e os minutos de segunda a domingo. Não repete o que já está agendado, e "substituir o plano automático anterior" refaz só o que foi gerado e não concluído (o concluído e o que você adicionou à mão ficam).
- Itens do cronograma agora podem ser **tópicos de mapa**: concluir o item conclui o tópico no mapa e vice-versa.
- Migração `0006`.

## 2026-11-28 (mapas no estilo roadmap.sh)

### Adicionado

- O importador de mapas entende **trilhas por fases** (JSON com `phase`, `topic`, `practice`, `milestone` e `post`, `parent`, `side` e `resources`, sem posições): o app desenha o mapa (fase na espinha, teoria à esquerda, prática à direita, projeto e post embaixo) e mostra descrição, critério de conclusão, duração e recursos no painel do tópico. Links de recursos só http(s).

### Alterado

- A tela do mapa usa a **tela inteira** (sem margens), com ajuste automático do zoom e o painel do tópico flutuando por cima.
- Os links do mapa só aparecem **ao clicar** no bloco ou no tópico (painel lateral); no desenho ficam só os nomes.

### Adicionado

- **Roadmaps viram mapas visuais** como os do roadmap.sh: tópicos amarelos, subtópicos bege, contorno preto, espinha azul e ligações pontilhadas, sobre fundo claro. Clique num tópico para marcar Pendente, Estudando, Concluído ou Pular e escrever anotações; o progresso do mapa é calculado dos tópicos marcados (3 XP por tópico concluído). Zoom e rolagem; funciona no celular.
- **Importação de mapas** (`POST /api/v1/maps/import`): aceita o **JSON do roadmap.sh** (o mapa sai idêntico; ex.: baixe `https://roadmap.sh/api/v1-official-roadmap/python`), um **texto em tópicos** (`## Tópico` e `- subtópico`, o app desenha o mapa) ou um CSV de roadmap. Tudo é validado e reduzido a campos conhecidos: tipos de nó fixos, cores só em hexadecimal, links só http(s), limites de 1500 nós, 3000 ligações e 2 MB.
- **Gerar mapa** a partir de uma lista (trilha) existente (`POST /learning-paths/{id}/to-map`). As listas antigas continuam em "Minhas listas".
- Migração `0005` (mapas e progresso por tópico).

## 2026-11-28 (correção de layout)

### Corrigido

- Dashboard e demais telas agora ocupam a largura toda da tela (antes ficavam numa coluna centralizada de 1280 px). Só Diário, Perfil e Configurações mantêm uma coluna mais estreita, para ficarem legíveis.
- Desktop entre 1280 e 1535 px: o menu superior não cabia e criava uma barra de rolagem horizontal na página. Abaixo de 1536 px os itens ficam só com texto e a busca fica mais estreita.
- Celular: campos de texto com menos de 16 px faziam o iPhone dar zoom ao tocar, e a página ficava mexendo. Agora têm 16 px em telas menores que 1024 px.
- Trava `overflow-x: clip` em `html` e `body`: nenhum elemento consegue mais alargar a página.

## 2026-11-28 (Biblioteca de vídeos e novo menu)

### Adicionado

- **Aulas** (`/aulas`): cursos e playlists do YouTube organizados por tecnologia, com busca, filtro de situação, miniatura e progresso. Página do curso e **página do vídeo com o player do YouTube embutido** (`youtube-nocookie.com`), "Marcar como assistido" (5 XP), Anterior/Próxima e playlist lateral. O app só aceita links do YouTube e guarda apenas o ID validado do vídeo.
- **Importar playlist inteira** (até 200 vídeos) pela YouTube Data API v3, com a chave `YOUTUBE_API_KEY`. Sem chave, vídeos avulsos funcionam (título pelo oEmbed, duração informada). Limite de 30 consultas por hora por pessoa.
- **Roadmap vira curso**: conteúdos com link do YouTube viram vídeos (`POST /learning-paths/{id}/to-course`); o roadmap continua existindo.
- **Cronograma** (`/cronograma`): semana de segunda a domingo; vídeos da Biblioteca ou atividades livres por dia, com tempo previsto, mover entre dias, concluir e progresso por dia e por semana. Concluir um item de vídeo assiste o vídeo.
- **Desempenho** (`/desempenho`): vídeos e minutos assistidos em 7 dias, 30 dias, 90 dias ou 1 ano, por tecnologia e por dia, comparados ao período anterior, mais as sessões de estudo.
- **Início**: "Continue de onde parou" (último vídeo ou o próximo pendente) e progresso das aulas por tecnologia.
- Migrações `0003` (vídeos nos cursos) e `0004` (cronograma). A CSP agora libera `frame-src https://www.youtube-nocookie.com`.

### Alterado

- Menu lateral trocado por **menu superior** (estilo Ferretto): Início, Aulas, Cronograma, Roadmaps, Projetos, Tarefas, Desempenho e "Mais" (Metas e evolução, Estudos, Diário, Configurações). Nível e XP, Perfil e Sair ficam no menu da conta; no celular, tudo vira uma gaveta.

## 2026-11-13 (DevTrack e novo dashboard)

### Alterado

- O produto passa a se chamar **DevTrack** ("Estude. Evolua. Conquiste."). Nova logo `</>` sobre o verde-limão da marca, também no favicon. A paleta não mudou. O repositório e o endereço da Vercel continuam com o nome antigo.
- Dashboard redesenhado como centro de controle, inspirado na referência enviada e adaptado à identidade atual: banner "Hoje é dia de aprender" com o próximo conteúdo do roadmap, cinco indicadores, cartão do roadmap com etapas concluídas, em andamento e bloqueadas, tarefas com conclusão direto no painel, projetos, anel de metas e gráfico de evolução (progresso ou tempo de estudo, 7/30/90 dias). Tecnologias e atividade recente continuam no fim da página.
- Menu lateral novo (item ativo em destaque, cartão de nível com XP real, menu da conta) e barra superior com busca e troca de tema. No celular, o menu abre como painel sobre a tela.

### Adicionado

- `lib/dashboard.ts`: próximo conteúdo (primeiro pendente na ordem das etapas, na trilha estudada mais recentemente), estado das etapas, progresso acumulado e minutos por dia, todos calculados dos dados reais e com testes.
- Busca nos dados da pessoa (`components/Search.tsx`) e gráficos de linha e anel (`components/Charts.tsx`).
- `/roadmaps?trilha=ID` abre direto a trilha indicada.

Nenhuma rota do backend mudou.

## 2026-11-12 (revisão de segurança)

### Adicionado

- Verificação de `Origin` contra CSRF, `Cache-Control: no-store` nas respostas da API e Content-Security-Policy, `Permissions-Policy` e `Cross-Origin-Opener-Policy` no `vercel.json`.
- Limite de erros na confirmação de senha (trocar senha e apagar conta) e teto de 600 escritas por hora por pessoa.
- Na Vercel, a API recusa subir sem `ENVIRONMENT=production` e `COOKIE_SECURE=true`.
- Varredura de testes de acesso entre contas (`tests/test_security.py`): toda rota com ID na URL, referências cruzadas, entradas hostis e erros internos.
- `SECURITY.md` e `.github/dependabot.yml`.

### Corrigido

- Listas de nomes (tecnologias, tags, categorias, interesses) não tinham tamanho máximo; agora têm 30.

## 2026-11-11 (limite de tentativas)

### Adicionado

- Limite de tentativas guardado no banco (tabela `rate_limit_events`, migração `0002`), porque a API roda em funções serverless e um contador em memória não funcionaria. As chaves ficam só como hash.
- Login: 5 erros por e-mail + IP, 30 por IP e 50 por e-mail (somando todos os IPs) em 15 minutos bloqueiam novas tentativas (resposta 429 com `retry_after`), mesmo com a senha certa. Entrar com sucesso zera a contagem do e-mail.
- Cadastro: 20 por hora por IP. Recuperação de senha: 10 por hora por IP.
- Análise com IA: 120 chamadas por hora por usuário, para ninguém esgotar a cota da chave da Groq. O front só espera sozinho pausas de até 2 minutos (as da Groq); acima disso mostra a mensagem.

## 2026-11-11 (correção da importação com IA)

### Corrigido

- Arquivos grandes falhavam: o plano gratuito da Groq aceita 8 mil tokens por minuto. Agora a IA só classifica as linhas (metas, projetos, tarefas e quais colunas são título, etapa, link e notas) e a trilha é montada com o texto do próprio CSV. O arquivo é analisado em partes, com barra de progresso e espera automática quando a Groq pede pausa. Limite da análise: 150 mil caracteres.
- A tela mostrava "Não foi possível conectar à API" para qualquer erro 502/503; agora mostra a mensagem real da API.
- A IA não decide mais ignorar linhas (numa parte, ela chegou a ignorar todas); só repetições exatas do cabeçalho são puladas.
- Trilhas podem ter até 200 etapas (planos semanais de um ano têm 52). Quando há mais de uma coluna de agrupamento, a IA prefere a mais ampla (fase antes de semana).
- Sem nome sugerido pela IA, a trilha recebe o nome do arquivo.

## 2026-11-11 (noite)

### Adicionado

- Importação com IA (Groq): ao importar um CSV em Roadmaps, a IA separa conteúdos de estudo (trilha), metas, projetos e tarefas. A pessoa revisa, desmarca o que não quiser e confirma; cada item vai para a sua página. Rotas `GET /api/v1/imports/ai-status`, `POST /api/v1/imports/analyze` e `POST /api/v1/imports/apply`.
- Cliente da Groq em `backend/app/core/groq.py`, só com a biblioteca padrão, usando saída JSON estrita.
- Variáveis `GROQ_API_KEY` e `GROQ_MODEL`.

## 2026-11-11 (tarde)

### Adicionado

- Importar roadmap de um arquivo CSV (tela Roadmaps → "Importar CSV"). Uma linha por conteúdo; colunas `etapa`, `item`, `link` e `notas`, com só `item` obrigatória. Aceita vírgula ou ponto e vírgula, UTF-8 ou Windows-1252 (Excel em português) e nomes de coluna em português ou inglês. Erros apontam a linha, e nada é salvo se houver erro. Limites: 500 conteúdos, 50 etapas, 300 KB. Rota `POST /api/v1/learning-paths/import`.
- Modelo de CSV para baixar na própria tela.

### Corrigido

- Trocar a senha encerra as sessões dos outros aparelhos.

## 2026-11-11

### Adicionado

- Backend completo em `backend/` (antes guardado como gabarito), com suporte a PostgreSQL (`psycopg`).
- Landing page para visitantes: navegação, apresentação, recursos, como funciona, evolução, chamada para cadastro e rodapé.
- Publicação na Vercel com banco Neon gratuito: `vercel.json`, `api/index.py`, `requirements.txt` na raiz e `docs/DEPLOY.md`.

### Alterado

- Novo visual inspirado no estilo do Linear (styles.refero.design): fundo quase preto, bordas finas, Inter e JetBrains Mono, acento verde-limão. Menu lateral, botões, painéis, janelas, login e cadastro redesenhados.
- Escopo: a pedido do estudante, Claude passa a construir também o backend.
- Recuperação de senha avisa, em produção, que o envio de e-mail ainda não está ativo.

## 2026-11-05

### Adicionado

- Front-end completo: todas as páginas, tema escuro e claro, gráficos e responsividade.
- Node.js 26 instalado na máquina, necessário para o front-end.

### Alterado

- Regra de escopo corrigida: Claude constrói só o front-end; o estudante constrói o resto, passo a passo.
- Troca de `httpx` por `httpx2` nos testes da API.

### Corrigido

- Um backend completo foi construído por engano, por interpretação errada do escopo. Foi guardado fora do repositório como material de ensino, e `backend/` voltou a ter só `GET /health`.

## 2026-11-04

### Adicionado

- Repositório Git local, documentação inicial e especificação do produto.
- API mínima com `GET /health` e seu teste.
- Exercícios de diagnóstico adaptados ao conteúdo da FIAP.

