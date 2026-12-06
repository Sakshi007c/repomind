import { Routes, Route } from "react-router-dom";
import Landing from "@/pages/Landing";

/**
 * Router. Auth + dashboard routes are wired in M5; this skeleton
 * renders the landing page so the app is presentable from M1.
 */
export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="*" element={<Landing />} />
    </Routes>
  );
}
