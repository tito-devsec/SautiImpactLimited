import { NavLink } from "react-router-dom";
import { LogOut, Menu, type LucideIcon } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useText } from "./shared";

export type Destination = { path: string; label: string; icon: LucideIcon };
export function DashboardFrame({
  title,
  subtitle,
  root,
  links,
  logout,
  children,
}: {
  title: string;
  subtitle: string;
  root: string;
  links: Destination[];
  logout: () => void;
  children: ReactNode;
}) {
  const t = useText(),
    [open, toggle] = useState(false);
  return (
    <div className="workspace">
      <div className="workspace-inner">
        <div className="workspace-heading">
          <div>
            <span>{subtitle}</span>
            <h1>{title}</h1>
          </div>
          <button className="signout" onClick={logout}>
            <LogOut aria-hidden="true" />
            {t("Sign out", "Toka")}
          </button>
        </div>
        <div className="workspace-body">
          <button
            className="workspace-toggle"
            aria-expanded={open}
            aria-controls="dashboard-nav"
            onClick={() => toggle(!open)}
          >
            <Menu aria-hidden="true" />
            {t("Dashboard menu", "Menyu ya akaunti")}
          </button>
          <nav
            id="dashboard-nav"
            data-open={open}
            aria-label={t("Dashboard navigation", "Menyu ya akaunti")}
            className="workspace-nav"
          >
            {links.map(({ path, label, icon: Icon }) => (
              <NavLink
                onClick={() => toggle(false)}
                key={path}
                end={!path}
                to={root + (path ? "/" + path : "")}
              >
                <Icon aria-hidden="true" />
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="workspace-page">{children}</div>
        </div>
      </div>
    </div>
  );
}
