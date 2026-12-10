import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "@/lib/auth";
import { apiErrorMessage } from "@/lib/api";
import { Button, Input, Label, Notice } from "@/components/ui";
import { PadHeader, headerItem } from "@/components/PadHeader";

export default function Auth() {
  const { isAuthed, login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from ?? "/app";

  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (isAuthed) return <Navigate to={from} replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(email, password, displayName);
      navigate(from, { replace: true });
    } catch (err) {
      setError(apiErrorMessage(err, "Authentication failed"));
    } finally {
      setBusy(false);
    }
  }

  const isLogin = mode === "login";

  return (
    <div className="pad-grid flex min-h-full flex-col">
      <PadHeader home="/">
        <Link to="/" className={headerItem()}>
          Back to site
        </Link>
      </PadHeader>

      <main className="flex flex-1 items-start justify-center px-5 py-14 sm:py-20">
        <div className="w-full max-w-[26rem] rounded border border-line bg-paper-raised px-7 py-8 shadow-[0_10px_30px_-18px_rgba(27,40,32,0.35)]">
          <h1 className="condensed text-4xl font-extrabold leading-none text-ink">
            {isLogin ? "Sign in" : "Create an account"}
          </h1>
          <p className="mt-3 text-sm text-ink-soft">
            {isLogin
              ? "Pick up where your team left off."
              : "Index a repository and give your agents a shared memory."}
          </p>

          <form onSubmit={onSubmit} className="mt-7 space-y-4">
            {!isLogin && (
              <div>
                <Label htmlFor="name">Display name (optional)</Label>
                <Input
                  id="name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="Ada Lovelace"
                  autoComplete="name"
                />
              </div>
            )}
            <div>
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                autoComplete="email"
              />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                required
                minLength={isLogin ? undefined : 8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={isLogin ? "Your password" : "At least 8 characters"}
                autoComplete={isLogin ? "current-password" : "new-password"}
              />
            </div>

            {error && <Notice tone="error">{error}</Notice>}

            <Button type="submit" className="w-full" loading={busy}>
              {isLogin ? "Sign in" : "Create account"}
            </Button>
          </form>

          <p className="mt-6 border-t border-line pt-5 text-sm text-ink-soft">
            {isLogin ? "New to RepoMind?" : "Already have an account?"}{" "}
            <button
              type="button"
              className="font-semibold text-pine underline decoration-pine/40 hover:decoration-pine"
              onClick={() => {
                setMode(isLogin ? "register" : "login");
                setError(null);
              }}
            >
              {isLogin ? "Create an account" : "Sign in instead"}
            </button>
          </p>
        </div>
      </main>
    </div>
  );
}
