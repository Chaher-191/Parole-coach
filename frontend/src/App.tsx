import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import { Spinner } from "./components/ui";
import { AuthProvider, useAuth } from "./lib/auth";
import AuthPage from "./pages/AuthPage";

const DashboardPage = lazy(() => import("./pages/DashboardPage"));
const CoachPage = lazy(() => import("./pages/CoachPage"));
const ExercisesPage = lazy(() => import("./pages/ExercisesPage"));
const VocabularyPage = lazy(() => import("./pages/VocabularyPage"));
const HistoryPage = lazy(() => import("./pages/HistoryPage"));
const SessionPage = lazy(() => import("./pages/SessionPage"));
const ProgressPage = lazy(() => import("./pages/ProgressPage"));
const SettingsPage = lazy(() => import("./pages/SettingsPage"));

function Gate() {
  const { user, ready } = useAuth();
  if (!ready) return <Spinner />;
  if (!user) return <AuthPage />;
  return (
    <Suspense fallback={<Spinner />}>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="coach" element={<CoachPage />} />
          <Route path="exercices" element={<ExercisesPage />} />
          <Route path="vocabulaire" element={<VocabularyPage />} />
          <Route path="historique" element={<HistoryPage />} />
          <Route path="historique/:id" element={<SessionPage />} />
          <Route path="progression" element={<ProgressPage />} />
          <Route path="parametres" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </Suspense>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Gate />
      </BrowserRouter>
    </AuthProvider>
  );
}
