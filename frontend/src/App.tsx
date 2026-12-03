import { Link, Navigate, Outlet, Route, Routes, useLocation } from "react-router";
import { LandingPage } from "./pages/Landing";
import { Layout } from "./components/Layout";
import { ErrorNote } from "./components/ui";
import { useMe } from "./lib/auth";
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage } from "./pages/Auth";
import { CalendarPage } from "./pages/Calendar";
import { JobsPage, PostsPage } from "./pages/Career";
import { DashboardPage } from "./pages/Dashboard";
import { GoalsPage } from "./pages/Goals";
import { JournalPage } from "./pages/Journal";
import { CoursePage, LibraryPage, VideoPage } from "./pages/Library";
import { MapViewPage, MapsPage } from "./pages/Maps";
import { NotebookPage } from "./pages/Notebook";
import { NotionImportPage } from "./pages/NotionImport";
import { PerformancePage } from "./pages/Performance";
import { PlanPage } from "./pages/Plan";
import { SchedulePage } from "./pages/Schedule";
import { ProfilePage } from "./pages/Profile";
import { ProjectDetailPage } from "./pages/ProjectDetail";
import { ProjectsPage } from "./pages/Projects";
import { RoadmapsPage } from "./pages/Roadmaps";
import { SettingsPage } from "./pages/Settings";
import { StudiesPage } from "./pages/Studies";
import { TasksPage } from "./pages/Tasks";

function Protected() {
  const me = useMe();
  const location = useLocation();
  if (me.isPending) return <p className="p-8 text-muted">Carregando...</p>;
  // Visitantes veem a página de apresentação no endereço inicial.
  if (me.data === null && location.pathname === "/") return <LandingPage />;
  if (me.isError) {
    return (
      <div className="mx-auto max-w-md p-8">
        <ErrorNote error={me.error} />
      </div>
    );
  }
  return me.data ? <Outlet /> : <Navigate to="/entrar" replace />;
}

function PublicOnly() {
  const me = useMe();
  if (me.isPending) return <p className="p-8 text-muted">Carregando...</p>;
  return me.data ? <Navigate to="/" replace /> : <Outlet />;
}

function NotFound() {
  return (
    <div className="py-16 text-center">
      <h1 className="font-serif text-3xl">Página não encontrada</h1>
      <Link to="/" className="mt-3 inline-block text-accent-ink underline">
        Voltar ao Dashboard
      </Link>
    </div>
  );
}

export function App() {
  return (
    <Routes>
      <Route element={<PublicOnly />}>
        <Route path="/entrar" element={<LoginPage />} />
        <Route path="/cadastro" element={<RegisterPage />} />
        <Route path="/recuperar-senha" element={<ForgotPasswordPage />} />
      </Route>
      <Route path="/redefinir-senha" element={<ResetPasswordPage />} />
      <Route element={<Protected />}>
        <Route element={<Layout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/diario" element={<JournalPage />} />
          <Route path="/aulas" element={<LibraryPage />} />
          <Route path="/cronograma" element={<SchedulePage />} />
          <Route path="/desempenho" element={<PerformancePage />} />
          <Route path="/aulas/curso/:id" element={<CoursePage />} />
          <Route path="/aulas/curso/:courseId/video/:videoId" element={<VideoPage />} />
          <Route path="/estudos" element={<StudiesPage />} />
          <Route path="/caderno" element={<NotebookPage />} />
          <Route path="/caderno/:id" element={<NotebookPage />} />
          <Route path="/importar/notion" element={<NotionImportPage />} />
          <Route path="/roadmaps" element={<MapsPage />} />
          <Route path="/roadmaps/mapa/:id" element={<MapViewPage />} />
          <Route path="/roadmaps/listas" element={<RoadmapsPage />} />
          <Route path="/projetos" element={<ProjectsPage />} />
          <Route path="/projetos/:id" element={<ProjectDetailPage />} />
          <Route path="/tarefas" element={<TasksPage />} />
          <Route path="/metas" element={<GoalsPage />} />
          <Route path="/plano" element={<PlanPage />} />
          <Route path="/calendario" element={<CalendarPage />} />
          <Route path="/posts" element={<PostsPage />} />
          <Route path="/vagas" element={<JobsPage />} />
          <Route path="/perfil" element={<ProfilePage />} />
          <Route path="/configuracoes" element={<SettingsPage />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  );
}
