import { useState, type FormEvent } from "react";
import { ArrowUp, ShieldCheck } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useAsk, useQueryHistory } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Button, EmptyState, Spinner, Textarea, cn } from "@/components/ui";
import AnswerView from "@/components/AnswerView";
import { relativeTime } from "@/lib/format";

export default function Ask() {
  const { repo } = useRepoContext();
  const toast = useToast();
  const ask = useAsk(repo.id);
  const history = useQueryHistory(repo.id);
  const [question, setQuestion] = useState("");

  const ready = repo.status === "ready";

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (question.trim().length < 3) return;
    try {
      await ask.mutateAsync(question.trim());
    } catch (err) {
      toast.error(apiErrorMessage(err, "Query failed"));
    }
  }

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_17rem]">
      <div className="min-w-0 space-y-6">
        <form onSubmit={onSubmit} className="rounded border border-line-strong bg-paper-field focus-within:border-pine focus-within:ring-2 focus-within:ring-pine/25">
          <label htmlFor="question" className="sr-only">
            Question about {repo.name}
          </label>
          <div className="grid grid-cols-[2.75rem_1fr] sm:grid-cols-[4rem_1fr]">
            <div className="border-r border-margin/70 pt-3 text-center">
              <span className="condensed text-2xl font-extrabold text-pine" aria-hidden>
                Q.
              </span>
            </div>
            <Textarea
              id="question"
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                ready
                  ? "Ask about this codebase, e.g. How does with_metaclass work?"
                  : "Questions open once indexing finishes."
              }
              disabled={!ready || ask.isPending}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) onSubmit(e);
              }}
              className="resize-y border-0 bg-transparent px-4 py-3 focus:ring-0 hover:border-0 disabled:bg-transparent"
            />
          </div>
          <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-2.5">
            <span className="text-sm text-ink-muted">
              <kbd className="rounded-sm border border-line-strong bg-paper-raised px-1 font-sans text-xs">Ctrl</kbd>{" "}
              +{" "}
              <kbd className="rounded-sm border border-line-strong bg-paper-raised px-1 font-sans text-xs">Enter</kbd>{" "}
              to send
            </span>
            <Button type="submit" size="sm" loading={ask.isPending} disabled={!ready || question.trim().length < 3}>
              {!ask.isPending && <ArrowUp className="h-4 w-4" />}
              Ask
            </Button>
          </div>
        </form>

        {ask.isPending && (
          <div role="status" className="flex items-center gap-2 text-sm text-ink-soft">
            <Spinner className="h-4 w-4" /> Retrieving context, writing the answer, checking each citation…
          </div>
        )}

        {ask.data && !ask.isPending && <AnswerView answer={ask.data} />}

        {!ask.data && !ask.isPending && (
          <EmptyState
            icon={ShieldCheck}
            title="Every citation is checked before you see it"
            body="Answers cite file:line ranges. Each one is marked verified, unverified or hallucinated against the indexed source, and team memories are shown separately from file citations."
          />
        )}
      </div>

      <aside aria-labelledby="history-title">
        <h2 id="history-title" className="semi-condensed mb-3 border-b border-line pb-2 text-base font-bold text-ink">
          Recent questions
        </h2>
        {history.isLoading && <Spinner className="h-4 w-4" />}
        {history.data && history.data.length === 0 && (
          <p className="text-sm text-ink-muted">Your team's questions on this repo will appear here.</p>
        )}
        <ul className="divide-y divide-line">
          {history.data?.map((q) => {
            const pct = Math.round(q.verified_ratio * 100);
            return (
              <li key={q.id}>
                <button
                  type="button"
                  onClick={() => setQuestion(q.question)}
                  className="block w-full rounded px-2 py-2.5 text-left hover:bg-paper-sunk"
                >
                  <p className="line-clamp-2 text-sm text-ink">{q.question}</p>
                  <p className="nums mt-1 text-xs text-ink-muted">
                    <span
                      className={cn(
                        "font-semibold",
                        pct === 100 ? "text-stamp" : pct > 0 ? "text-caution" : "text-margin-ink",
                      )}
                    >
                      {pct}% verified
                    </span>{" "}
                    · {relativeTime(q.created_at)}
                  </p>
                </button>
              </li>
            );
          })}
        </ul>
      </aside>
    </div>
  );
}
