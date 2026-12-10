import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  BarChart3,
  BookOpen,
  Briefcase,
  CalendarRange,
  CalendarDays,
  Ellipsis,
  FolderKanban,
  GraduationCap,
  House,
  ListChecks,
  LogOut,
  Map as MapIcon,
  Megaphone,
  Milestone,
  Moon,
  NotebookPen,
  NotebookText,
  Settings as SettingsIcon,
  Sun,
  Target,
  UserRound,
} from "lucide-react";
import { type ComponentType, useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { api } from "../lib/api";
import { useMe } from "../lib/auth";
import type { Gamification, Settings } from "../lib/types";
import { GlobalSearch } from "./Search";

// Páginas de texto e formulário ficam numa coluna legível; o resto ocupa a largura toda.
const NARROW = ["/diario", "/perfil", "/configuracoes"];
// O mapa de roadmap usa a tela toda, sem o teclado de navegação.
const FULLSCREEN = ["/roadmaps/mapa/"];

type NavEntry = [string, string, ComponentType<{ size?: number }>];

// As sete primeiras teclas ganham o atalho Alt+1…7.
const MAIN: NavEntry[] = [
  ["/", "Início", House],
  ["/aulas", "Aulas", GraduationCap],
  ["/caderno", "Caderno", NotebookText],
  ["/cronograma", "Cronograma", CalendarDays],
  ["/roadmaps", "Roadmaps", MapIcon],
  ["/projetos", "Projetos", FolderKanban],
  ["/tarefas", "Tarefas", ListChecks],
];

const MORE: NavEntry[] = [
  ["/plano", "Plano", Milestone],
  ["/calendario", "Calendário", CalendarRange],
  ["/posts", "Posts", Megaphone],
  ["/vagas", "Vagas", Briefcase],
  ["/desempenho", "Desempenho", BarChart3],
  ["/metas", "Metas e evolução", Target],
  ["/estudos", "Estudos", BookOpen],
  ["/diario", "Diário", NotebookPen],
  ["/perfil", "Perfil", UserRound],
  ["/configuracoes", "Configurações", SettingsIcon],
];

/** Símbolo da DevTrack: o "</>" numa tecla, com a lateral e o relevo do teclado. */
export function LogoMark({ size = 22 }: { size?: number }) {
  return (
    <span
      className="grid shrink-0 place-items-center rounded-[26%] border border-[var(--key-edge)] bg-[var(--key)]"
      style={{ width: size, height: size, boxShadow: "inset 0 1px 0 var(--key-hi), 0 3px 0 var(--key-edge)" }}
      aria-hidden="true"
    >
      <svg width={size * 0.62} height={size * 0.62} viewBox="0 0 32 32" fill="none">
        <path d="M11 9.5 4.5 16l6.5 6.5M21 9.5l6.5 6.5-6.5 6.5M18.6 7l-5.2 18" stroke="var(--accent)" strokeWidth="3.6" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

export function Logo({ tagline = false }: { tagline?: boolean }) {
  return (
    <span className="flex items-center gap-3">
      <LogoMark size={tagline ? 38 : 32} />
      <span className="leading-none">
        <span className="font-serif block text-[30px]">
          Dev<em className="text-accent-ink">Track</em>
        </span>
        {tagline && <span className="tag mt-1 block text-faint">estude · evolua · conquiste</span>}
      </span>
    </span>
  );
}

export function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}

/** Cinza = "light", Grafite = "dark". Sem preferência salva, o padrão é o Cinza. */
function resolveTheme(theme: Settings["theme"]): "dark" | "light" {
  if (theme !== "system") return theme;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function useThemeFromSettings() {
  const { data } = useQuery({ queryKey: ["settings"], queryFn: () => api.get<Settings>("/users/me/settings") });
  const theme = data?.theme ?? "light";
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      document.documentElement.dataset.theme = resolveTheme(theme);
    };
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [theme]);
  return theme;
}

/** Alterna entre claro e escuro e guarda a escolha nas configurações da conta. */
function ThemeToggle() {
  const client = useQueryClient();
  const theme = useThemeFromSettings();
  const dark = resolveTheme(theme) === "dark";
  const save = useMutation({
    mutationFn: (next: "dark" | "light") => api.patch<Settings>("/users/me/settings", { theme: next }),
    onSuccess: (settings) => client.setQueryData(["settings"], settings),
  });
  const label = dark ? "Usar tema claro" : "Usar tema escuro";
  return (
    <button type="button" onClick={() => save.mutate(dark ? "light" : "dark")} aria-label={label} title={label} className="btn !min-h-9 !px-2.5">
      {dark ? <Sun size={16} /> : <Moon size={16} />}
    </button>
  );
}

function useLevel() {
  const { data } = useQuery({ queryKey: ["gamification"], queryFn: () => api.get<Gamification>("/gamification") });
  if (!data) return null;
  const span = Math.max(1, data.next_level_xp - data.level_start_xp);
  const percent = Math.min(100, Math.round(((data.xp - data.level_start_xp) / span) * 100));
  return { ...data, percent, missing: Math.max(0, data.next_level_xp - data.xp) };
}

/** Nível e XP reais, num display azul claro no canto do cabeçalho. */
function LevelDisplay() {
  const level = useLevel();
  if (!level) return null;
  const lit = Math.round(level.percent / 10);
  return (
    <Link
      to="/metas"
      title={`Faltam ${level.missing} XP para o nível ${level.level + 1}`}
      className="display hidden items-center gap-2.5 px-3 py-1.5 text-[12px] sm:flex"
      aria-label={`Nível ${level.level}, ${level.xp} XP. Faltam ${level.missing} XP para o nível ${level.level + 1}.`}
    >
      <span>NÍV {level.level}</span>
      <span aria-hidden="true" className="tracking-[-0.15em]">
        {"▮".repeat(lit)}
        <span className="opacity-30">{"▮".repeat(10 - lit)}</span>
      </span>
      <span>{level.xp} XP</span>
    </Link>
  );
}

/** Uma tecla do teclado de navegação: a tecla da página aberta fica pressionada e azul. */
function NavKey({ to, label, icon: Icon, shortcut }: { to: string; label: string; icon: ComponentType<{ size?: number }>; shortcut?: number }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      title={shortcut ? `${label} (Alt+${shortcut})` : label}
      aria-label={label}
      aria-keyshortcuts={shortcut ? `Alt+${shortcut}` : undefined}
      className="btn relative !min-h-11 !gap-1.5 !px-2.5 lg:!px-3.5"
    >
      <Icon size={17} />
      <span className="hidden lg:inline">{label}</span>
      {shortcut && (
        <span className="num pointer-events-none absolute right-1.5 top-0.5 hidden text-[9px] opacity-50 xl:block" aria-hidden="true">
          {shortcut}
        </span>
      )}
    </NavLink>
  );
}

function MoreKey({ onLogout }: { onLogout: () => void }) {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const box = useRef<HTMLDivElement>(null);
  const { data: user } = useMe();
  useEffect(() => setOpen(false), [location.pathname]);
  useEffect(() => {
    const close = (event: MouseEvent) => {
      if (!box.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  const item = "flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-[14px] hover:bg-accent hover:text-on-accent";
  return (
    <div ref={box} className="relative">
      <button type="button" aria-expanded={open} aria-haspopup="menu" aria-label="Mais opções" aria-pressed={open} onClick={() => setOpen(!open)} className="btn !min-h-11 !px-2.5 lg:!px-3.5">
        <Ellipsis size={17} />
        <span className="hidden lg:inline">Mais</span>
      </button>
      {open && (
        <div role="menu" className="card absolute bottom-full right-0 mb-4 w-[260px] p-1.5">
          {user && (
            <p className="tag truncate px-3 pb-1.5 pt-2 text-faint">
              {user.name} · {user.email}
            </p>
          )}
          {MORE.map(([to, label, Icon]) => (
            <Link key={to} to={to} role="menuitem" className={item}>
              <Icon size={16} /> {label}
            </Link>
          ))}
          <button type="button" role="menuitem" onClick={onLogout} className={`${item} border-t border-line`}>
            <LogOut size={16} /> Sair
          </button>
        </div>
      )}
    </div>
  );
}

export function Layout() {
  const location = useLocation();
  const navigate = useNavigate();
  const client = useQueryClient();
  const { data: user } = useMe();

  // Alt+1…7 apertam as teclas da navegação.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (!event.altKey || event.ctrlKey || event.metaKey) return;
      const index = Number(event.code.replace("Digit", "")) - 1;
      if (Number.isInteger(index) && index >= 0 && index < MAIN.length) {
        event.preventDefault();
        navigate(MAIN[index][0]);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [navigate]);

  async function logout() {
    await api.post("/auth/logout");
    client.clear();
    document.documentElement.dataset.theme = "light";
    navigate("/entrar");
  }

  const fullscreen = FULLSCREEN.some((path) => location.pathname.startsWith(path));
  const narrow = NARROW.some((path) => location.pathname.startsWith(path));
  const content = (
    <div className={narrow ? "mx-auto max-w-[1100px]" : ""} key={location.pathname}>
      <Outlet />
    </div>
  );
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-line-strong bg-canvas">
        <div className="flex h-[68px] items-center gap-3 px-4 sm:px-6 2xl:px-10">
          {fullscreen ? (
            <Link to="/roadmaps" className="btn !min-h-9">
              <ArrowLeft size={15} /> Roadmaps
            </Link>
          ) : (
            <Link to="/" aria-label="DevTrack, início">
              <Logo />
            </Link>
          )}
          <div className="ml-auto flex items-center gap-2.5">
            <div className="hidden w-[260px] md:block">{!fullscreen && <GlobalSearch />}</div>
            <LevelDisplay />
            <ThemeToggle />
            {user && (
              <Link to="/perfil" aria-label={`Perfil de ${user.name}`} title={user.name} className="btn !min-h-9 !px-0 !size-9">
                <span className="text-[12px] font-bold">{initials(user.name)}</span>
              </Link>
            )}
          </div>
        </div>
      </header>

      {fullscreen ? (
        <main>{content}</main>
      ) : (
        <>
          <main className="w-full px-4 pb-36 pt-8 sm:px-6 lg:pt-10 2xl:px-10">
            <div className="mb-6 md:hidden">
              <GlobalSearch />
            </div>
            {content}
          </main>
          {/* O teclado de navegação: fixo na base da tela, com uma tecla por área do app. */}
          <nav aria-label="Principal" className="pointer-events-none fixed inset-x-0 bottom-3 z-30 flex justify-center px-2">
            <div className="card pointer-events-auto flex max-w-full items-center gap-1 rounded-[20px] bg-surface p-1.5 pb-[11px] sm:gap-1.5 sm:p-2 sm:pb-[11px]">
              {MAIN.map(([to, label, icon], index) => (
                <NavKey key={to} to={to} label={label} icon={icon} shortcut={index + 1} />
              ))}
              <span className="mx-0.5 h-8 w-px bg-line-strong/40" aria-hidden="true" />
              <MoreKey onLogout={logout} />
            </div>
          </nav>
        </>
      )}
    </div>
  );
}
