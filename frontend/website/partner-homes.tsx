import { useState } from "react";
import { Link } from "react-router-dom";
import {
  BookOpen,
  CalendarDays,
  ChartColumn,
  HandHeart,
  MailPlus,
  MapPin,
  Package,
  School,
  UserRound,
  ArrowUpRight,
} from "lucide-react";
import { Load, useText, type S } from "./shared";
import { resourceLabels } from "./portal";
import { Day, RoleHome, TaskLink } from "./role-home";
import { date, featureNames } from "./pages";

type Opportunity = S["Opportunity"];
type Props = { token: string; profile: S["Profile"] };

function Districts({ rows }: { rows: Opportunity[] }) {
  const t = useText(),
    labels = resourceLabels(t);
  const [selected, choose] = useState("");
  const districts = Array.from(new Set(rows.map((n) => n.district))).sort();
  if (!rows.length)
    return (
      <p>
        {t(
          "No verified needs shared with this office.",
          "Ofisi hii bado haijapokea mahitaji yaliyothibitishwa.",
        )}
      </p>
    );
  return (
    <>
      <p>
        {t(
          "Open and fully allocated requests shared with your office.",
          "Maombi yaliyo wazi na yaliyopata ahadi kamili kwa ofisi yako.",
        )}
      </p>
      {districts.map((d) => {
        const local = rows.filter((n) => n.district === d),
          open = local.filter((n) => n.remaining > 0).length;
        return (
          <div className="district" key={d}>
            <button
              className="plain district-button"
              aria-expanded={d === selected}
              onClick={() => choose(d === selected ? "" : d)}
            >
              <strong>{d}</strong>
              <span className="area-track">
                <i style={{ width: (100 * open) / local.length + "%" }} />
              </span>
              <span>
                {open}/{local.length} {t("open", "wazi")}
              </span>
              <span aria-hidden="true">{selected === d ? "−" : "+"}</span>
            </button>
            {selected === d &&
              local.map((n) => (
                <div key={n.id} className="district-detail">
                  {n.school_name} · {labels[n.kind]}
                  <small>
                    {n.remaining} {t("remaining", "zimebaki")} ·{" "}
                    <Day value={n.due} />
                  </small>
                </div>
              ))}
          </div>
        );
      })}
      {rows.length === 50 && (
        <p>
          {t(
            "Showing the first 50 requests.",
            "Maombi 50 ya kwanza yanaonyeshwa.",
          )}
        </p>
      )}
      <TaskLink
        to="/partner/needs"
        icon={MapPin}
        title={t("Review shared needs", "Angalia mahitaji")}
      />
    </>
  );
}

function Government({ token }: Props) {
  const t = useText();
  return (
    <RoleHome
      role="government"
      title={t("District oversight", "Ufuatiliaji wa wilaya")}
      hint={t(
        "Compare gaps in school support and review published results.",
        "Linganisha mahitaji ya shule na angalia matokeo yaliyochapishwa.",
      )}
      action={t("Impact reports", "Ripoti za matokeo")}
      to="/partner/impact"
      icon={ChartColumn}
    >
      <article className="tile">
        <h3>{t("Requests by district", "Maombi kwa wilaya")}</h3>
        <Load<Opportunity[]> token={token} path="/partner/opportunities">
          {(rows) => <Districts rows={rows} />}
        </Load>
      </article>
      <div className="role-stack">
        <article className="tile role-highlight">
          <h3>{t("Published Sauti reach", "Takwimu za Sauti")}</h3>
          <Load<S["ReachSnapshot"]> path="/public/reach">
            {({ counts, published_at }) =>
              counts ? (
                <>
                  <div className="reach-figures">
                    <strong>{counts.children_reached_at_least}+</strong>
                    <span>{t("Children reached", "Watoto waliofikiwa")}</span>
                    <strong>{counts.schools_reached}</strong>
                    <span>{t("Schools", "Shule")}</span>
                    <strong>{counts.communities_reached ?? "—"}</strong>
                    <span>{t("Communities", "Jamii")}</span>
                  </div>
                  {published_at && (
                    <small>
                      {t("Published", "Imechapishwa")} ·{" "}
                      <Day value={published_at} />
                    </small>
                  )}
                </>
              ) : (
                <p>
                  {t(
                    "Awaiting verified results.",
                    "Tunasubiri matokeo yaliyothibitishwa.",
                  )}
                </p>
              )
            }
          </Load>
        </article>
        <article className="tile">
          <TaskLink
            to="/partner/resources"
            title={t("Briefs and policies", "Muhtasari na sera")}
            icon={BookOpen}
          />
          <TaskLink
            to="/partner/inquiry"
            title={t("Request a briefing", "Omba maelezo")}
            icon={MailPlus}
          />
        </article>
      </div>
    </RoleHome>
  );
}

function Donor({ token }: Props) {
  const t = useText(),
    labels = resourceLabels(t);
  return (
    <RoleHome
      role="donor"
      title={t("Your contributions", "Michango yako")}
      hint={t(
        "Track what you promised and what schools have received.",
        "Fuatilia ahadi zako na vifaa ambavyo shule zimepokea.",
      )}
      action={t("Make a pledge", "Toa ahadi")}
      to="/partner/needs"
      icon={HandHeart}
    >
      <article className="tile">
        <h3>{t("Delivery progress", "Maendeleo ya usambazaji")}</h3>
        <Load<S["Pledge"][]> token={token} path="/partner/commitments">
          {(rows) => {
            const live = rows.filter((p) => !p.cancelled),
              done = live.filter((p) => p.received >= p.units).length;
            return (
              <>
                <div className="delivery-total">
                  <strong>{done}</strong> / {live.length}{" "}
                  {t("pledges delivered", "ahadi zilizotimia")}
                </div>
                <div className="pledge-stripe" aria-hidden="true">
                  <i
                    style={{
                      width:
                        (live.length ? (100 * done) / live.length : 0) + "%",
                    }}
                  />
                </div>
                {!live.length && (
                  <p>
                    {t(
                      "Your next pledge will appear here.",
                      "Ahadi yako inayofuata itaonekana hapa.",
                    )}
                  </p>
                )}
                {live
                  .sort(
                    (a, b) =>
                      Number(a.received >= a.units) -
                        Number(b.received >= b.units) ||
                      a.eta.localeCompare(b.eta),
                  )
                  .slice(0, 5)
                  .map((p) => (
                    <div className="pledge-line" key={p.id}>
                      <div>
                        <strong>
                          {p.received >= p.units
                            ? t("Delivered", "Imepokelewa")
                            : p.received
                              ? t("Partly delivered", "Imepokelewa kwa sehemu")
                              : t(
                                  "Awaiting delivery",
                                  "Inasubiri kuwasilishwa",
                                )}
                        </strong>
                        <small>
                          <Day value={p.eta} /> · #{p.id.slice(0, 8)}
                        </small>
                      </div>
                      <div>
                        <strong>
                          {p.received} / {p.units}
                        </strong>
                        <small>{t("Received", "Imepokelewa")}</small>
                      </div>
                    </div>
                  ))}
              </>
            );
          }}
        </Load>
        <TaskLink
          icon={ChartColumn}
          to="/partner/impact"
          title={t("View published outcomes", "Angalia matokeo")}
        />
      </article>
      <section className="role-stack">
        <h3>{t("Where to give next", "Mahitaji ya kusaidia")}</h3>
        <Load<Opportunity[]> token={token} path="/partner/opportunities">
          {(rows) => {
            const open = rows.filter((n) => n.remaining > 0).slice(0, 3);
            return open.length ? (
              open.map((n) => (
                <Link
                  to={"/partner/needs?need=" + encodeURIComponent(n.id)}
                  key={n.id}
                  className="tile giving-card"
                >
                  <div>
                    <strong>{labels[n.kind]}</strong>
                    <small>
                      {n.school_name} · {n.district}
                    </small>
                  </div>
                  <span>
                    <b>{n.remaining}</b>{" "}
                    {t("needed by", "zinahitajika kufikia")}{" "}
                    <Day value={n.due} />
                  </span>
                </Link>
              ))
            ) : (
              <p>
                {t(
                  "No open needs have been shared.",
                  "Hakuna mahitaji mapya yaliyoshirikiwa.",
                )}
              </p>
            );
          }}
        </Load>
      </section>
    </RoleHome>
  );
}

function Community() {
  const t = useText(),
    features = featureNames(t);
  return (
    <RoleHome
      role="community"
      title={t("Community visits", "Ziara za jamii")}
      hint={t(
        "Check access arrangements and join or host a school visit.",
        "Angalia huduma za ufikivu na ushiriki au andaa ziara ya shule.",
      )}
      action={t("Plan a visit", "Panga ziara")}
      to="/partner/events"
      icon={CalendarDays}
    >
      <section className="tile">
        <h3>{t("Upcoming activities", "Shughuli zijazo")}</h3>
        <Load<S["PublicVisit"][]> path="/public/events?offset=0">
          {(rows) =>
            rows.length ? (
              rows.slice(0, 4).map((v) => (
                <Link
                  key={v.id}
                  className="visit-link"
                  to={"/partner/events/" + v.id}
                >
                  <CalendarDays aria-hidden="true" />
                  <div>
                    <small>{date(v.starts_at, t)}</small>
                    <strong>{t(v.title_en, v.title_sw)}</strong>
                    <p>
                      {v.features.length
                        ? v.features.map((f) => features[f]).join(" · ")
                        : t(
                            "Check access with the organizer.",
                            "Uliza mwandaaji kuhusu ufikivu.",
                          )}
                    </p>
                  </div>
                  <ArrowUpRight aria-hidden="true" />
                </Link>
              ))
            ) : (
              <p>
                {t(
                  "No upcoming activities have been published.",
                  "Hakuna shughuli zijazo zilizochapishwa.",
                )}
              </p>
            )
          }
        </Load>
      </section>
      <div className="role-stack">
        <article className="tile role-highlight">
          <h3>
            {t("What is missing locally?", "Kuna hitaji gani katika jamii?")}
          </h3>
          <p>
            {t(
              "Tell Sauti about barriers to participation. Leave out names and personal cases.",
              "Eleza changamoto za ushiriki bila kutaja majina au taarifa za mtu binafsi.",
            )}
          </p>
          <TaskLink
            to="/partner/inquiry"
            icon={MailPlus}
            title={t("Contact Sauti", "Wasiliana na Sauti")}
          />
        </article>
        <article className="tile">
          <TaskLink
            to="/partner/resources"
            icon={BookOpen}
            title={t("Community resources", "Nyenzo za jamii")}
          />
          <TaskLink
            to="/partner/requests"
            icon={CalendarDays}
            title={t("Visit requests", "Maombi ya ziara")}
          />
        </article>
      </div>
    </RoleHome>
  );
}

function Representative({ token, profile }: Props) {
  const t = useText();
  const status = {
    submitted: t("Submitted", "Limetumwa"),
    in_review: t("Under review", "Linahakikiwa"),
    approved: t("Approved", "Limeidhinishwa"),
    declined: t("Declined", "Limekataliwa"),
    closed: t("Closed", "Limefungwa"),
  };
  return (
    <RoleHome
      role="school"
      title={t("School partnerships", "Ushirikiano wa shule")}
      hint={t(
        "Follow your school’s applications and arrange accessible visits.",
        "Fuatilia maombi ya shule yako na panga ziara jumuishi.",
      )}
      action={t("New inquiry", "Ombi jipya")}
      to="/partner/inquiry"
      icon={MailPlus}
    >
      <div className="role-stack">
        <article className="tile role-highlight">
          <School size={36} aria-hidden="true" />
          <h3>{profile.organization}</h3>
          <p>
            {profile.contact} · {profile.region}
          </p>
          <TaskLink
            to="/partner/profile"
            icon={UserRound}
            title={t("Edit school contact", "Hariri mawasiliano")}
          />
        </article>
        <article className="tile">
          <TaskLink
            icon={CalendarDays}
            title={t("Join or host a visit", "Shiriki au andaa ziara")}
            to="/partner/events"
          />
          <TaskLink
            to="/partner/resources"
            icon={BookOpen}
            title={t("School guidance", "Miongozo ya shule")}
          />
        </article>
      </div>
      <article className="tile">
        <h3>{t("Application history", "Historia ya maombi")}</h3>
        <Load<S["RequestSummary"][]> token={token} path="/partner/requests">
          {(rows) =>
            rows.length ? (
              rows.slice(0, 5).map((r) => (
                <Link
                  key={r.id}
                  className="school-update"
                  to="/partner/requests"
                >
                  <div>
                    <strong>
                      {r.kind === "application"
                        ? t("School registration", "Usajili wa shule")
                        : r.kind === "event"
                          ? t("Visit request", "Ombi la ziara")
                          : t("Inquiry", "Swali")}
                    </strong>
                    <small>
                      <Day value={r.updated} />
                    </small>
                  </div>
                  <span>{status[r.status]}</span>
                </Link>
              ))
            ) : (
              <p>{t("No applications yet.", "Bado hakuna maombi.")}</p>
            )
          }
        </Load>
        <TaskLink
          icon={Package}
          to="/partner/needs"
          title={t(
            "Shared institutional needs",
            "Mahitaji ya taasisi yaliyoshirikiwa",
          )}
        />
      </article>
    </RoleHome>
  );
}

export const partnerHomes = {
  government: Government,
  donor: Donor,
  community: Community,
  school: Representative,
};
