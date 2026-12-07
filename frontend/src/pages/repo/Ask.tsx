import { useState, type FormEvent } from "react";
import { History, Send, Sparkles } from "lucide-react";
import { useRepoContext } from "@/pages/RepoLayout";
import { useAsk, useQueryHistory } from "@/lib/hooks";
import { apiErrorMessage } from "@/lib/api";
import { useToast } from "@/components/toast";
import { Button, Card, EmptyState, Spinner, Textarea } from "@/components/ui";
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
    <div className="grid gap-6 lg:grid-cols-[1fr_280px]">
      <div className="space-y-6">
        <form onSubmit={onSubmit}>
          <Card className="p-4">
            <Textarea
              rows={3}
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder={
                ready
                  ? "Ask anything about this codebase — e.g. How does with_metaclass work?"
                  : "Repository is still indexing…"
              }
              disabled={!ready || ask.isPending}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) onSubmit(e);
              }}
            />
            <div className="mt-3 flex items-center justify-between">
              <span className="text-xs text-slate-500">⌘/Ctrl + Enter to send</span>
              <Button type="submit" loading={ask.isPending} disabled={!ready}>
                <Send className="h-4 w-4" />
                Ask
              </Button>
            </div>
          </Card>
        </form>

        {ask.isPending && (
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Spinner className="h-4 w-4" /> Retrieving, synthesizing and verifying citations…
          </div>
        )}

        {ask.data && !ask.isPending && <AnswerView answer={ask.data} />}

        {!ask.data && !ask.isPending && (
          <EmptyState
            icon={Sparkles}
            title="Grounded answers with verified citations"
            body="Every answer cites file:line and is checked against the source. Team memory is merged in as a separate high-trust layer."
          />
        )}
      </div>

      <aside>
        <h3 className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-300">
          <History className="h-4 w-4" /> Recent questions
        </h3>
        {history.isLoading && <Spinner className="h-4 w-4" />}
        {history.data && history.data.length === 0 && (
          <p className="text-xs text-slate-500">No questions yet.</p>
        )}
        <div className="space-y-2">
          {history.data?.map((q) => (
            <button
              key={q.id}
              onClick={() => setQuestion(q.question)}
              className="block w-full rounded-lg border border-ink-800 bg-ink-900 p-3 text-left hover:border-ink-600"
            >
              <p className="line-clamp-2 text-xs text-slate-300">{q.question}</p>
              <p className="mt-1 text-[11px] text-slate-500">
                {Math.round(q.verified_ratio * 100)}% verified · {relativeTime(q.created_at)}
              </p>
            </button>
          ))}
        </div>
      </aside>
    </div>
  );
}
