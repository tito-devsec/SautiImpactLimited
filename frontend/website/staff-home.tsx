import {
  CalendarDays,
  ClipboardList,
  HandHeart,
  Link2,
  Package,
  ShieldCheck,
  GraduationCap,
  Vote,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Load, useText, type S } from "./shared";
import type { Destination } from "./dashboard";
import { OrganizationPicker } from "./resources";
import { pollLabels } from "./participation";
import { resourceLabels } from "./portal";
import { Day, RoleHome, TaskLink } from "./role-home";

type Props = {
  token: string;
  root: string;
  orgs: S["Accessible"][];
  links: Destination[];
  focalMatrons: S["Accessible"][];
};
type Scoped = {
  token: string;
  base: string;
  dest: (key: string) => string;
  links: Destination[];
};

export function StaffHome({ token, root, orgs, focalMatrons, links }: Props) {
  return (
    <section className="staff-home">
      <OrganizationPicker orgs={orgs}>
        {(org) => {
          const Home =
            org.role === "matron"
              ? focalMatrons.some((m) => m.id === org.id)
                ? Matron
                : StockHome
              : Coordinator;
          return (
            <Home
              token={token}
              base={"/organizations/" + org.id}
              dest={(key) =>
                root + "/" + key + "?org=" + encodeURIComponent(org.id)
              }
              links={links}
            />
          );
        }}
      </OrganizationPicker>
    </section>
  );
}

function Matron({ token, base, dest }: Scoped) {
  const t = useText();
  return (
    <RoleHome
      role="matron"
      title={t("Learner support", "Msaada kwa wanafunzi")}
      hint={t(
        "Check consent before sharing a private, single-use link.",
        "Hakiki ridhaa kabla ya kutoa kiungo cha faragha cha matumizi moja.",
      )}
      to={dest("links")}
      action={t("Issue a link", "Toa kiungo")}
      icon={Link2}
    >
      <article className="tile role-highlight">
        <h3>{t("Student participation", "Ushiriki wa wanafunzi")}</h3>
        <TaskLink
          icon={GraduationCap}
          to={dest("learners")}
          title={t("Check consent", "Hakiki ridhaa")}
        >
          {t(
            "Review school and parent permissions.",
            "Angalia idhini ya shule na mzazi.",
          )}
        </TaskLink>
        <TaskLink
          icon={Vote}
          to={dest("links")}
          title={t("Voting and feedback", "Kura na maoni")}
        >
          {t(
            "One learner per link, ages 10–19.",
            "Kiungo kimoja kwa mwanafunzi mmoja wa miaka 10–19.",
          )}
        </TaskLink>
        <Load<S["Poll"][]> token={token} path={base + "/participation-polls"}>
          {(rows) =>
            rows.length ? (
              <div className="poll-list">
                <strong>{t("Open polls", "Kura zilizo wazi")}</strong>
                {rows.slice(0, 3).map((row) => (
                  <div key={row.id}>
                    {row.options.map((k) => pollLabels(t)[k]).join(" / ")}
                    <small>
                      {t("Closes", "Mwisho")} · <Day value={row.closes} />
                    </small>
                  </div>
                ))}
              </div>
            ) : (
              <p>{t("No open polls.", "Hakuna kura wazi.")}</p>
            )
          }
        </Load>
      </article>
      <div className="role-stack">
        <article className="tile">
          <h3>{t("Menstrual supplies", "Vifaa vya hedhi")}</h3>
          <Stock token={token} base={base} />
          <TaskLink
            to={dest("resources")}
            title={t("Record stock changes", "Rekodi mabadiliko ya akiba")}
            icon={Package}
          />
          <TaskLink
            to={dest("menstrual")}
            title={t("Review pad requests", "Pitia maombi ya pedi")}
            icon={HandHeart}
          />
        </article>
        <article className="tile">
          <TaskLink
            icon={ShieldCheck}
            to={dest("safety")}
            title={t("Private safeguarding", "Ulinzi wa faragha")}
          >
            {t("Open in a private setting.", "Fungua ukiwa mahali pa faragha.")}
          </TaskLink>
          <TaskLink
            icon={CalendarDays}
            to={dest("events")}
            title={t("Review school visits", "Pitia ziara za shule")}
          />
        </article>
      </div>
    </RoleHome>
  );
}

function Coordinator({ token, base, dest, links }: Scoped) {
  const t = useText(),
    labels = resourceLabels(t);
  const today = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Africa/Dar_es_Salaam",
  }).format(new Date());
  const create = links.some((l) => l.path === "create");
  return (
    <RoleHome
      role="coordinator"
      title={t("Delivery schedule", "Ratiba ya usambazaji")}
      hint={t(
        "Follow up on pending commitments and plan the next delivery.",
        "Fuatilia ahadi zilizobaki na panga usambazaji unaofuata.",
      )}
      to={dest("coordination")}
      action={t("Manage pledges", "Simamia ahadi")}
      icon={ClipboardList}
    >
      <article className="tile">
        <h3>{t("Dispatch queue", "Ratiba ya kupeleka vifaa")}</h3>
        <Load<S["Pledge"][]> token={token} path={base + "/commitments"}>
          {(items) => {
            const pending = items
              .filter((p) => !p.cancelled && p.received < p.units)
              .sort((x, y) => x.eta.localeCompare(y.eta));
            const overdue = pending.filter((p) => p.eta < today).length;
            return (
              <>
                <div className="dispatch-stats">
                  {[
                    [overdue, t("Overdue", "Zimechelewa")],
                    [pending.length - overdue, t("Scheduled", "Zimepangwa")],
                    [
                      items.filter((p) => !p.cancelled && p.received >= p.units)
                        .length,
                      t("Received", "Zimepokelewa"),
                    ],
                  ].map(([n, label]) => (
                    <div key={label}>
                      <strong>{n}</strong>
                      {label}
                    </div>
                  ))}
                </div>
                {pending.length ? (
                  pending.slice(0, 5).map((p) => (
                    <Link
                      className="pledge-line"
                      key={p.id}
                      to={dest("coordination")}
                    >
                      <div>
                        <strong>
                          <Day value={p.eta} />
                        </strong>
                        <small>
                          #{p.id.slice(0, 8)} ·{" "}
                          {p.eta < today
                            ? t("Follow up", "Fuatilia")
                            : t("Scheduled", "Imepangwa")}
                        </small>
                      </div>
                      <strong>
                        {p.units - p.received} {t("remaining", "zimebaki")}
                      </strong>
                    </Link>
                  ))
                ) : (
                  <p>
                    {t(
                      "No outstanding deliveries.",
                      "Hakuna mizigo inayosubiriwa.",
                    )}
                  </p>
                )}
              </>
            );
          }}
        </Load>
      </article>
      <div className="role-stack">
        <article className="tile role-highlight">
          <h3>{t("New allocations", "Mahitaji ya kugawa")}</h3>
          <Load<S["Need"][]> token={token} path={base + "/opportunities"}>
            {(items) => {
              const open = items
                .filter((n) => !n.cancelled && n.remaining > 0)
                .slice(0, 3);
              return open.length ? (
                open.map((n) => (
                  <TaskLink
                    key={n.id}
                    icon={Package}
                    to={dest("coordination")}
                    title={labels[n.kind]}
                  >
                    {n.remaining} · <Day value={n.due} />
                  </TaskLink>
                ))
              ) : (
                <p>{t("No open opportunities.", "Hakuna mahitaji wazi.")}</p>
              );
            }}
          </Load>
        </article>
        {create && (
          <article className="tile">
            <TaskLink
              icon={CalendarDays}
              to={dest("create")}
              title={t("Propose a visit", "Pendekeza ziara")}
            />
          </article>
        )}
      </div>
    </RoleHome>
  );
}

function Stock({ token, base }: Pick<Scoped, "token" | "base">) {
  const t = useText();
  return (
    <Load<S["Balance"]> path={base + "/inventory/balance"} token={token}>
      {(b) => (
        <div className="delivery-total">
          <strong>{b.stock}</strong> {t("pads in stock", "pedi zilizopo")}
        </div>
      )}
    </Load>
  );
}
function StockHome({ token, base, dest }: Scoped) {
  const t = useText();
  return (
    <RoleHome
      role="matron"
      title={t("School supplies", "Vifaa vya shule")}
      hint={t(
        "Record stock and confirm incoming supplies for your school.",
        "Rekodi akiba na thibitisha vifaa vilivyowasili shuleni.",
      )}
      action={t("Manage stock", "Simamia akiba")}
      to={dest("resources")}
      icon={Package}
    >
      <article className="tile role-highlight">
        <h3>{t("Menstrual supplies", "Vifaa vya hedhi")}</h3>
        <Stock token={token} base={base} />
      </article>
      <article className="tile">
        <h3>{t("Expected deliveries", "Vifaa vinavyotarajiwa")}</h3>
        <Load<S["Pledge"][]> token={token} path={base + "/pledges"}>
          {(rows) => {
            const open = rows.filter(
              (p) => !p.cancelled && p.received < p.units,
            );
            return open.length ? (
              open.slice(0, 4).map((p) => (
                <TaskLink
                  key={p.id}
                  to={dest("resources")}
                  icon={ClipboardList}
                  title={
                    t("Delivery", "Uwasilishaji") + " #" + p.id.slice(0, 8)
                  }
                >
                  <Day value={p.eta} /> · {p.units - p.received}{" "}
                  {t("remaining", "zimebaki")}
                </TaskLink>
              ))
            ) : (
              <p>
                {t(
                  "No outstanding deliveries.",
                  "Hakuna vifaa vinavyosubiriwa.",
                )}
              </p>
            );
          }}
        </Load>
      </article>
    </RoleHome>
  );
}
