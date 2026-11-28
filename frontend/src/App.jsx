import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "react-hot-toast";

import { AuthProvider } from "./contexts/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import AdminRoute from "./components/AdminRoute";

import Navbar from "./components/Navbar";
import LoginPage from "./pages/LoginPage";
import HomePage from "./pages/HomePage";
import PipelinePage from "./pages/PipelinePage";
import ResultsPage from "./pages/ResultsPage";
import HistoryPage from "./pages/HistoryPage";
import RunDetailPage from "./pages/RunDetailPage";
import EvalsPage from "./pages/EvalsPage";

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* ── Public ─────────────────────────────────────── */}
          <Route path="/login" element={<LoginPage />} />

          {/* ── Protected (all other routes) ──────────────── */}
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
                  <Navbar />
                  <main style={{ flex: 1 }}>
                    <Routes>
                      <Route path="/"               element={<HomePage />}     />
                      <Route path="/pipeline"       element={<PipelinePage />} />
                      <Route path="/results/:runId" element={<ResultsPage />}  />
                      <Route path="/history"        element={<HistoryPage />}  />
                      <Route path="/history/:runId" element={<RunDetailPage />} />
                      <Route path="/evals" element={<AdminRoute><EvalsPage /></AdminRoute>} />
                    </Routes>
                  </main>
                </div>
              </ProtectedRoute>
            }
          />
        </Routes>

        {/* Toaster outside ProtectedRoute so toasts appear on /login too */}
        <Toaster
          position="bottom-right"
          toastOptions={{
            className: "toaster",
            style: {
              background: "var(--bg-card)",
              color: "var(--text-primary)",
              border: "1px solid var(--border)",
              borderRadius: "10px",
              fontSize: "14px",
              boxShadow: "var(--shadow-hover)",
            },
            success: { iconTheme: { primary: "#6366f1", secondary: "transparent" } },
            error:   { iconTheme: { primary: "#ef4444", secondary: "transparent" } },
          }}
        />
      </AuthProvider>
    </BrowserRouter>
  );
}
