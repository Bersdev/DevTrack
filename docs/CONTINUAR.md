# Continuar: substituir o Notion (R1–R12)

Atualizado em 2026-12-03, no fim da sessão automática. O pedido do estudante: "Faça tudo que precisar, deixe apenas o que você não consegue fazer sozinho." Commit e publicação por parte concluída estão autorizados. Os dados pessoais nunca vão para o repositório: o pacote de importação fica fora dele (`Downloads/`).

## Pronto e publicado

- **Fase 1** (35dc220, a7f46ea): Caderno, semanas do curso, checklist semanal e importação do Notion.
- **Fases 2 e 3, backend** (d390fdb): fases, pipelines, metas de horas, posts, vagas e campos novos. Migração 0008.
- **Exportar, Início e calendário na API** (b885638): `GET /export`, `GET /planning/overview`, `GET /planning/calendar`.
- **Importador completo** (8975fd0): `phases`, `pipeline`, `hour_targets`, `projects`, `posts`, `jobs`, `goals` e campos novos de curso; a tela de importação mostra e conta tudo.
- **Telas** (4258bfc): Plano, Posts, Vagas, Calendário, bloco do plano no Início, campos novos nos formulários, busca ampliada e "Exportar meus dados".
- Verificado: backend 419 testes, frontend 116 testes, typecheck e build.

## Pacote do Notion

- `Downloads/devtrack-notion-completo.json`: pacote completo, lido do Notion em 2026-12-03 (só leitura). Conferido contra a API num banco em memória: cria 15 páginas, 8 cursos, 12 semanas, 5 itens de checklist, 9 fases, 29 itens de pipeline, 8 metas de horas, 10 vagas, 3 metas e 1 projeto; reimportar não cria nada.
- Scripts em `Downloads/devtrack-pacote-notion/` (`gerar_pacote_completo.py`, `pacote_base.py`, `validar_completo.py`).
- Inferências a conferir: ligação de cursos e de etapas do DevTrack a fases (as relações do Notion apontam para fases antigas); Atos "3º ano" virou 5º semestre; vagas sem cargo no Notion ficaram como "Estágio em TI" ou "Estágio em suporte"; o curso da FIAP entra sem os capítulos; horas zero da rotina não viraram meta. O banco Posts LinkedIn está vazio.
- Se o CS50x já foi importado em produção com o pacote antigo, os campos novos dele (papel, fase, custo...) **não** serão preenchidos, porque a importação nunca sobrescreve: preencher na tela do curso. O mesmo vale para a Week 2, que no Notion agora tem aula assistida e data 03/12.

## Próximos passos, em ordem

Nenhum pendente do meu lado. Conferido em 2026-12-03 à noite:
- No navegador local: o pacote completo importado numa conta que já tinha o pacote antigo do CS50 (pulou o que existia, criou o resto; reimportar não criou nada).
- Plano, Início, Vagas, Posts e Calendário sem erro. "Ativar" um segundo item no mesmo pipeline mostra a recusa.
- Nenhuma tela transborda em 375 px.
- Backend 419 testes, frontend 116, build ok. Produção com a versão c227ab7.

O banco local precisou de `alembic upgrade head` (a produção aplica sozinha ao iniciar).

## Importação em produção

- 2026-12-03: pacote completo importado na conta do estudante, pelo Chrome dele já logado. Conferência sem gravar antes (tudo novo, nada existia); criou 15 páginas, 8 cursos, 12 semanas, 5 itens de checklist, 9 fases, 30 itens de pipeline, 8 metas de horas, 1 projeto, 10 vagas e 3 metas. Plano, Início, horas e calendário responderam 200.
- A conta já tinha o curso "CS50x em Português" (playlist da Biblioteca) e o projeto "Projeto 1 — To-do list no terminal"; o pacote criou "CS50x" e "DevTrack" à parte.
- Depois, a pedido do estudante, ficou um só curso: as 12 semanas (marcas, datas e páginas) e os dados do plano foram copiados para "CS50x em Português" (a playlist), a Aula 2 foi marcada como vista e o "CS50x" importado foi excluído. **Não reimportar `devtrack-notion-completo.json`:** como as semanas copiadas não têm `source_key`, o pacote recriaria o "CS50x" e as 12 semanas.
- Falta só o estudante comparar com o Notion antes de deixar de usá-lo, e marcar como ativo o livro que estiver lendo.

## Cuidados aprendidos

- Usar sempre `"$LOCALAPPDATA/DevTrack/venv/Scripts/python.exe"`. O `python` solto é o atalho da Microsoft Store e trava.
- Sessões de estudo com data futura são recusadas: os testes usam datas passadas.
- SQLite com `foreign_keys=ON`: o modo batch do Alembic, ao recriar uma tabela, apaga em cascata o que depende dela. Para colunas com chave estrangeira, usar `ALTER TABLE ADD COLUMN ... REFERENCES` (ver migração 0008).
- `npx tsc -b` gera `frontend/tsconfig.tsbuildinfo`: apagar, não versionar.
