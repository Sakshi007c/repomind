import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { LogOut } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { HeaderCell, PadHeader, headerItem } from "@/components/PadHeader";

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="pad-grid flex min-h-full flex-col">
      <PadHeader home="/app">
        <NavLink to="/app" end className={({ isActive }) => headerItem({ active: isActive, hideOnMobile: true })}>
          Repositories
        </NavLink>
        {user?.email && (
          <HeaderCell hideOnMobile className="max-w-[16rem] font-normal text-ink-soft">
            <span className="truncate">{user.email}</span>
          </HeaderCell>
        )}
        <button
          type="button"
          onClick={() => {
            logout();
            navigate("/login");
          }}
          className={headerItem()}
        >
          <LogOut className="h-4 w-4" aria-hidden />
          Sign out
        </button>
      </PadHeader>

      <main className="relative mx-auto w-full max-w-6xl flex-1 py-8 pl-9 pr-5 sm:py-10 sm:pl-14 sm:pr-8">
        {/* The pad's red margin rule, at the content's left edge. */}
        <div aria-hidden className="pointer-events-none absolute bottom-0 top-0 left-5 w-px bg-margin/60 sm:left-8" />
        <Outlet />
      </main>
    </div>
  );
}
