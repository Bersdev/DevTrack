# DevTrack: instruções para o Claude Code

O produto se chama **DevTrack** (antes, Build in Public; renomeado em 2026-11-13, e o repositório, o domínio e as pastas em 2026-11-28).

Responda em português do Brasil. A especificação completa está em `docs/PRODUCT.md`; o estado do trabalho, em `docs/ROADMAP.md`; onde a última sessão de produto parou, em `docs/CONTINUAR.md`.

## Descrição

Plataforma web para estudantes de programação registrarem e acompanharem a própria evolução: sessões de estudo, diário, cursos e vídeos do YouTube, cronograma, mapas de roadmap, projetos, tarefas, metas, gamificação, caderno, plano (fases, pipelines, metas de horas), posts e vagas (substitui o Notion do estudante).

Publicado em https://devtrack-estudos.vercel.app · Repositório: `Bersdev/DevTrack` (público).

## Stack

- **Backend:** Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic, pytest. API em `/api/v1`, saúde em `/health`.
- **Front-end:** React 19, TypeScript, Vite, React Router, TanStack Query, Tailwind CSS 4, Vitest.
- **Banco:** SQLite local (`~/.local/share/DevTrack/devtrack.db`), PostgreSQL (Neon) em produção.
- **Externos:** Groq (IA da importação) e YouTube Data API.
- **Hospedagem:** Vercel (`vercel.json`, `api/index.py`).

## Como rodar e testar

Ambiente atual: Ubuntu 26.04 (migrado do Windows em 2026-12-09), Python 3.14 em `.venv/`, Node 22. A Vercel usa Python 3.12 (`.python-version`). Executar a partir da raiz.

Preparar (uma vez):

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements-dev.txt
npm --prefix frontend ci
.venv/bin/python -m alembic -c backend/alembic.ini upgrade head
```

Rodar (dois terminais; abrir http://localhost:5173):

```bash
.venv/bin/python -m uvicorn app.main:app --app-dir backend --reload
```

```bash
npm --prefix frontend run dev
```

Testar (referência em 2026-12-09: 419 no backend, 117 no front):

```bash
.venv/bin/python -m pytest backend
```

```bash
npm --prefix frontend test
```

```bash
npm --prefix frontend run build
```

Exercícios: `.venv/bin/python exercicios/diagnostico.py` e `.venv/bin/python -m pytest exercicios/atividade_01`.

Depois de criar uma migração, rodar o `alembic upgrade head` no banco local (a produção aplica sozinha).

## Escopo

Em 2026-11-11 o estudante pediu o app completo e publicado, com permissão total. Desde então **Claude pode construir front-end e backend**. O backend completo está em `backend/` e o app está publicado na Vercel (ver `docs/DEPLOY.md`).

O estudante continua aprendendo com as atividades de `exercicios/`. Nelas, ensinar e revisar; não entregar a solução pronta. Explicar o código do backend quando ele pedir.

## Papel

Atuar como mentor de programação, arquiteto e agente de desenvolvimento. O objetivo é construir uma aplicação real e, ao mesmo tempo, ensinar. O ponto de partida do estudante está em `docs/LEARNING_PROGRESS.md`; não presumir conhecimento fora dele.

## Como ensinar

1. Explicar o conceito e mostrar onde ele será usado no projeto.
2. Dar um exemplo pequeno e, quando fizer sentido, um exercício.
3. Deixar o estudante tentar antes de mostrar a solução; revisar o código e explicar os erros.
4. Nos exercícios, o estudante implementa, e Claude revisa e mostra como testar. No produto, Claude implementa e explica.
5. Atualizar `docs/LEARNING_PROGRESS.md`.

Trabalhar em partes pequenas. Não escrever centenas de linhas sem explicação. Equilibrar: pequenas alterações não viram aula longa.

## Como trabalhar

- **Antes:** dizer o que será construído, quais conhecimentos usa e quais arquivos mudam.
- **Durante:** escrever o teste primeiro, vê-lo falhar e então implementar. Evitar alterações fora do escopo.
- **Depois:** dizer como executar, rodar os testes e relatar o que passou e o que falhou.
- **Estados:** diferenciar Planejado, Em desenvolvimento, Implementado, Testado e Validado. Nunca dizer que algo funciona sem verificar.
- **Dependências:** explicar a finalidade antes de instalar. Não adicionar por conveniência. Avisar antes de instalar qualquer coisa fora do projeto.
- **Comandos destrutivos:** explicar o impacto e obter confirmação.
- **Git:** só fazer commit ou push quando o estudante pedir. Push na `main` publica em produção.
- **Backup da migração:** `~/Documents/Migração Ubuntu 2` é somente leitura; nunca alterar ou apagar.
- **Fim de sessão:** resumir o que foi feito, arquivos alterados, testes executados, problemas encontrados, conceitos trabalhados e próxima tarefa.

## Segurança

- Segredos apenas em variáveis de ambiente; nunca no frontend ou no repositório. Nunca exibir os valores.
- `backend/.env` (local) e `.env.local` (credenciais da Neon de **produção**, baixadas pela Vercel) são ignorados pelo Git. Não usar o `.env.local` para testar.
- Validar entradas e autorizar no backend; o frontend não é barreira de segurança.
- Toda consulta a dados de usuário filtra por `user_id`.
- Senhas somente com hash apropriado.
- Métricas sempre calculadas a partir de dados reais; nunca números fictícios.

## Estrutura e convenções

- `backend/app/main.py` cria a aplicação; `backend/app/modules/<area>/` tem `router.py`, `schemas.py`, `models.py` e `service.py`. Detalhes em `docs/ARCHITECTURE.md`.
- `frontend/src/` tem `components/` (reutilizáveis), `lib/` (API, tipos, formatação; testes ao lado) e `pages/`. As cores são tokens em `index.css`.
- Código em inglês nos módulos do produto (tabelas, rotas, campos). Nomes de testes e exercícios podem ficar em português, para facilitar o aprendizado.
- Duração sempre em minutos inteiros.
- Sessões de estudo com data futura são recusadas: testes usam datas passadas.
- SQLite com `foreign_keys=ON`: o modo batch do Alembic apaga em cascata o que depende da tabela recriada. Para colunas com chave estrangeira, usar `ALTER TABLE ADD COLUMN ... REFERENCES` (ver migração 0008).
- `npx tsc -b` gera `frontend/tsconfig.tsbuildinfo`: apagar, não versionar.
- Os arquivos vindos do Windows têm CRLF no disco; o repositório guarda LF. Este clone usa `core.autocrlf=input`.

## Pendências (em 2026-12-09)

Migração:
- Trabalhar a partir da `main`. A `backup-migracao` só acrescenta duas cópias de `linkedin-miniatura.png`, que ficam no disco sem versionar.
- O SQLite local do Windows não veio no backup; o banco local começou vazio. A produção não foi afetada.

Produto:
- Estudante: comparar os dados importados com o Notion antes de abandoná-lo e marcar como ativo o livro que estiver lendo.
- **Não reimportar `devtrack-notion-completo.json`** em produção: recriaria o curso "CS50x" e as 12 semanas (ver `docs/CONTINUAR.md`).
- Recuperação de senha não envia e-mail (precisa de um serviço como o Resend).
- Conferir se `YOUTUBE_API_KEY` está configurada na Vercel (necessária para importar playlists).
- Arrastar no Kanban: falta testar com mouse real.
- Dependências atualizadas em 2026-12-09 (commit `fc323b6`). Ao atualizar o front, usar npm 11 ou mais novo: o npm 9 do Ubuntu apaga os campos `libc` do `package-lock.json`.
- O build avisa que o JavaScript passa de 500 kB; dá para dividir por página (`lazy`).
- Etapa 5 (GitHub, assistente de IA, relatórios, notificações) está só planejada.

Estudo:
- `exercicios/diagnostico.py` e a Atividade 1 aguardam o estudante.
- 4 perguntas de compreensão da sessão de 2026-12-03 sem resposta.
