import { Link } from "react-router-dom";
import type { ReactNode } from "react";
import { ArrowUpRight, type LucideIcon } from "lucide-react";
import { useText } from "./shared";

export function RoleHome({
  role,
  title,
  hint,
  children,
  action,
  to,
  icon: Icon,
}: {
  role: string;
  title: string;
  hint: string;
  children: ReactNode;
  action: string;
  to: string;
  icon: LucideIcon;
}) {
  return (
    <section className={"role-home role-" + role}>
      <div className="role-intro">
        <div>
          <h2>{title}</h2>
          <p>{hint}</p>
        </div>
        <Link to={to}>
          <Icon aria-hidden="true" />
          {action}
          <ArrowUpRight aria-hidden="true" />
        </Link>
      </div>
      <div className="role-grid">{children}</div>
    </section>
  );
}

export function TaskLink({
  to,
  icon: Icon,
  title,
  children,
}: {
  to: string;
  icon: LucideIcon;
  title: string;
  children?: ReactNode;
}) {
  return (
    <Link className="task-link" to={to}>
      <Icon aria-hidden="true" />
      <span>
        <strong>{title}</strong>
        {children && <small>{children}</small>}
      </span>
      <ArrowUpRight aria-hidden="true" />
    </Link>
  );
}

export function Day({ value }: { value: string }) {
  const t = useText();
  const date = new Intl.DateTimeFormat(t("en-GB", "sw-TZ"), {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "Africa/Dar_es_Salaam",
  });
  return <time dateTime={value}>{date.format(new Date(value))}</time>;
}
