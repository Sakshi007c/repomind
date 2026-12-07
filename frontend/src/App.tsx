import { Routes, Route, Navigate } from "react-router-dom";
import Landing from "@/pages/Landing";
import Auth from "@/pages/Auth";
import Repos from "@/pages/Repos";
import RepoLayout from "@/pages/RepoLayout";
import Ask from "@/pages/repo/Ask";
import Code from "@/pages/repo/Code";
import Memories from "@/pages/repo/Memories";
import Mcp from "@/pages/repo/Mcp";
import AppLayout from "@/components/AppLayout";
import ProtectedRoute from "@/components/ProtectedRoute";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Auth />} />

      <Route
        path="/app"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Repos />} />
        <Route path="repos/:repoId" element={<RepoLayout />}>
          <Route index element={<Navigate to="ask" replace />} />
          <Route path="ask" element={<Ask />} />
          <Route path="code" element={<Code />} />
          <Route path="memories" element={<Memories />} />
          <Route path="mcp" element={<Mcp />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
