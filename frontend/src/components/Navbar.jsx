import { useState, useEffect } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Zap, History, Home, LogOut, BarChart2, Sun, Moon } from "lucide-react";
import toast from "react-hot-toast";
import { useAuth } from "../contexts/AuthContext";
import styles from "./Navbar.module.css";

export default function Navbar() {
  const { pathname } = useLocation();
  const navigate     = useNavigate();
  const { user, signOut } = useAuth();

  const [theme, setTheme] = useState(() => {
    try { return localStorage.getItem("theme") || "light"; } catch { return "light"; }
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try { localStorage.setItem("theme", theme); } catch {}
  }, [theme]);

  const toggleTheme = () => setTheme(t => t === "dark" ? "light" : "dark");

  const adminEmails = (import.meta.env.VITE_ADMIN_EMAILS || "").split(",").map(e => e.trim().toLowerCase());
  const isAdmin = user?.email && adminEmails.includes(user.email.toLowerCase());

  const links = [
    { to: "/",        label: "Home",    Icon: Home    },
    { to: "/history", label: "History", Icon: History },
    ...(isAdmin ? [{ to: "/evals", label: "Evals", Icon: BarChart2 }] : []),
  ];

  const handleLogout = async () => {
    try {
      await signOut();
      toast.success("Signed out");
      navigate("/login");
    } catch (err) {
      toast.error(err.message || "Failed to sign out");
    }
  };

  const avatarLetter = user?.email?.charAt(0).toUpperCase() ?? "?";

  return (
    <nav className={styles.nav}>
      <div className={styles.inner}>
        {/* Logo */}
        <Link to="/" className={styles.logo}>
          <div className={styles.logoIcon}>
            <Zap size={16} fill="white" />
          </div>
          <span className={styles.logoText}>StartupAI</span>
          <span className={styles.logoBadge}>Beta</span>
        </Link>

        {/* Nav links */}
        <div className={styles.links}>
          {links.map(({ to, label, Icon }) => (
            <Link
              key={to}
              to={to}
              className={`${styles.link} ${pathname === to ? styles.active : ""}`}
            >
              <Icon size={15} />
              <span>{label}</span>
            </Link>
          ))}
        </div>

        {/* Right side */}
        <div className={styles.rightGroup}>
          <Link to="/" className={`btn-primary ${styles.newBtn}`}>
            <Zap size={14} />
            <span>New Blueprint</span>
          </Link>

          {/* Theme toggle */}
          <button className={styles.themeBtn} onClick={toggleTheme} title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}>
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>

          {/* User avatar */}
          <div className={styles.avatar} title={user?.email}>
            {avatarLetter}
          </div>

          {/* Logout */}
          <button className={styles.logoutBtn} onClick={handleLogout} title="Sign out">
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </nav>
  );
}
