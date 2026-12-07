import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type {
  Answer,
  ApiTokenCreated,
  ApiTokenRow,
  Memory,
  MemoryHit,
  QueryLog,
  RelatedEdge,
  Repo,
  SymbolDetail,
  SymbolSummary,
} from "@/lib/types";

const ACTIVE_STATES = new Set(["queued", "cloning", "parsing", "embedding"]);

// --- Repositories ---

export function useRepos() {
  return useQuery({
    queryKey: ["repos"],
    queryFn: async () => (await api.get<Repo[]>("/repos")).data,
  });
}

export function useRepo(repoId: string | undefined) {
  return useQuery({
    queryKey: ["repo", repoId],
    enabled: !!repoId,
    queryFn: async () => (await api.get<Repo>(`/repos/${repoId}`)).data,
    // Poll while the repo is still being indexed.
    refetchInterval: (query) =>
      query.state.data && ACTIVE_STATES.has(query.state.data.status) ? 2000 : false,
  });
}

export function useCreateRepo() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: { remote_url: string; branch?: string | null }) =>
      (await api.post<Repo>("/repos", body)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["repos"] }),
  });
}

export function useDeleteRepo() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (repoId: string) => {
      await api.delete(`/repos/${repoId}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["repos"] }),
  });
}

export function useReindexRepo() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (repoId: string) =>
      (await api.post<Repo>(`/repos/${repoId}/reindex`)).data,
    onSuccess: (_d, repoId) => {
      qc.invalidateQueries({ queryKey: ["repos"] });
      qc.invalidateQueries({ queryKey: ["repo", repoId] });
    },
  });
}

// --- Query / Q&A ---

export function useAsk(repoId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (question: string) =>
      (await api.post<Answer>(`/repos/${repoId}/query`, { question })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["queries", repoId] }),
  });
}

export function useQueryHistory(repoId: string) {
  return useQuery({
    queryKey: ["queries", repoId],
    queryFn: async () => (await api.get<QueryLog[]>(`/repos/${repoId}/queries`)).data,
  });
}

// --- Symbols / code graph ---

export function useSymbols(repoId: string, q: string, kind?: string) {
  return useQuery({
    queryKey: ["symbols", repoId, q, kind ?? ""],
    queryFn: async () =>
      (
        await api.get<SymbolSummary[]>(`/repos/${repoId}/symbols`, {
          params: { q: q || undefined, kind: kind || undefined, limit: 50 },
        })
      ).data,
  });
}

export function useSymbol(repoId: string, symbolId: string | undefined) {
  return useQuery({
    queryKey: ["symbol", repoId, symbolId],
    enabled: !!symbolId,
    queryFn: async () =>
      (await api.get<SymbolDetail>(`/repos/${repoId}/symbols/${symbolId}`)).data,
  });
}

export function useRelated(repoId: string, symbolId: string | undefined) {
  return useQuery({
    queryKey: ["related", repoId, symbolId],
    enabled: !!symbolId,
    queryFn: async () =>
      (await api.get<RelatedEdge[]>(`/repos/${repoId}/symbols/${symbolId}/related`)).data,
  });
}

// --- Memories ---

export function useMemories(repoId: string) {
  return useQuery({
    queryKey: ["memories", repoId],
    queryFn: async () => (await api.get<Memory[]>(`/repos/${repoId}/memories`)).data,
  });
}

export interface MemoryCreate {
  title: string;
  body: string;
  tags?: string[];
  anchor_path?: string | null;
}

export function useCreateMemory(repoId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (body: MemoryCreate) =>
      (await api.post<Memory>(`/repos/${repoId}/memories`, body)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["memories", repoId] }),
  });
}

export function useDeleteMemory(repoId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (memoryId: string) => {
      await api.delete(`/repos/${repoId}/memories/${memoryId}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["memories", repoId] }),
  });
}

export function useSearchMemories(repoId: string) {
  return useMutation({
    mutationFn: async (query: string) =>
      (await api.post<MemoryHit[]>(`/repos/${repoId}/memories/search`, { query, limit: 10 }))
        .data,
  });
}

// --- MCP API tokens ---

export function useTokens(repoId: string) {
  return useQuery({
    queryKey: ["tokens", repoId],
    queryFn: async () => (await api.get<ApiTokenRow[]>(`/repos/${repoId}/tokens`)).data,
  });
}

export function useCreateToken(repoId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (name: string) =>
      (await api.post<ApiTokenCreated>(`/repos/${repoId}/tokens`, { name })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tokens", repoId] }),
  });
}

export function useRevokeToken(repoId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (tokenId: string) => {
      await api.delete(`/repos/${repoId}/tokens/${tokenId}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tokens", repoId] }),
  });
}
