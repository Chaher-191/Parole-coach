import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BookOpen,
  Dumbbell,
  History,
  LayoutDashboard,
  LineChart,
  LogOut,
  Menu,
  MessagesSquare,
  Settings,
  X,
} from "lucide-react";
import { useAuth } from "../lib/auth";
import { Alert, cx } from "./ui";

export const NAV = [
  { to: "/", label: "Tableau de bord", short: "Accueil", icon: LayoutDashboard, mobile: true },
  { to: "/coach", label: "Coach IA", short: "Coach", icon: MessagesSquare, mobile: true },
  { to: "/exercices", label: "Exercices", short: "Exercices", icon: Dumbbell, mobile: true },
  { to: "/vocabulaire", label: "Vocabulaire", short: "Mots", icon: BookOpen, mobile: true },
  { to: "/historique", label: "Historique", short: "Historique", icon: History, mobile: false },
  { to: "/progression", label: "Progression", short: "Progrès", icon: LineChart, mobile: true },
  { to: "/parametres", label: "Paramètres", short: "Réglages", icon: Settings, mobile: false },
];

function Brand() {
  return (
    <div className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="size-8" />
      <div className="leading-tight">
        <p className="font-semibold">Parole</p>
        <p className="text-xs text-muted">Coach de communication</p>
      </div>
    </div>
  );
}

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <ul className="flex flex-col gap-1">
      {NAV.map(({ to, label, icon: Icon }) => (
        <li key={to}>
          <NavLink
            to={to}
            end={to === "/"}
            onClick={onNavigate}
            className={({ isActive }) =>
              cx(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] transition-colors",
                isActive ? "bg-accent-soft font-medium text-accent" : "text-ink hover:bg-surface-2",
              )
            }
          >
            <Icon className="size-[18px]" aria-hidden />
            {label}
          </NavLink>
        </li>
      ))}
    </ul>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  useEffect(() => setOpen(false), [location.pathname]);

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <a href="#contenu" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-surface focus:px-3 focus:py-2">
        Aller au contenu
      </a>

      {/* Barre latérale (ordinateur) */}
      <div className="hidden border-r border-line bg-surface lg:block">
      <aside className="sticky top-0 flex h-screen flex-col px-4 py-5">
        <Brand />
        <nav aria-label="Navigation principale" className="mt-8 flex-1">
          <NavItems />
        </nav>
        <div className="border-t border-line pt-4">
          <p className="truncate px-3 text-sm font-medium">{user?.display_name}</p>
          <p className="truncate px-3 text-xs text-muted">{user?.is_demo ? "Compte de démonstration" : user?.email}</p>
          <button onClick={logout} className="mt-2 flex w-full items-center gap-3 rounded-xl px-3 py-2 text-sm text-muted hover:bg-surface-2">
            <LogOut className="size-4" aria-hidden /> {user?.is_demo ? "Quitter la démo" : "Se déconnecter"}
          </button>
        </div>
      </aside>
      </div>

      {/* En-tête (mobile) */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-surface/90 px-4 py-3 backdrop-blur lg:hidden">
        <Brand />
        <button className="grid size-10 place-items-center rounded-xl hover:bg-surface-2" aria-label="Ouvrir le menu" aria-expanded={open} onClick={() => setOpen(true)}>
          <Menu className="size-5" aria-hidden />
        </button>
      </header>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Menu">
          <div className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <div className="animate-in absolute right-0 top-0 flex h-full w-72 flex-col bg-surface p-4">
            <div className="mb-6 flex items-center justify-between">
              <Brand />
              <button className="grid size-10 place-items-center rounded-xl hover:bg-surface-2" aria-label="Fermer le menu" onClick={() => setOpen(false)}>
                <X className="size-5" aria-hidden />
              </button>
            </div>
            <nav aria-label="Navigation principale" className="flex-1">
              <NavItems onNavigate={() => setOpen(false)} />
            </nav>
            <button onClick={logout} className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-muted hover:bg-surface-2">
              <LogOut className="size-4" aria-hidden /> {user?.is_demo ? "Quitter la démo" : "Se déconnecter"}
            </button>
          </div>
        </div>
      )}

      <main id="contenu" className="min-w-0 px-4 pb-28 pt-5 sm:px-6 lg:px-10 lg:pb-12 lg:pt-8">
        <div className="mx-auto max-w-5xl">
          {user?.is_demo && (
            <div className="mb-5">
              <Alert tone="demo" title="Mode démonstration">
                Les séances, analyses et statistiques affichées sont <strong>fictives</strong> et servent à découvrir l'interface. Ce compte temporaire est
                séparé des comptes réels et sera supprimé automatiquement.
              </Alert>
            </div>
          )}
          <Outlet />
        </div>
      </main>

      {/* Barre d'onglets (mobile) */}
      <nav aria-label="Navigation rapide" className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
        <ul className="grid grid-cols-5">
          {NAV.filter((n) => n.mobile).map(({ to, short, icon: Icon }) => (
            <li key={to}>
              <NavLink
                to={to}
                end={to === "/"}
                className={({ isActive }) => cx("flex flex-col items-center gap-0.5 py-2 text-[11px]", isActive ? "text-accent font-medium" : "text-muted")}
              >
                <Icon className="size-5" aria-hidden />
                {short}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  );
}
