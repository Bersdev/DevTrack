# DevTrack

**Estude. Evolua. Conquiste.**

Plataforma web para estudantes e desenvolvedores registrarem e visualizarem a evolução no aprendizado de programação, conectando aprendizado, execução e evolução.

**App publicado:** https://devtrack-estudos.vercel.app

## Funcionalidades

- **Conta:** cadastro, login com sessão em cookie seguro, perfil, troca de senha (encerra as outras sessões) e exclusão da conta.
- **Dashboard (centro de controle):** destaque "Hoje é dia de aprender" com o próximo conteúdo do roadmap (respeitando a ordem das etapas), indicadores gerais, etapas concluídas/em andamento/bloqueadas, tarefas para concluir ali mesmo, projetos, metas e gráfico de evolução de 7, 30 ou 90 dias.
- **Busca e tema:** busca nos seus roadmaps, projetos, cursos, tarefas e metas; troca de tema claro/escuro no topo.
- **Estudos:** sessões de estudo com duração, tecnologias e cursos.
- **Diário:** registro do que foi aprendido, com busca e tags.
- **Aulas (Biblioteca):** cursos e playlists do YouTube por tecnologia, com o vídeo assistido dentro da plataforma, progresso e "continue de onde parou". Importa playlists inteiras (precisa de `YOUTUBE_API_KEY`).
- **Cronograma e Desempenho:** planejamento semanal (montado automaticamente a partir dos cursos e dos mapas, ou à mão) de vídeos e atividades e gráficos do que foi assistido, por tecnologia e período.
- **Mapas (estilo roadmap.sh):** importe o JSON de um roadmap do roadmap.sh, um texto em tópicos ou um CSV e veja o mapa desenhado; marque o progresso por tópico.
- **Roadmaps (listas):** trilhas com etapas e conteúdos, progresso calculado a partir do que foi concluído.
- **Importação de CSV:** traz um roadmap pronto de um arquivo CSV. Com a IA ligada (Groq), o app separa conteúdos, metas, projetos e tarefas, mostra uma revisão e salva cada item na página certa.
- **Projetos e Tarefas:** projetos com status e tecnologias; tarefas em lista ou Kanban, com prioridade e prazo.
- **Metas:** horas na semana, horas no total, projetos ou cursos concluídos, ou metas manuais, com progresso calculado.
- **Evolução e gamificação:** XP, níveis, conquistas e histórico, sempre calculados a partir dos registros reais.
- Tema escuro e claro e layout para celular.

## Tecnologias

| Parte | Tecnologias |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, Alembic, Pydantic, pytest |
| Front-end | React, TypeScript, Vite, TanStack Query, Tailwind CSS, Vitest |
| Banco | SQLite no desenvolvimento, PostgreSQL (Neon) em produção |
| IA | Groq (modelo `openai/gpt-oss-120b`, saída JSON estrita) |
| Hospedagem | Vercel (front e API no mesmo endereço) |

## Estrutura

```
backend/
  app/main.py            # cria a aplicação
  app/core/              # configuração, banco, erros, segurança, cliente da Groq
  app/modules/<área>/    # router, schemas, models e service de cada área
  alembic/               # migrações
  tests/
frontend/src/
  components/            # componentes reutilizáveis
  lib/                   # API, tipos, formatação, CSV
  pages/                 # telas (pages/dashboard/ tem as seções do dashboard)
api/index.py             # entrada da API na Vercel
docs/                    # documentação do projeto
exercicios/              # atividades de estudo
```

## Como executar

Requisitos: Python 3.12 ou mais novo, Node.js 22.22 ou mais novo e Git. No Ubuntu:

```bash
sudo apt install git nodejs npm python3-venv
```

Execute os comandos a partir da raiz do projeto. No Windows, troque `.venv/bin/` por `.venv\Scripts\`.

### Backend

**1. Criar o ambiente virtual e instalar as dependências (apenas uma vez)**

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r backend/requirements-dev.txt
```

**2. Configurar (opcional)**

Copie `backend/.env.example` para `backend/.env`. Sem `DATABASE_URL`, o app usa SQLite em `~/.local/share/DevTrack` (no Windows, em `%LOCALAPPDATA%\DevTrack`). Para a importação com IA, coloque sua chave em `GROQ_API_KEY`. O `.env` nunca vai para o GitHub.

**3. Criar as tabelas**

```bash
.venv/bin/python -m alembic -c backend/alembic.ini upgrade head
```

**4. Executar os testes**

```bash
.venv/bin/python -m pytest backend
```

**5. Iniciar a API**

```bash
.venv/bin/python -m uvicorn app.main:app --app-dir backend --reload
```

A documentação interativa fica em `http://127.0.0.1:8000/docs`.

### Front-end

**1. Instalar as dependências (apenas uma vez)**

```bash
npm --prefix frontend ci
```

**2. Executar os testes**

```bash
npm --prefix frontend test
```

**3. Iniciar a interface**

```bash
npm --prefix frontend run dev
```

Depois, abra `http://localhost:5173`. Mantenha a API rodando em outro terminal: o front-end encaminha as chamadas de `/api` para ela.

## Publicação

Cada push na `main` publica em produção na Vercel. O banco é um PostgreSQL gratuito da Neon, e as migrações rodam sozinhas na publicação. Variáveis de ambiente e limites estão em [docs/DEPLOY.md](docs/DEPLOY.md).

## Segurança

- Senhas guardadas só com hash; sessão em cookie `HttpOnly` e `Secure`.
- Toda consulta filtra pelo usuário logado; o backend valida e autoriza tudo.
- Segredos (banco, chave da Groq) só em variáveis de ambiente, nunca no código.

## Limitações conhecidas

- A recuperação de senha ainda não envia e-mail.
- Com a IA, arquivos grandes levam 1 a 2 minutos por causa do limite gratuito da Groq.

## Documentação

| Arquivo | Conteúdo |
|---|---|
| [docs/PRODUCT.md](docs/PRODUCT.md) | Especificação completa do produto |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Etapas e estado de cada uma |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Arquitetura e decisões técnicas |
| [docs/DATABASE.md](docs/DATABASE.md) | Modelo de dados |
| [docs/DEPLOY.md](docs/DEPLOY.md) | Publicação, variáveis de ambiente e importação com IA |
| [docs/LEARNING_PROGRESS.md](docs/LEARNING_PROGRESS.md) | Conhecimentos estudados e aplicados |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Alterações importantes |
