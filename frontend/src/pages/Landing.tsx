import { ArrowRight, BookOpen, FolderKanban, ListChecks, Map as MapIcon, Menu, NotebookPen, Target, X, type LucideIcon } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { Logo, LogoMark } from "../components/Layout";

const NAV = [
  ["#recursos", "Recursos"],
  ["#como-funciona", "Como funciona"],
  ["#evolucao", "Evolução"],
] as const;

const FEATURES: [LucideIcon, string, string][] = [
  [NotebookPen, "Diário de aprendizagem", "Escreva o que aprendeu, as dificuldades e as próximas etapas. Tudo pesquisável por data, tecnologia e projeto."],
  [BookOpen, "Sessões e cursos", "Registre cada sessão de estudo e acompanhe o progresso dos cursos em andamento."],
  [MapIcon, "Roadmaps", "Monte trilhas com etapas e veja quanto falta para cada objetivo."],
  [FolderKanban, "Projetos", "Documente o que está construindo, com links do GitHub, status e histórico de mudanças."],
  [ListChecks, "Tarefas em Kanban", "Organize o trabalho em lista ou quadro, com prazos e prioridades."],
  [Target, "Metas", "Defina metas de horas, projetos ou cursos. O progresso é calculado sozinho."],
];

function Navbar() {
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-30 border-b border-line-strong bg-canvas">
      <div className="mx-auto flex h-[68px] max-w-[1200px] items-center justify-between px-4 sm:px-6">
        <Link to="/" aria-label="DevTrack, início">
          <Logo />
        </Link>
        <nav aria-label="Seções" className="hidden items-center gap-1 md:flex">
          {NAV.map(([href, label]) => (
            <a key={href} href={href} className="rounded-lg px-3.5 py-1.5 text-[14px] text-muted hover:bg-raised hover:text-ink">
              {label}
            </a>
          ))}
        </nav>
        <div className="hidden items-center gap-3 md:flex">
          <Link to="/entrar" className="btn">
            Entrar
          </Link>
          <Link to="/cadastro" className="btn btn-primary">
            Criar conta
          </Link>
        </div>
        <button type="button" className="btn !min-h-9 !px-2.5 md:hidden" aria-label={open ? "Fechar menu" : "Abrir menu"} aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? <X size={18} /> : <Menu size={18} />}
        </button>
      </div>
      {open && (
        <nav aria-label="Menu" className="space-y-1 border-t border-line px-4 py-3 md:hidden">
          {NAV.map(([href, label]) => (
            <a key={href} href={href} onClick={() => setOpen(false)} className="block rounded-lg px-3 py-2.5 text-muted hover:bg-raised hover:text-ink">
              {label}
            </a>
          ))}
          <div className="flex gap-3 pt-2">
            <Link to="/entrar" className="btn flex-1">
              Entrar
            </Link>
            <Link to="/cadastro" className="btn btn-primary flex-1">
              Criar conta
            </Link>
          </div>
        </nav>
      )}
    </header>
  );
}

function PrimaryCta({ children = "Começar grátis" }: { children?: ReactNode }) {
  return (
    <Link to="/cadastro" className="btn btn-primary !min-h-12 !px-6 !text-[15px]">
      {children}
      <ArrowRight size={16} />
    </Link>
  );
}

/** Um teclado feito de teclas: as letras de "DEVTRACK" estão pressionadas e azuis. */
function KeyboardArt() {
  const rows = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"];
  const lit = new Set("DEVTRACK");
  return (
    <div aria-hidden="true" className="card mx-auto w-full max-w-[640px] select-none rounded-[22px] bg-raised p-3 pb-4 sm:p-5 sm:pb-6">
      <div className="flex flex-col items-center gap-1.5 sm:gap-2">
        {rows.map((row, index) => (
          <div key={row} className="flex gap-1.5 sm:gap-2" style={{ marginLeft: index === 1 ? "1.4rem" : index === 2 ? "3rem" : 0 }}>
            {[...row].map((letter) => (
              <span
                key={letter}
                className={`grid size-[26px] place-items-center rounded-[7px] border text-[11px] font-semibold sm:size-[42px] sm:rounded-[9px] sm:text-[15px] ${
                  lit.has(letter)
                    ? "translate-y-[2px] border-[var(--accent-edge)] bg-accent text-on-accent shadow-[0_1px_0_var(--accent-edge)]"
                    : "border-[var(--key-edge)] bg-[var(--key)] text-ink shadow-[0_3px_0_var(--key-edge)]"
                }`}
              >
                {letter}
              </span>
            ))}
          </div>
        ))}
        <span className="mt-0.5 grid h-[26px] w-[58%] place-items-center rounded-[7px] border border-[var(--key-edge)] bg-[var(--key)] text-[10px] shadow-[0_3px_0_var(--key-edge)] sm:h-[42px] sm:rounded-[9px] sm:text-[13px]">
          estudar
        </span>
      </div>
    </div>
  );
}

/** Painel de exemplo (dados identificados como tal): displays azul claro e barras de tecla. */
function ProductPreview() {
  const week = [35, 60, 20, 90, 75, 45, 110];
  const days = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"];
  const max = Math.max(...week);
  return (
    <div className="card p-4 sm:p-6" role="img" aria-label="Exemplo do painel do DevTrack, com dados de exemplo">
      <p className="tag mb-4 text-faint">painel · dados de exemplo</p>
      <div className="grid gap-4 sm:grid-cols-3">
        {[
          ["Esta semana", "7h 15min"],
          ["Sequência", "12 dias"],
          ["Nível", "4 · 680 XP"],
        ].map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-line bg-canvas p-3">
            <p className="tag text-muted">{label}</p>
            <p className="display num mt-2 px-3 py-2 text-[22px]">{value}</p>
          </div>
        ))}
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-[2fr_1fr]">
        <div className="rounded-2xl border border-line bg-canvas p-4">
          <p className="tag mb-3 text-muted">minutos por dia</p>
          <div className="flex h-36 items-end gap-2 border-b border-line-strong">
            {week.map((value, index) => (
              <div key={index} className="flex h-full flex-1 flex-col justify-end">
                <div className="dither w-full rounded-t-md" style={{ height: `${(value / max) * 100}%`, opacity: index === week.length - 1 ? 1 : 0.8 }} />
              </div>
            ))}
          </div>
          <div className="tag mt-1.5 flex gap-2 text-faint">
            {days.map((day) => (
              <span key={day} className="flex-1 text-center">
                {day}
              </span>
            ))}
          </div>
        </div>
        <div className="rounded-2xl border border-line bg-canvas p-4">
          <p className="tag text-muted">meta: 40h de python</p>
          <div className="blocks mt-4">
            <span style={{ width: "68%" }} />
          </div>
          <p className="num mt-2 text-xs text-faint">27h / 40h</p>
        </div>
      </div>
    </div>
  );
}

function SectionHeading({ label, title, text }: { label: string; title: ReactNode; text: string }) {
  return (
    <div className="max-w-2xl">
      <p className="tag text-accent-ink">{label}</p>
      <h2 className="font-serif mt-3 text-[40px] leading-[1] sm:text-[60px]">{title}</h2>
      <p className="mt-4 text-[17px] text-muted">{text}</p>
    </div>
  );
}

const FOOTER_LINKS: [string, [string, string][]][] = [
  ["Produto", [["#recursos", "Recursos"], ["#como-funciona", "Como funciona"], ["#evolucao", "Evolução"]]],
  ["Conta", [["/cadastro", "Criar conta"], ["/entrar", "Entrar"], ["/recuperar-senha", "Recuperar senha"]]],
];

function Footer() {
  return (
    <footer className="border-t border-line-strong">
      <div className="mx-auto grid max-w-[1200px] gap-10 px-4 py-14 sm:px-6 md:grid-cols-[1.5fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm text-muted">Documente sua jornada. Acompanhe sua evolução. Construa seu futuro.</p>
        </div>
        {FOOTER_LINKS.map(([title, links]) => (
          <div key={title}>
            <p className="tag text-faint">{title}</p>
            <ul className="mt-4 space-y-2.5">
              {links.map(([href, label]) => (
                <li key={href}>
                  {href.startsWith("#") ? (
                    <a href={href} className="text-sm text-muted hover:text-ink">
                      {label}
                    </a>
                  ) : (
                    <Link to={href} className="text-sm text-muted hover:text-ink">
                      {label}
                    </Link>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-line px-4 py-5 sm:px-6">
        <p className="tag mx-auto max-w-[1200px] text-faint">© {new Date().getFullYear()} DevTrack</p>
      </div>
    </footer>
  );
}

export function LandingPage() {
  return (
    <div className="min-h-screen overflow-x-hidden">
      <Navbar />
      <main>
        <section>
          <div className="mx-auto grid max-w-[1200px] items-center gap-14 px-4 pb-20 pt-14 sm:px-6 sm:pt-20 lg:grid-cols-[1.1fr_1fr]">
            <div>
              <p className="tag text-muted">para quem aprende programação em público</p>
              <h1 className="font-serif mt-4 text-[52px] leading-[0.95] sm:text-[84px]">
                Sua jornada de estudos, <em className="text-accent-ink">medida de verdade.</em>
              </h1>
              <p className="mt-6 max-w-xl text-[17px] text-muted">
                Registre sessões, escreva o diário, acompanhe projetos e veja sua evolução em gráficos calculados a partir do que você realmente fez.
              </p>
              <div className="mt-8 flex flex-wrap items-center gap-4">
                <PrimaryCta />
                <Link to="/entrar" className="btn !min-h-12 !px-6 !text-[15px]">
                  Já tenho conta
                </Link>
              </div>
            </div>
            <KeyboardArt />
          </div>
          <div className="mx-auto max-w-[1200px] px-4 pb-24 sm:px-6">
            <ProductPreview />
          </div>
        </section>

        <section id="recursos" className="scroll-mt-20 border-t border-line-strong">
          <div className="mx-auto max-w-[1200px] px-4 py-24 sm:px-6">
            <SectionHeading
              label="recursos"
              title="Tudo o que você estuda, em um só lugar."
              text="Cada área conversa com as outras: o tempo do diário vira sessão de estudo, as horas alimentam as metas e cada entrega soma no seu nível."
            />
            <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map(([Icon, title, text]) => (
                <article key={title} className="card p-6">
                  <span className="btn !min-h-10 !w-10 !px-0" aria-hidden="true">
                    <Icon size={18} />
                  </span>
                  <h3 className="font-serif mt-5 text-[28px] leading-none">{title}</h3>
                  <p className="mt-3 text-sm text-muted">{text}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="como-funciona" className="scroll-mt-20 border-t border-line-strong">
          <div className="mx-auto grid max-w-[1200px] gap-14 px-4 py-24 sm:px-6 lg:grid-cols-2">
            <SectionHeading
              label="como funciona"
              title="Três hábitos. Nenhum número inventado."
              text="O DevTrack não pede que você preencha indicadores. Eles nascem dos registros que você já faria."
            />
            <ol className="space-y-4">
              {[
                ["Registre", "Anote a sessão de estudo ou escreva no diário o que aprendeu hoje, com o tempo dedicado."],
                ["Construa", "Ligue seus estudos a projetos, tarefas e roadmaps. Cada entrega fica documentada."],
                ["Acompanhe", "Veja horas por tecnologia, sequência de dias, metas e conquistas atualizadas na hora."],
              ].map(([title, text], index) => (
                <li key={title} className="card flex gap-4 p-5">
                  <span className="btn num !min-h-10 !w-10 shrink-0 !px-0" aria-hidden="true">
                    {index + 1}
                  </span>
                  <div>
                    <h3 className="font-serif text-[28px] leading-none">{title}</h3>
                    <p className="mt-2 text-sm text-muted">{text}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="evolucao" className="scroll-mt-20 border-t border-line-strong">
          <div className="mx-auto max-w-[1200px] px-4 py-24 sm:px-6">
            <SectionHeading
              label="evolução"
              title="Ganhe XP estudando. Suba de nível construindo."
              text="Pontos por sessões, entradas de diário, tarefas e projetos concluídos. Conquistas aparecem quando você atinge marcos reais, como sete dias seguidos de estudo."
            />
            <div className="mt-12 grid gap-5 sm:grid-cols-3">
              {[
                ["Sequência de dias", "Conta dias seguidos com estudo, terminando hoje ou ontem."],
                ["Níveis progressivos", "Cada nível pede um pouco mais de XP que o anterior."],
                ["Histórico completo", "O XP é um histórico de eventos: nada some nem é contado duas vezes."],
              ].map(([title, text]) => (
                <div key={title} className="card p-6">
                  <h3 className="font-serif text-[28px] leading-none">{title}</h3>
                  <p className="mt-3 text-sm text-muted">{text}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="border-t border-line-strong">
          <div className="mx-auto max-w-[1200px] px-4 py-24 sm:px-6">
            <div className="card screws px-8 py-16 text-center sm:px-16">
              <div className="flex justify-center">
                <LogoMark size={48} />
              </div>
              <h2 className="font-serif mx-auto mt-7 max-w-2xl text-[40px] leading-[1] sm:text-[64px]">Comece hoje a documentar sua jornada.</h2>
              <p className="mx-auto mt-4 max-w-md text-muted">Gratuito. Leva menos de um minuto para criar a conta.</p>
              <div className="mt-8 flex justify-center">
                <PrimaryCta>Criar minha conta</PrimaryCta>
              </div>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
