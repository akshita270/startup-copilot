import { Link, useLocation, useNavigate } from "react-router-dom";
import { Zap, History, Home, LogOut, BarChart2 } from "lucide-react";
import toast from "react-hot-toast";
import { useAuth } from "../contexts/AuthContext";
import styles from "./Navbar.module.css";

export default function Navbar() {
  const { pathname } = useLocation();
  const navigate     = useNavigate();
  const { user, signOut } = useAuth();

  const adminEmails = (import.meta.env.VITE_ADMIN_EMAILS || "").split(",").map(e => e.trim().toLowerCase());
  const isAdmin = user?.email && adminEmails.includes(user.email.toLowerCase());

  const links = [
    { to: "/",        label: "Home",    Icon: Home      },
    { to: "/history", label: "History", Icon: History   },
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

  // Avatar initials from email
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
              {label}
            </Link>
          ))}
        </div>

        {/* Right side: CTA + avatar + logout */}
        <div className={styles.rightGroup}>
          <Link to="/" className="btn-primary" style={{ padding: "8px 18px", fontSize: "14px" }}>
            <Zap size={14} />
            New Blueprint
          </Link>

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
