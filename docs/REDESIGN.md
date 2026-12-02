# Redesenho visual do DevTrack: "Terminal de estudos"

Pedido do estudante (2026-12-02): sair do visual clássico de IA (fundo escuro, verde-limão, cartões arredondados, brilhos e gradientes) e inovar, mudando todo o visual e usando o máximo possível do que está em https://escape-the-slop.vercel.app/ (diretório de 171 bibliotecas, componentes, ícones, fontes, gráficos e inspirações "com personalidade"). Pode mudar tudo; as funcionalidades não mudam.

## O que já foi estudado

- **escape-the-slop**: curadoria de bibliotecas React/Tailwind com personalidade. Relevantes para um app de programação: **SRCL** (sacred.computer, estética de terminal: https://www.sacred.computer/ , fonte https://github.com/internet-development/www-sacred), **dither-kit** (gráficos com dithering, tripwire.sh), **Dot Matrix** (dotmatrix.zzzzshawn.cloud), **98.css** e **NES.css** (retrô), **drawably** (traço à mão), **looseleaf** (caderno), **Free Faces** (fontes, freefaces.gallery), **Taste Skill** (regras anti-genérico).
- **Taste Skill** (regras a seguir): margens simétricas, nada de texto a menos de 16 px da borda no celular, sem vazios grandes sem sentido, dashboards montados em torno das perguntas que a pessoa quer responder (não cartões iguais), e checagem visual em **1440, 768 e 390 px**.
- **SRCL, o que o define**: tipografia monoespaçada em grade, blocos cinza chapados, **molduras com o título dentro da borda** (como `fieldset`), barra de ações com **atalhos** (`^+O`, `⌘+1`), listas com setas (`→`), cantos retos, zero sombra, zero gradiente.

## Direção: terminal editorial

- **Tipografia:** tudo em monoespaçada (JetBrains Mono, já instalada; tirar a Inter). Títulos grandes em mono, peso alto, caixa normal; rótulos de seção em CAIXA ALTA pequena. Números grandes também em mono.
- **Cor:** dois temas, sem roxo e sem verde-limão.
  - *Papel* (padrão): fundo `#efece3`, blocos `#e2ded2`, tinta `#111111`, borda 1px/2px sólida na cor da tinta, acento **laranja sinal `#ff4d00`** (só para ação principal, progresso e foco).
  - *Fósforo* (escuro): fundo `#0d0c0a`, blocos `#1b1a17`, tinta `#ece8dc`, acento **âmbar `#ffb000`**.
  - Estados: concluído = tinta cheia/riscado; pendente = vazio; erro = vermelho `#d12b1f`.
- **Forma:** cantos **retos** (`--radius-*: 0` no `@theme`; `rounded-full` só em avatares), **sem sombras, sem blur, sem gradientes, sem círculos de brilho**. Hover = inverter cores (fundo tinta, texto papel). Foco = contorno de 2px do acento.
- **Molduras com legenda:** `Card` vira `fieldset` com `legend` no topo da borda (`┌─ ROADMAP ─────┐`), ação à direita da legenda.
- **Botões:** blocos retos cinza com colchetes e atalho, ex.: `[ Salvar ]`, primário = fundo do acento, texto tinta. **Badges** = `[PY]`.
- **Progresso:** barra de blocos (`█████░░░░░ 62%`) com `repeating-linear-gradient` de degraus duros, ou texto; **gráficos com dithering** (padrão de pontos/xadrez via SVG `pattern`) no lugar de áreas suaves.
- **Barra superior:** "barra de ações" no estilo SRCL com atalhos reais (`Alt+1`…`Alt+7` navegam), item ativo invertido, relógio/data discreto à direita. No celular, gaveta de lista com setas.
- **Início:** abrir como saída de terminal: `$ devtrack hoje`, o banner "Hoje é dia de aprender:" em mono grande com cursor piscante (respeitar `prefers-reduced-motion`), o próximo conteúdo em moldura, indicadores como `[ tarefas pendentes ] 5`. Sem cartões iguais: tamanhos e densidades diferentes, alinhados numa grade de caracteres.
- **Exceções:** o mapa do roadmap (`RoadmapCanvas`) mantém o desenho do roadmap.sh (amarelo/bege), porque o pedido foi "igual ao roadmap.sh"; só a moldura em volta muda.

## Plano em fases (cada uma termina com build, testes e checagem em 1440/768/390 px)

1. **Tokens e base** (`frontend/src/index.css`): temas Papel e Fósforo, raio 0, tipografia mono, utilitários (`.frame`, `.legend`, `.bar`, `.dither`), remover Inter do `package.json`/CSS.
2. **Componentes** (`components/ui.tsx`, `Charts.tsx`, `BarChart.tsx`, `Search.tsx`): `Card`/`Panel` com legenda, `Button`, `Badge`, `Progress`, `Empty`, `Modal`, `PageHeader`, `SectionTitle`; gráficos com dithering.
3. **Casca** (`components/Layout.tsx`): barra de ações com atalhos, menu da conta, nível/XP como linha de status, gaveta no celular.
4. **Telas**: Início (`pages/Dashboard.tsx` + `pages/dashboard/*`), Aulas/Curso/Vídeo, Cronograma, Desempenho, Roadmaps (lista e moldura do mapa), Projetos, Tarefas, Metas, Estudos, Diário, Perfil, Configurações, Landing e Login/Cadastro.
5. **Verificação e publicação**: sem rolagem horizontal em 390 px, contraste AA nos dois temas, `npm --prefix frontend test`, `build`; atualizar `docs/CHANGELOG.md`. Só publicar quando o estudante pedir.

## Cuidados

- Funcionalidades, rotas e dados não mudam; só estilo e estrutura visual.
- Manter acessibilidade: foco visível, contraste, `aria-*`, `prefers-reduced-motion`.
- A CSP só permite fontes próprias (`font-src 'self'`): fontes só por `@fontsource` (já empacotadas), nada de Google Fonts.
- Dependências novas só com justificativa; preferir CSS/SVG próprios inspirados nas bibliotecas (SRCL, dither-kit, Dot Matrix) em vez de instalar todas.
- **Estado (2026-12-02):** fases 1 a 5 implementadas e verificadas localmente (não publicado). Falta: aprovação do estudante para commit e publicação; conferir visualmente o mapa do roadmap (`/roadmaps/mapa/...`) e as telas de detalhe (curso/vídeo, projeto) com dados reais.


## Atualização (2026-12-02, versão atual)

A direção "terminal editorial" (SRCL), a do "caderno" (Looseleaf) e a "BoardUI com dither" foram rejeitadas. O estudante apontou layout, aparência genérica e tipografia, pediu para explorar mais bibliotecas e escolheu a proposta 4, **"Objetos de dev" (Serenity UI)**. Implementado: teclado de navegação fixo na base, teclas com relevo, placas com legenda, displays âmbar, progresso em teclas, botão giratório, Instrument Serif + Instrument Sans + mono, temas Bege e Grafite. As seções acima descrevem as direções antigas e ficam só como histórico.

Pendente: conferir o mapa do roadmap e as telas de detalhe (curso/vídeo, projeto) com dados reais; conferir 768 px e o tema Grafite depois da última troca; aprovação do estudante para commit e publicação.
