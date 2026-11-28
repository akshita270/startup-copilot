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
            style: {
              background: "#16161f",
              color: "#f1f0ff",
              border: "1px solid #2a2a3a",
              borderRadius: "10px",
              fontSize: "14px",
            },
            success: { iconTheme: { primary: "#10b981", secondary: "#0a0a0f" } },
            error:   { iconTheme: { primary: "#ef4444", secondary: "#0a0a0f" } },
          }}
        />
      </AuthProvider>
    </BrowserRouter>
  );
}
