import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { Button, Input, cn } from "@/components/ui";

/**
 * The landing page's working action: paste a repo URL, land in the app with
 * the connect form already filled in (sign-in first if needed).
 */
export default function IndexRepoForm({ id, className }: { id: string; className?: string }) {
  const navigate = useNavigate();
  const [url, setUrl] = useState("");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const value = url.trim();
    navigate(value ? `/app?repo=${encodeURIComponent(value)}` : "/app");
  }

  return (
    <form onSubmit={onSubmit} className={cn("w-full max-w-2xl", className)}>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-ink-soft">
        Public Git repository URL
      </label>
      <div className="flex flex-col gap-2 sm:flex-row">
        <Input
          id={id}
          type="url"
          inputMode="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://github.com/your-org/your-repo"
          className="h-12 font-mono text-sm"
        />
        <Button type="submit" className="h-12 px-5">
          Index repo
          <ArrowRight className="h-4 w-4" />
        </Button>
      </div>
    </form>
  );
}
