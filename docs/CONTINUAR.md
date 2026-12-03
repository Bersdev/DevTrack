# Continuar: substituir o Notion (R1–R12)

Atualizado em 2026-12-03, ao parar perto do limite de uso. O pedido do estudante: "Faça tudo que precisar, deixe apenas o que você não consegue fazer sozinho." Commit e publicação por parte concluída estão autorizados. Os dados pessoais nunca vão para o repositório: o pacote de importação fica fora dele (`Downloads/`).

## Pronto e publicado

- **Fase 1** (commits 35dc220, a7f46ea): Caderno, semanas do curso, checklist semanal e importação do Notion (`/importar/notion`).
- **Fases 2 e 3, só backend** (ver CHANGELOG de 2026-12-03):
  - `modules/planning`: fases, pipelines (um item ativo por pipeline; Estudo livre sem meta nem datas), metas de horas e `GET /planning/hours`.
  - `modules/career`: posts e vagas.
  - Campos novos em cursos (`role`, `cost`, `language`, `hours`, `why_watch`, `phase_id`), projetos (`requirements`, `phase_id`, `posts` no detalhe) e sessões (`activity`).
  - Migração 0008, somente aditiva. Backend: 400 testes passando.

## Próximos passos, em ordem

1. **Backend, R12 e R1.** Testes primeiro em cada um.
   - `GET /export`: JSON com todas as tabelas que têm `user_id`, filtradas pela pessoa. Sem `password_hash`, tokens nem `rate_limit_events`.
   - `GET /planning/overview` para o Início: meta (goals ativos), hoje (cronograma e minutos de hoje), semana (horas × metas, checklist), atrasados (tarefas, fases e itens vencidos, posts planejados no passado, semanas de curso pendentes com data passada) e progresso geral (fases concluídas / total, semanas do curso).
   - `GET /planning/calendar?start=&end=`: eventos de fases, itens, posts, semanas de curso e tarefas.
2. **Importador do Notion estendido** (`imports/notion.py`): `phases`, `pipeline`, `hour_targets`, `posts`, `jobs`, `goals`, e os campos novos de curso e projeto. Mesma regra de `source_key`: pular o que existe e nunca sobrescrever. Testes em `test_notion_import.py`.
3. **Frontend:**
   - Tela **Plano**: fases, pipelines (quadro por pipeline) e metas de horas.
   - Telas **Posts** (quadro por status) e **Vagas** (tabela com filtro e ordenação).
   - Campos novos no formulário de curso e de projeto; atividade no registro de sessão.
   - **Calendário** mensal; **busca** incluindo fases, itens, posts e vagas; botão **Exportar** em Configurações.
   - **Início** usando o overview.
   - Testes Vitest só para funções puras em `lib/`.
4. **Verificar:** `pytest backend`, `npm --prefix frontend test`, `npm --prefix frontend run build`, navegador em desktop e em 375 px.
5. **Publicar e fechar:**
   - Commit e push.
   - Regenerar o pacote completo do Notion em `Downloads/` com `scratchpad/gerar_pacote_notion.py`, estendido. Ler o Notion só em modo leitura, com consultas `mode:"view"`. Os IDs das views estão no histórico da sessão.
   - Atualizar ARCHITECTURE, DATABASE, ROADMAP, LEARNING_PROGRESS e este arquivo.

## Só o estudante pode fazer

- Backup do Neon antes de importar.
- Entrar em produção e importar os pacotes, conferindo primeiro sem gravar.
- Comparar o que foi importado com o Notion antes de deixar de usá-lo.

## Cuidados aprendidos

- Usar sempre `"$LOCALAPPDATA/DevTrack/venv/Scripts/python.exe"`. O `python` solto é o atalho da Microsoft Store e trava.
- Sessões de estudo com data futura são recusadas: os testes usam datas passadas.
- SQLite com `foreign_keys=ON`: o modo batch do Alembic, ao recriar uma tabela, apaga em cascata o que depende dela. Para colunas com chave estrangeira, usar `ALTER TABLE ADD COLUMN ... REFERENCES` (ver migração 0008).
