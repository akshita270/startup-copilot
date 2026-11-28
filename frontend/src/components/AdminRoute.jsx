import { Link } from "react-router-dom";
import { ShieldOff } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";

const ADMIN_EMAILS = (import.meta.env.VITE_ADMIN_EMAILS || "").split(",").map(e => e.trim().toLowerCase());

export default function AdminRoute({ children }) {
  const { user } = useAuth();
  const isAdmin = user?.email && ADMIN_EMAILS.includes(user.email.toLowerCase());
  if (!isAdmin) {
    return (
      <div style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        minHeight: "60vh",
        gap: "1rem",
        color: "#888",
        textAlign: "center",
        padding: "2rem",
      }}>
        <ShieldOff size={48} style={{ color: "#3a3a5a" }} />
        <h2 style={{ color: "#f1f0ff", margin: 0, fontSize: "1.5rem" }}>Admin Only</h2>
        <p style={{ margin: 0, maxWidth: 320 }}>
          This page is restricted to administrators. If you think this is a mistake, contact the team.
        </p>
        <Link to="/" style={{ color: "#7C3AED", textDecoration: "none", marginTop: "0.5rem" }}>
          ← Back to Home
        </Link>
      </div>
    );
  }
  return children;
}
