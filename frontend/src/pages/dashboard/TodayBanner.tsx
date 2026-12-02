import { ArrowRight, Check, ExternalLink, Plus, Timer } from "lucide-react";
import { Link } from "react-router";
import { Ring } from "../../components/Charts";
import { Button, DotLoader, useAction } from "../../components/ui";
import { api } from "../../lib/api";
import type { NextContent } from "../../lib/dashboard";

/** Placa de abertura do Início, com parafusos nos cantos: o conteúdo de hoje. */
function Shell({ children }: { children: React.ReactNode }) {
  return (
    <section aria-labelledby="hoje-titulo" className="card screws px-8 py-9 sm:px-14 sm:py-12">
      {children}
    </section>
  );
}

export function TodayBanner({
  firstName,
  next,
  hasPaths,
  loading,
  onRegister,
}: {
  firstName: string;
  next: NextContent | null;
  hasPaths: boolean;
  loading: boolean;
  onRegister: () => void;
}) {
  const complete = useAction((itemId: number) => api.patch(`/learning-items/${itemId}`, { completed: true }));
  const heading = (
    <>
      <p className="tag text-faint">Olá, {firstName}</p>
      <h1 id="hoje-titulo" className="font-serif mt-2 text-[40px] leading-[1] sm:text-[56px]">
        Hoje é dia de aprender:
      </h1>
    </>
  );

  if (loading) {
    return (
      <Shell>
        {heading}
        <DotLoader />
      </Shell>
    );
  }

  if (!next) {
    return (
      <Shell>
        {heading}
        <p className="font-serif mt-3 max-w-[18ch] text-[44px] italic leading-[1] text-accent-ink sm:text-[68px]">{hasPaths ? "Tudo em dia por aqui." : "Seu primeiro objetivo."}</p>
        <p className="mt-4 max-w-[58ch] text-[15px] text-muted">
          {hasPaths
            ? "Você concluiu todos os conteúdos dos seus roadmaps. Que tal definir o próximo objetivo de aprendizagem?"
            : "Monte um roadmap com etapas e conteúdos, ou importe um CSV. O próximo conteúdo a estudar aparece aqui todos os dias."}
        </p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Link to="/roadmaps" className="btn btn-primary !min-h-11">
            <Plus size={16} /> {hasPaths ? "Criar novo roadmap" : "Criar meu roadmap"}
          </Link>
          <Link to="/metas" className="btn !min-h-11">
            Definir uma meta
          </Link>
        </div>
      </Shell>
    );
  }

  const { path, stage, stageIndex, item } = next;
  const position = stage.items.indexOf(item) + 1;
  const description = item.notes?.trim() || `Conteúdo ${position} de ${stage.items.length} da etapa “${stage.title}”.`;
  return (
    <Shell>
      <div className="flex flex-col gap-10 md:flex-row md:items-center md:justify-between">
        <div className="min-w-0 flex-1">
          {heading}
          <p className="font-serif mt-3 max-w-[18ch] text-[46px] italic leading-[1] text-accent-ink [overflow-wrap:anywhere] sm:text-[72px] xl:text-[84px]">{item.title}</p>
          <p className="mt-4 max-w-[60ch] whitespace-pre-line text-[15px] text-muted [overflow-wrap:anywhere] line-clamp-3">{description}</p>
          <p className="tag mt-4 flex flex-wrap items-center gap-x-2 gap-y-1 text-faint">
            <span className="text-ink">{path.title}</span>
            <span aria-hidden="true">/</span>
            <span>
              etapa {stageIndex + 1} de {path.stages.length}: {stage.title}
            </span>
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to={`/roadmaps/listas?trilha=${path.id}`} className="btn btn-primary !min-h-11 w-full sm:w-auto">
              Continuar aprendizado <ArrowRight size={16} />
            </Link>
            {item.url && (
              <a href={item.url} target="_blank" rel="noreferrer noopener" className="btn !min-h-11 w-full sm:w-auto">
                Abrir material <ExternalLink size={14} />
              </a>
            )}
            <Button className="!min-h-11 w-full sm:w-auto" onClick={() => complete.mutate(item.id)} disabled={complete.isPending} keys="Alt+C">
              <Check size={15} /> {complete.isPending ? "Salvando..." : "Marcar como concluído"}
            </Button>
            <Button className="!min-h-11 w-full sm:w-auto" onClick={onRegister} keys="Alt+R">
              <Timer size={15} /> Registrar estudo
            </Button>
          </div>
        </div>
        <div className="flex items-center gap-5 self-start md:flex-col md:self-center">
          <Ring value={path.progress_percent} size={160} stroke={14} label={`Progresso do roadmap ${path.title}`}>
            <span>
              <span className="num block text-[28px] font-semibold leading-none">{path.progress_percent}%</span>
              <span className="tag mt-1 block text-faint">do roadmap</span>
            </span>
          </Ring>
          <p className="max-w-[18ch] text-[13px] text-muted md:text-center">
            {path.completed_items} de {path.total_items} conteúdos concluídos
          </p>
        </div>
      </div>
    </Shell>
  );
}
