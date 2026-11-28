# DevTrack no estilo da plataforma do Professor Ferretto: análise e proposta

Atualizado em 2026-11-28. **Fases 1 a 6 implementadas, testadas e validadas no navegador local. Nada commitado nem enviado.** Falta: o estudante pedir a publicação, criar `YOUTUBE_API_KEY` na Vercel e conferir o player em produção (a CSP nova só vale lá).

## Em andamento (2026-11-28): cronograma automático

Pedido: "o app monta o cronograma de acordo com os cursos e o meu roadmap". Projeto: `POST /schedule/generate` {start, weeks (1-8), minutes_per_day[7] (seg..dom), course_ids?, map_ids?, topic_minutes (padrão 30), replace}. Planejador puro `schedule/planner.py` (preenche cada dia até o orçamento, alterna entre fontes, item maior que o dia entra sozinho num dia vazio, dia com 0 min é pulado). Fontes: vídeos pendentes dos cursos (minutos = duração) e tópicos pendentes dos mapas (ordem por y,x; `topic_minutes`). Não duplica o que já está agendado; `replace` apaga o plano automático anterior não concluído. `ScheduleItem` ganha `map_id`, `map_node_id`, `auto` (migração 0006); item de mapa conclui o tópico do mapa e vice-versa. Front: botão "Montar automaticamente" no Cronograma (fontes, semanas, minutos por dia, minutos por tópico). Status: ver `git log`/testes `backend/tests/test_schedule_plan.py`.

## Resumo do que foi feito

- Fase 1: backend da Biblioteca (cursos com tecnologia e vídeos, playlist, progresso). Fase 2: telas `/aulas`, curso e vídeo com player. Fase 3: menu superior e Início com "Continue de onde parou". Fase 4: Cronograma semanal (`/cronograma`, módulo `schedule`, migração 0004). Fase 5: Desempenho (`/desempenho`, `GET /library/performance`). Fase 6: documentação.
- Testes: backend 302, front 76, build ok. Detalhes e decisões em `docs/CHANGELOG.md` (2026-11-28).

## Ideias para depois (não pedidas)

- Mostrar "Hoje no cronograma" no Início; anotações por vídeo ligadas ao Diário; exercícios (`exercicios/`) como "questões"; importar playlist sem chave; remover Roadmaps antigos se o estudante preferir só cursos.

## Decisões do estudante (2026-11-27)

1. Estrutura e fases: **aprovadas**.
2. Cadastro de vídeos: **importar playlist inteira** pela YouTube Data API v3 (chave em `YOUTUBE_API_KEY`, que ele vai criar e pôr na Vercel). Vídeo avulso por URL também funciona sem chave (título pelo oEmbed, duração à mão).
3. Roadmaps: **os dois**: continuam existindo e podem ser convertidos em curso (`POST /learning-paths/{id}/to-course`).
4. Navegação: **menu superior** como o Ferretto (gaveta no celular), substituindo a barra lateral.

## Fase 1 feita (backend, sem commit)

- O "Assunto" do Ferretto é o **Curso** que já existia (tela Estudos), para não duplicar: ganhou `technology`, `description`, `youtube_playlist_id` e a lista de **vídeos** (`course_videos`: `youtube_id` validado, título, duração em minutos, posição, `completed_at`, `last_position_seconds`, `last_watched_at`). Migração `0003`.
- `backend/app/core/youtube.py`: `parse_url` (só hosts do YouTube, IDs validados por regex), `iso_minutes`, `fetch_videos`, `fetch_playlist` (até 200 vídeos), `oembed_title`.
- Rotas novas: `GET /courses/{id}` (com vídeos), `POST /courses/{id}/videos`, `PATCH|DELETE /videos/{id}` (concluir dá 5 XP e registra atividade), `POST /courses/import-playlist`, `POST /learning-paths/{id}/to-course`, `GET /library` (progresso por tecnologia), `GET /library/continue` (último vídeo ou o próximo pendente). `CourseRead` ganhou tecnologia, descrição, totais, % e miniatura.
- Limite de 30 chamadas por hora à API do YouTube por pessoa.
- Testes: `backend/tests/test_library.py` (30). Suíte inteira: **277 passando**.

## Fase 2 feita (front-end, sem commit)

- `frontend/src/lib/library.ts` (+ `library.test.ts`, 9 testes escritos antes): `embedUrl` (youtube-nocookie, só ID de 11 caracteres), `neighbors`, `technologyTabs`, `filterCourses` (tecnologia, situação e busca sem acento), `videoStatusLabel`. Tipos novos em `lib/types.ts`.
- `frontend/src/pages/Library.tsx`: `/aulas` (abas por tecnologia, busca, filtro de situação, grade com miniatura e barra, modais "Importar playlist" e "Novo curso"), `/aulas/curso/:id` (vídeos, adicionar por URL, excluir curso), `/aulas/curso/:courseId/video/:videoId` (player embutido, "Marcar como assistido", Anterior/Próxima, playlist lateral; abrir o vídeo grava `last_position_seconds` para o "Continue de onde parou").
- Decisão: a rota do vídeo leva o ID do curso, pois não existe `GET /videos/{id}` (o curso já traz os vídeos). Não houve mudança no backend.
- Roadmaps: botão "Transformar em curso" (`POST /learning-paths/{id}/to-course`) abre o curso criado. Item "Aulas" no menu lateral.
- `vercel.json`: CSP com `frame-src https://www.youtube-nocookie.com` (`frame-ancestors 'none'` mantido).
- Verificado: `npm --prefix frontend test` (69 passando), `npm --prefix frontend run build` (ok), `pytest backend` (277 passando, sem bloqueio de DLL).
- **Não verificado:** as telas no navegador. A execução automática pediu para subir backend e front (`preview_start`) e o pedido foi recusado. Falta abrir `/aulas`, criar curso, adicionar vídeo, ver o player (o iframe só funciona na Vercel com a nova CSP; no Vite local não há CSP) e testar "Transformar em curso", com uma conta de teste só no banco SQLite local.

## Próximo: fase 3

Menu superior (gaveta no celular) no lugar da barra lateral, e início com "Continue de onde parou" usando `GET /library/continue` (chave de cache `["library"]`) e progresso por tecnologia (`GET /library`). Antes, validar a fase 2 no navegador. Depois: 4 (cronograma), 5 (desempenho), 6 (ajustes). Sem commit nem push sem o estudante pedir.

---

*Análise original abaixo.*

## O que o estudante pediu

> Reestruturar toda a plataforma para ficar igual à https://app.professorferretto.com.br/, adaptada à Programação. Uso inicialmente pessoal. No lugar das aulas, vídeos e cursos de referência que ele mesmo cadastra, organizados por tecnologia, com o vídeo assistido dentro da plataforma (player do YouTube embutido).

## Estado

| Etapa | Estado |
|---|---|
| Analisar a plataforma do Ferretto no Chrome | Feito (início, Aulas, página da aula, Cronograma, Meu Desempenho, Banco de Questões) |
| Mapear o que já existe no DevTrack | Feito |
| Propor a nova estrutura | Feito (abaixo) |
| Aprovação do estudante | **Pendente** |
| Implementar | Planejado (só depois da aprovação) |

Não analisados (só leitura, sem risco, mas não abertos): Fórum, Lock In (abre painel de foco), Redação, Simulados, Lives, Central de Downloads. Só a página de Turmas veio vazia na extração de texto (carrega por script).

## Como a plataforma do Ferretto é organizada

**Navegação superior:** Turmas & Cronogramas · Aulas · Questões & Simulados · Redação · Meu Desempenho · Fórum; à direita Lock In, Buscar, Lives, Central de Downloads, avatar. Tema escuro, azul como cor de destaque.

**Início:** banner; três colunas (Lock In com "Continue de onde parou" e "Semana atual"; Curso Completo; Curso por Questões, ambos com cartões de semana, % e "Continuar Estudando"); Meu Cronograma Personalizado (semanas e dias da semana com %); Aulas por disciplina; Questões; Simulados; Redação; "Últimas aulas adicionadas" (disciplina, título, duração, relevância).

**Aulas** (`/aulas/<disciplina>`): seletor de disciplina (abas com ícone) e de formato (Detalhado/Simplificado); abas "Todos os assuntos" e "Continue de onde parou"; filtro de status; grade de **assuntos** com capa, "N aulas", "X de N concluídas" e barra de %. Busca "o que você quer estudar?".

**Página da aula** (`/aulas/<disciplina>/<assunto>/<aula>`): trilha de navegação (breadcrumb), player de vídeo grande, caixa **"Atividade Concluída"** (marca como assistida), botão **Ver Playlist** (lista lateral/painel do assunto com tipo, duração e "Concluído"), botões **Anterior/Próxima**, links para resumo gráfico, avaliação de 5 estrelas e chamada para o fórum. Itens do assunto: Aula, Questões, Simulado.

**Cronograma personalizado:** semanas com % e "Atividades pendentes"; visão semanal por dia (horas previstas, % e disciplina com "x/y concluído"); alternância Semana/Dia; editar; ele escolhe concentração por disciplina ou variedade por dia.

**Meu Desempenho:** abas Visão Geral e Questões; perfil e curso alvo; período (7 dias a 1 ano); aulas assistidas por disciplina (quantidade e horas); comparação com a média de outros alunos; redação.

## O que o DevTrack já tem

Páginas: Dashboard, Diário, Estudos (sessões), Roadmaps (trilhas → etapas → itens com link), Projetos, Tarefas, Metas, Perfil, Configurações. Backend: `learning` (cursos, trilhas, etapas, itens), `study_sessions`, `analytics`, `gamification`, `goals`, `journal`, `projects`, `tasks`, `catalog`. A CSP em `vercel.json` hoje **bloqueia iframes** (`default-src 'self'`, sem `frame-src`).

## Proposta de reestruturação

**Princípio:** manter o que já funciona (diário, projetos, metas, gamificação) e transformar "Roadmaps/cursos" no núcleo de estudo no estilo do Ferretto. Não reescrever do zero.

### Mapa de equivalências

| Ferretto | DevTrack |
|---|---|
| Disciplina (Matemática, Física…) | **Tecnologia** (Python, JavaScript, React, SQL, Git…) |
| Assunto (Conjuntos, Progressões…) | **Curso/Playlist de referência** (ex.: "Python do zero") |
| Aula (vídeo) | **Vídeo** do YouTube cadastrado por ele (URL, título, duração, ordem) |
| Atividade Concluída | Marcar vídeo como assistido |
| Anterior/Próxima, Ver Playlist | Igual, dentro do curso |
| Questões/Simulado | Exercícios de `exercicios/` e tarefas práticas (fase 2) |
| Cronograma personalizado | Plano semanal: dias, horas previstas, vídeos/tarefas por dia, % |
| Meu Desempenho | Horas assistidas por tecnologia, vídeos concluídos, período 7d–1 ano (dados reais) |
| Continue de onde parou / Lock In | Retomar último vídeo; modo foco com cronômetro ligado às sessões de estudo |
| Fórum, Redação, Lives | Fora do escopo (uso pessoal) |

### Telas novas ou alteradas

1. **Início:** "Continue de onde parou" (último vídeo), cartões da semana atual, progresso por tecnologia, últimos vídeos adicionados.
2. **Biblioteca (`/aulas`):** abas por tecnologia, grade de cursos com capa (thumbnail do YouTube), "X de N concluídos" e barra; filtro de status; busca.
3. **Curso (`/aulas/:tech/:curso`):** lista de vídeos com duração e concluído; botão adicionar vídeo/playlist.
4. **Vídeo (`/aulas/:tech/:curso/:video`):** player embutido, "Marcar como assistido", Anterior/Próxima, playlist lateral, anotações por vídeo (ligadas ao diário).
5. **Cronograma:** semana/dia, % por dia, vínculo com metas.
6. **Desempenho:** gráficos a partir de dados reais.

### Dados (backend, módulo `learning`)

Reaproveitar `LearningPath`/etapas/itens quando servir, ou criar: `technologies`, `resources` (curso/playlist), `videos` (youtube_id, título, duração em minutos inteiros, posição), `video_progress` (user_id, video_id, concluído, minutos assistidos, última posição). Toda consulta filtra por `user_id`; o `youtube_id` é extraído e validado no backend (nunca iframe com URL livre). Migração Alembic + testes primeiro (TDD).

### Player do YouTube

Iframe `https://www.youtube-nocookie.com/embed/<id>` com `allow` restrito. Mudar a CSP em `vercel.json`: adicionar `frame-src https://www.youtube-nocookie.com` (manter `frame-ancestors 'none'`) e `img-src` já cobre `https:` para thumbnails. Duração e título: o estudante informa (evita chave de API); opcional depois, YouTube Data API via variável de ambiente.

### Visual

Tema escuro com tokens em `index.css`, barra superior com os itens acima, cartões com capa e barras de progresso. Uma mudança visual global grande: fazer por fases para não quebrar telas.

### Fases sugeridas

1. Modelo + API de tecnologias, cursos e vídeos, com testes.
2. Biblioteca, curso e página do vídeo com player embutido e CSP.
3. Progresso, "continue de onde parou", início novo e menu superior.
4. Cronograma semanal.
5. Desempenho por tecnologia.
6. Ajuste visual e limpeza do que sai (Roadmaps antigos migrados).

## Perguntas ao estudante

1. As fases e o mapa de equivalências estão certos? Alguma tela do Ferretto que ele quer ou não quer?
2. Cadastro de vídeo: só colar URL e digitar título/duração, ou aceitar playlist inteira (exige API do YouTube)?
3. O que fazer com Roadmaps existentes: migrar para cursos ou manter lado a lado?
4. Menu superior (como o Ferretto) substituindo a barra lateral atual?

## Próximo passo

Aguardar respostas e aprovação; então começar pela fase 1, escrevendo os testes antes.
