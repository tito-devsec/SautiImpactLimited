import { useInbox, InboxContext, InboxBell } from "./inbox";
import { Link, NavLink, useLocation } from "react-router-dom";
import {
  Search,
  X,
  CircleHelp,
  LogOut,
  PanelLeft,
  ArrowUpRight,
  ArrowRight,
  School,
  Package,
  HandHeart,
  Check,
  type LucideIcon,
} from "lucide-react";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { Load, useText, type S } from "./shared";
import mark from "../public/brand/icon.svg";
import { resourceLabels } from "./portal";

export const Tools = createContext({
  toggle: () => {},
  resize: () => {},
  contrast: () => {},
  large: false,
  dark: false,
});
export type Destination = { path: string; label: string; icon: LucideIcon };
export function DashboardFrame({
  token,
  title,
  subtitle,
  root,
  links,
  logout,
  children,
}: {
  token: string;
  title: string;
  subtitle: string;
  root: string;
  links: Destination[];
  logout: () => void;
  children: ReactNode;
}) {
  const t = useText(),
    tools = useContext(Tools),
    { pathname } = useLocation(),
    [open, show] = useState(() => !matchMedia("(max-width: 760px)").matches),
    [panel, set] = useState(""),
    [query, search] = useState("");
  const dest = (p: string) => root + (p ? "/" + p : ""),
    feed = useInbox(token, root),
    match = links.filter((x) =>
      x.label.toLowerCase().includes(query.trim().toLowerCase()),
    );
  const toggle = (name: string) => {
    search("");
    set(panel === name ? "" : name);
  };
  const close = () => {
    set("");
    if (matchMedia("(max-width: 760px)").matches) show(false);
  };
  useEffect(() => {
    close();
  }, [pathname]);
  const menu = t("Dashboard menu", "Menyu ya akaunti");
  return (
    <div
      className="desk"
      onKeyDown={(e) => {
        if (e.key === "Escape") close();
      }}
    >
      <div className="workspace" data-rail={open}>
        <div className="workspace-heading">
          <button
            className="workspace-toggle"
            aria-label={menu}
            title={menu}
            aria-controls="dashboard-nav"
            aria-expanded={open}
            onClick={() => {
              show(!open);
              set("");
            }}
          >
            <PanelLeft />
          </button>
          <div className="desk-brand">
            <small>{subtitle}</small>
            <h1>{title}</h1>
          </div>
          <InboxBell
            feed={feed}
            open={panel === "inbox"}
            close={close}
            toggle={() => toggle("inbox")}
          />
          <button
            className="search-desk"
            aria-expanded={panel === "search"}
            onClick={() => toggle("search")}
            aria-label={t("Search dashboard", "Tafuta huduma")}
          >
            <span className="ring">
              <Search />
            </span>
            <span>{t("Search…", "Tafuta…")}</span>
          </button>
          <button
            className="profile-disc"
            aria-expanded={panel === "profile"}
            aria-label={t("Account settings", "Mipangilio")}
            title={t("Account settings", "Mipangilio")}
            onClick={() => toggle("profile")}
          >
            <img src={mark} alt="Sauti" />
          </button>
          {panel && panel !== "inbox" && (
            <section className="desk-pop">
              <button
                className="pop-close"
                aria-label={t("Close", "Funga")}
                onClick={() => set("")}
              >
                <X />
              </button>
              {panel === "search" ? (
                <>
                  <input
                    autoFocus
                    value={query}
                    onChange={(e) => search(e.target.value)}
                    placeholder={t("Search dashboard", "Tafuta huduma")}
                    aria-label={t("Search dashboard", "Tafuta huduma")}
                  />
                  {match.length ? (
                    match.map(({ path, label, icon: Icon }) => (
                      <Link key={path} to={dest(path)} onClick={close}>
                        <Icon />
                        {label}
                      </Link>
                    ))
                  ) : (
                    <p>{t("No matches", "Hakuna matokeo")}</p>
                  )}
                </>
              ) : panel === "help" ? (
                <>
                  <strong>{t("Using Sauti", "Kutumia Sauti")}</strong>
                  <p>
                    {t(
                      "Use the top left button to show or hide the menu. Search for a service by name. Sign out before leaving a shared device.",
                      "Onyesha au ficha menyu kwa kitufe cha juu kushoto. Tafuta huduma kwa jina. Toka kabla ya kuacha kifaa cha pamoja.",
                    )}
                  </p>
                  <Link to="/privacy">
                    {t("Safeguarding", "Ulinzi wa mtoto")}
                  </Link>
                </>
              ) : (
                <>
                  <strong>{title}</strong>
                  <small>{subtitle}</small>
                  {root === "/partner" && (
                    <Link to="/partner/profile">
                      {t("Edit profile", "Hariri taarifa")}
                    </Link>
                  )}
                  <button onClick={tools.toggle}>
                    {t("Kiswahili", "English")}
                  </button>
                  <button aria-pressed={tools.large} onClick={tools.resize}>
                    {t("Large text", "Maandishi makubwa")}
                    {tools.large && <Check />}
                  </button>
                  <button aria-pressed={tools.dark} onClick={tools.contrast}>
                    {t("High contrast", "Rangi tofauti")}
                    {tools.dark && <Check />}
                  </button>
                  <button onClick={logout}>
                    <LogOut />
                    {t("Sign out", "Toka")}
                  </button>
                </>
              )}
            </section>
          )}
        </div>
        <div className="desk-grid">
          {open && (
            <button
              className="rail-scrim"
              aria-label={t("Close menu", "Funga menyu")}
              onClick={() => show(false)}
            />
          )}
          <aside id="dashboard-nav" hidden={!open}>
            <nav aria-label={menu} className="workspace-nav">
              {links.map(({ path, label, icon: Icon }) => (
                <NavLink
                  key={path}
                  to={dest(path)}
                  end={!path}
                  onClick={close}
                  aria-label={label}
                  title={label}
                >
                  <Icon />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
            <div className="rail-tools">
              <button
                onClick={() => {
                  close();
                  toggle("help");
                }}
                title={t("Help", "Msaada")}
                aria-label={t("Help", "Msaada")}
              >
                <CircleHelp />
                <span>{t("Help", "Msaada")}</span>
              </button>
              <button
                className="signout"
                title={t("Sign out", "Toka")}
                aria-label={t("Sign out", "Toka")}
                onClick={logout}
              >
                <LogOut />
                <span>{t("Sign out", "Toka")}</span>
              </button>
            </div>
          </aside>
          <div
            className={
              "workspace-page" +
              (pathname === root || pathname === feed.target
                ? " desk-home"
                : "")
            }
          >
            <InboxContext.Provider value={feed}>
              {children}
            </InboxContext.Provider>
          </div>
        </div>
      </div>
    </div>
  );
}

type Item = S["Opportunity"] | S["Need"];
type OverviewProps = {
  token: string;
  name: string;
  title: string;
  root: string;
  links: Destination[];
  org?: S["Accessible"];
  description: string;
};
export function Overview(props: OverviewProps) {
  const { token, root, org } = props,
    partner = root === "/partner",
    school = org?.kind === "school",
    base = partner ? root : "/organizations/" + org?.id;
  const content = (needs: Item[], pledges: S["Pledge"][]) => (
    <Summary {...props} needs={needs} pledges={pledges} />
  );
  if (!org && !partner) return content([], []);
  return (
    <Load<Item[]>
      path={base + (school ? "/needs" : "/opportunities")}
      token={token}
    >
      {(needs) => (
        <Load<S["Pledge"][]>
          path={base + (school ? "/pledges" : "/commitments")}
          token={token}
        >
          {(pledges) =>
            content(
              needs.filter((n) => !("cancelled" in n && n.cancelled)),
              pledges.filter((p) => !p.cancelled),
            )
          }
        </Load>
      )}
    </Load>
  );
}
function Summary({
  name,
  title,
  root,
  description,
  links,
  needs,
  pledges,
  org,
}: OverviewProps & { needs: Item[]; pledges: S["Pledge"][] }) {
  const t = useText(),
    labels = resourceLabels(t),
    partner = root === "/partner",
    school = org?.kind === "school",
    hasData = !!org || partner;
  const active = needs
    .filter((n) => n.remaining > 0)
    .sort((a, b) => a.due.localeCompare(b.due));
  const completed = pledges.filter((p) => p.received >= p.units).length,
    ongoing = pledges.filter(
      (p) => p.received > 0 && p.received < p.units,
    ).length;
  const percent = (n: number, d: number) => (d ? Math.round((100 * n) / d) : 0);
  const done = percent(completed, pledges.length),
    working = percent(ongoing, pledges.length);
  const allocated = needs.length - active.length,
    secured = percent(allocated, needs.length);
  const actions = links.slice(1),
    dest = (key: string) => root + "/" + key;
  const path = partner
    ? "needs"
    : school
      ? "resources"
      : org
        ? "coordination"
        : actions[0].path;
  const cta = partner
    ? "inquiry"
    : actions.find((x) => x.path === "links")?.path ||
      actions[actions.length - 1].path;
  const start = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Africa/Dar_es_Salaam",
  }).format(new Date());
  const dates = Array.from({ length: 5 }, (_, i) => {
    const d = new Date(start);
    d.setUTCDate(d.getUTCDate() + 7 * i);
    return d.toISOString().slice(0, 10);
  });
  const bars = dates.map(
    (date, i) =>
      active.filter(
        (n) =>
          n.due >= date &&
          n.due <
            (dates[i + 1] ||
              new Date(Date.parse(date) + 604800000)
                .toISOString()
                .slice(0, 10)),
      ).length,
  );
  const short = (s: string) => s.split(" (")[0];
  const action = (path: string) => actions.find((x) => x.path === path)?.label;
  const serviceLinks = actions.slice(0, 6);
  const shortcuts: Record<string, string> = {
    needs: t("Needs", "Mahitaji"),
    requests: t("Alerts", "Taarifa"),
    profile: t("Profile", "Wasifu"),
    resources: school ? t("Stock", "Akiba") : t("Resources", "Nyenzo"),
    links: t("Links", "Viungo"),
    learners: t("Consent", "Ridhaa"),
    learning: t("Rights", "Haki"),
    menstrual: t("Pads", "Pedi"),
    coordination: t("Pledges", "Ahadi"),
    notices: t("Alerts", "Taarifa"),
    early: t("Early years", "Awali"),
    safety: t("Safety", "Usalama"),
    suggestions: t("Feedback", "Maoni"),
  };
  return (
    <>
      <div className="greeting">
        <div>
          <h2>
            {t("Hello, ", "Habari, ")}
            <em>{name}</em>
          </h2>
          <p>
            {partner
              ? t(
                  "Plan supplies and services for schools with open requests.",
                  "Panga vifaa na huduma kwa shule zenye maombi wazi.",
                )
              : t(
                  "Here’s what needs your attention today.",
                  "Angalia yanayohitaji ufuatiliaji leo.",
                )}
          </p>
        </div>
        <div className="shortcuts">
          {serviceLinks.map(({ path, label, icon: Icon }) => (
            <Link key={path} to={dest(path)} title={label} aria-label={label}>
              <Icon />
              <span>{shortcuts[path] || label.split(" ")[0]}</span>
            </Link>
          ))}
          <Link to={dest(path)} aria-label={action(path)}>
            <ArrowRight />
          </Link>
        </div>
      </div>
      {hasData ? (
        <div className="summary-top">
          <Link to={dest(path)} className="tile chart">
            <h3>{t("Open needs", "Mahitaji yaliyobaki")}</h3>
            <div className="big-num">
              {active.length}{" "}
              <small>
                {t("of", "kati ya")} {needs.length} {t("listed", "yaliyopo")}
              </small>
            </div>
            <div
              className="plot"
              aria-label={t(
                "Due in the next five weeks",
                "Ndani ya wiki tano zijazo",
              )}
            >
              <div>
                <ArrowUpRight />
                {t("Due in the next five weeks", "Ndani ya wiki tano zijazo")}
              </div>
              {bars.map((n, i) => (
                <div key={i} title={dates[i] + " · " + n}>
                  <b>{n}</b>
                  <i
                    style={{
                      height: 4 + (48 * n) / Math.max(...bars, 1) + "px",
                    }}
                  />
                  <small>
                    {new Intl.DateTimeFormat(t("en-GB", "sw-TZ"), {
                      day: "numeric",
                      month: "short",
                      timeZone: "UTC",
                    }).format(new Date(dates[i]))}
                  </small>
                </div>
              ))}
            </div>
          </Link>
          <Link className="tile pass" to={dest(partner ? "profile" : path)}>
            <div>
              <small>{t("SAUTI IMPACT", "SAUTI IMPACT")}</small>
              <ArrowUpRight />
            </div>
            <HandHeart />
            <h3>{title}</h3>
            <div>
              <span>{description}</span>
              <i />
            </div>
          </Link>
          <Link className="tile gauge" to={dest(path)}>
            <h3>{t("Pledges", "Ahadi")}</h3>
            {[
              t("Delivered", "Zimetimia"),
              t("In progress", "Zinaendelea"),
              t("Pending", "Zinasubiri"),
            ].map((text, i) => (
              <div key={i}>
                <i />
                {text}
                <b>
                  {
                    [completed, ongoing, pledges.length - completed - ongoing][
                      i
                    ]
                  }
                </b>
              </div>
            ))}
            <section>
              <svg viewBox="0 0 200 110" aria-hidden="true">
                {["#fff", "#dc9590", "#ead691", "#869dc7"].map((stroke, i) => (
                  <path
                    key={i}
                    d="M 11 99 A 89 89 0 0 1 189 99"
                    pathLength={100}
                    strokeDasharray={
                      ([100, pledges.length ? 100 : 0, done + working, done][
                        i
                      ] || 0) + " 101"
                    }
                    visibility={
                      i === 0 || [0, pledges.length, done + working, done][i]
                        ? "visible"
                        : "hidden"
                    }
                    stroke={stroke}
                    strokeWidth="19"
                    strokeLinecap="round"
                    fill="none"
                  />
                ))}
              </svg>
              <strong>
                {pledges.length ? done + "%" : "–"}
                <small>{t("Delivered", "Zimetimia")}</small>
              </strong>
            </section>
          </Link>
        </div>
      ) : null}
      <div className="summary-base">
        <div className="tile recent">
          <div className="tile-heading">
            <h3>
              {hasData
                ? t("Upcoming needs", "Mahitaji yajayo")
                : t("Your services", "Huduma zako")}
            </h3>
            <Link to={dest(path)}>
              {t("View all", "Yote")} <ArrowRight />
            </Link>
          </div>
          {hasData ? (
            active.length ? (
              active.slice(0, 3).map((n) => (
                <Link key={n.id} className="recent-item" to={dest(path)}>
                  <i>
                    <Package />
                  </i>
                  <div>
                    <strong>{short(labels[n.kind])}</strong>
                    <small>
                      {"school_name" in n ? n.school_name : org?.name} · {n.due}
                    </small>
                  </div>
                  <b>
                    {n.remaining}
                    <small>{t("needed", "zimebaki")}</small>
                  </b>
                </Link>
              ))
            ) : (
              <p>
                {t(
                  "No outstanding needs are listed.",
                  "Hakuna mahitaji yaliyobaki.",
                )}
              </p>
            )
          ) : (
            actions.map(({ path, label, icon: Icon }) => (
              <Link className="recent-item" key={path} to={dest(path)}>
                <i>
                  <Icon />
                </i>
                {label}
                <ArrowUpRight />
              </Link>
            ))
          )}
        </div>
        <div className="summary-right">
          {hasData ? (
            <Link to={dest(path)} className="tile progress-card">
              <h3>{t("Resource coverage", "Upatikanaji wa rasilimali")}</h3>
              <div>
                <strong>
                  {needs.length ? secured + "%" : "–"}
                  <small>{t("Fully allocated", "Yamepata ahadi kamili")}</small>
                </strong>
                <strong>
                  {needs.length ? 100 - secured + "%" : "–"}
                  <small>{t("Still needed", "Bado yanahitajika")}</small>
                </strong>
              </div>
              <div className="allocation">
                {needs.length ? (
                  <>
                    <i style={{ flexGrow: secured }} />
                    <i style={{ flexGrow: 100 - secured }} />
                  </>
                ) : (
                  <i className="no-data" />
                )}
              </div>
            </Link>
          ) : (
            <div className="tile pass">
              <School />
              <h3>{title}</h3>
              <span>{description}</span>
            </div>
          )}
          <Link className="tile next-step" to={dest(cta)}>
            <HandHeart />
            <div>
              <strong>
                {partner ? t("New inquiry", "Ombi jipya") : action(cta)}
              </strong>
              <small>
                {partner
                  ? t("Contact the Sauti team", "Wasiliana na timu ya Sauti")
                  : title}
              </small>
            </div>
            <b>
              {t("Open", "Fungua")} <ArrowUpRight />
            </b>
          </Link>
        </div>
      </div>
    </>
  );
}
