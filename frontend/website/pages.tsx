import { Link, useParams } from "react-router-dom";
import { useState, useRef } from "react";
import {
  BookOpen,
  School,
  HandHeart,
  HeartHandshake,
  CalendarDays,
  Speech,
  ShieldCheck,
  Users,
  Download,
  Check,
  Mail,
  MessageCircle,
  LockKeyhole,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { type T, type S, Block, Intro, CTA, Load, useText, preview } from "./shared";
import { RequestForm } from "./portal";
import { Hero, About, Ways, ProgramGuide, Chapter, PartnerShowcase } from "./features";
import a from "./images/program-0.webp";
import b from "./images/program-1.webp";
import c from "./images/program-2.webp";
import d from "./images/program-3.webp";

export const programs = (t: T) => [
  {
    slug: "haki-yangu", title: "Haki Yangu", icon: BookOpen, img: d, age: "6–19",
    copy: t("Know your rights. Accessible learning for every child.", "Jua haki zako. Elimu inayofikika kwa kila mtoto."),
    detail: t("Boys and girls learn about their rights, inclusion, education and safety from reviewed bilingual content. Ages 6–9 learn with a teacher or parent. The rights navigator retrieves approved information rather than inventing legal advice. Audio and Tanzanian Sign Language materials require expert review before release.", "Wavulana na wasichana hujifunza haki, ujumuishi, elimu na usalama kupitia maudhui yaliyohakikiwa. Watoto wa miaka 6–9 hujifunza na mwalimu au mzazi. Kitafutaji cha haki hutumia taarifa zilizoidhinishwa bila kubuni ushauri wa kisheria. Sauti na video za Lugha ya Alama ya Tanzania lazima zihakikiwe.")
  },
  {
    slug: "sauti-yangu", title: "Sauti Yangu", icon: Speech, img: b, age: "6–19",
    copy: t("Every child's opinion matters. Participate without revealing your identity.", "Maoni ya kila mtoto yana thamani. Shiriki bila kujitambulisha."),
    detail: t("Boys and girls aged 10–19 can vote in approved priority polls, use school-issued anonymous suggestion passes and track responses. Teachers and parents facilitate younger children's participation. Aggregated feedback highlights recurring priorities. Safety disclosures use a separate confidential human-led process, never a public poll.", "Wavulana na wasichana wa miaka 10–19 wanaweza kupiga kura za vipaumbele, kutumia misimbo ya shule kutoa maoni bila majina na kufuatilia majibu. Walimu na wazazi huwasaidia wadogo kushiriki. Maoni ya jumla huonyesha vipaumbele vinavyojirudia. Taarifa za ukatili hushughulikiwa kwa faragha na watu waliofunzwa.")
  },
  {
    slug: "sauti-access", title: "Sauti Access", icon: HandHeart, img: a, age: "6–19",
    copy: t("The right resources, at the right school or community, at the right time.", "Rasilimali sahihi, katika shule au jamii sahihi, kwa wakati sahihi."),
    detail: t("Schools verify institutional needs such as interpreters, accessible toilets, wheelchair repair, learning kits and transport. Authorized partners see approved quantities and coordinate commitments and delivery. Akiba ya Dada remains dedicated to private menstrual support for those who need it. General support is open to boys and girls, with a focus on disability inclusion.", "Shule huthibitisha mahitaji kama wakalimani, vyoo vinavyofikika, matengenezo ya viti vya magurudumu, vifaa vya kujifunzia na usafiri. Washirika walioidhinishwa huona kiasi kilichothibitishwa na kuratibu ahadi na upokeaji wa msaada. Akiba ya Dada inaendelea kutoa msaada wa hedhi kwa faragha kwa wanaouhitaji. Msaada wa jumla ni kwa wavulana na wasichana, hasa wenye ulemavu.")
  },
];
function Ages() {
  const t = useText();
  return (
    <div id="ages" className="ages wrap">
      <h2>
        {t("Who we support", "Tunaowasaidia")}
        <small>
          {t(
            "Boys and girls in Tanzania, especially children with disabilities",
            "Wavulana na wasichana Tanzania, hasa watoto wenye ulemavu",
          )}
        </small>
      </h2>
      {[
        [
          "6–9",
          t("Early years", "Miaka ya awali"),
          t("Std 1–4 · Teacher & parent led", "Darasa 1–4 · Walimu na wazazi"),
        ],
        [
          "10–12",
          t("Upper primary", "Msingi wa juu"),
          t("Standard 5–7", "Darasa la 5–7"),
        ],
        [
          "13–19",
          t("Secondary", "Sekondari"),
          t("O-Level & A-Level · Main focus", "Kidato 1–6 · Kipaumbele"),
        ],
      ].map(([age, name, desc]) => (
        <div key={age}>
          <strong>{age}</strong>
          <b>{name}</b>
          <small>{desc}</small>
        </div>
      ))}
    </div>
  );
}
function Cards() {
  const t = useText();
  return (
    <div className="photos three">
      {programs(t).map(({ slug, title, age, img, copy, icon: Icon }) => (
        <Link key={slug} to={"/programs/" + slug}>
          <img loading="lazy" src={img} alt="" />
          <div>
            <span className="meta">
              <Icon />
              {t(age + " years", "Miaka " + age)}
            </span>
            <h3>{title}</h3>
            <p>{copy}</p>
            <b>{t("Explore program", "Soma zaidi")}</b>
          </div>
        </Link>
      ))}
    </div>
  );
}
export function Home({ paused }: { paused: boolean }) {
  const t = useText();
  return (
    <>
      <Hero paused={paused} />
      <Ages />
      <PartnerShowcase paused={paused} />
      <ReachMetrics />
      <div className="wrap section split lead">
        <h2>
          {t(
            "Every child deserves to learn, be heard and receive the support they need.",
            "Kila mtoto anastahili kujifunza, kusikilizwa na kupata msaada anaohitaji.",
          )}
        </h2>
        <div>
          <p>
            {t(
              "A child who cannot access a classroom, hear a lesson, get essential supplies or report bullying may miss out on education. Schools and communities know what is missing. Sauti helps them share verified needs with the right partners, without exposing individual children.",
              "Mtoto asipoweza kufika darasani, kuelewa somo, kupata vifaa au kuripoti uonevu anaweza kukosa elimu. Shule na jamii zinajua mahitaji yao. Sauti huzisaidia kushirikisha mahitaji yaliyothibitishwa kwa washirika bila kuwatambulisha watoto.",
            )}
          </p>
          <p>
            {t(
              "Our open-source platform connects schools, communities, families and verified stakeholders. The proposed Dar es Salaam pilot will prioritize children with disabilities, including girls facing gender-related barriers.",
              "Mfumo wetu huria unaunganisha shule, jamii, familia na wadau waliothibitishwa. Majaribio yanayopangwa Dar es Salaam yataweka kipaumbele kwa watoto wenye ulemavu, wakiwemo wasichana wenye vikwazo vya kijinsia.",
            )}
          </p>
          <Link to="/about#pilot">
            {t("About the pilot", "Kuhusu majaribio")}
          </Link>
        </div>
      </div>
      <section className="wrap section help reveal">
        <h2>{t("Ways we help", "Tunavyosaidia")}</h2>
        <div className="values">
          {programs(t).map(({ slug, icon: Icon, title, copy }) => (
            <article key={slug}>
              <Icon />
              <div>
                <h3>{title}</h3>
                <p>{copy}</p>
                <Link to={"/programs/" + slug} aria-label={title}>
                  {t("Explore program", "Soma zaidi")}
                </Link>
              </div>
            </article>
          ))}
        </div>
      </section>
      <section className="story reveal">
        <img loading="lazy" src={c} alt="" />
        <div className="wrap">
          <h2>
            {t("A place in every activity", "Nafasi katika kila shughuli")}
          </h2>
          <p>
            {t(
              "A class visit begins long before the bus arrives. Find out how schools and hosts can make the whole day accessible.",
              "Ziara ya darasa huanza kabla ya basi kufika. Angalia jinsi shule na wenyeji wanavyoweza kumshirikisha kila mwanafunzi.",
            )}
          </p>
          <CTA to="/events" icon={CalendarDays}>
            {t("Accessible visits", "Ziara jumuishi")}
          </CTA>
        </div>
      </section>
      <Ways />
      <Block title={t("How it works", "Inavyofanya kazi")}>
        <div className="cols">
          {[
            [
              Speech,
              t("Listen", "Sikiliza"),
              t(
                "Children share what would help. For ages 6–9, parents and teachers speak with the child and manage the process.",
                "Watoto hueleza mahitaji yao. Kwa miaka 6–9, wazazi na walimu huzungumza na mtoto na kusimamia mchakato.",
              ),
            ],
            [
              ShieldCheck,
              t("Plan together", "Panga pamoja"),
              t(
                "A focal teacher checks needs privately and agrees on practical support with the school.",
                "Mwalimu mlezi hukagua mahitaji kwa faragha na kupanga msaada pamoja na shule.",
              ),
            ],
            [
              HeartHandshake,
              t("Follow through", "Fuatilia"),
              t(
                "Partners offer resources. Schools confirm what arrived and share reviewed group results.",
                "Washirika hutoa rasilimali. Shule huthibitisha kilichofika na kutoa matokeo ya jumla yaliyohakikiwa.",
              ),
            ],
          ].map(([icon, title, copy]) => {
            const Icon = icon as typeof Speech;
            return (
              <article key={String(title)}>
                <Icon />
                <h3>{String(title)}</h3>
                <p>{String(copy)}</p>
              </article>
            );
          })}
        </div>
      </Block>
      <section className="wrap section reveal">
        <div className="sectionTitle">
          <h2>{t("Upcoming events", "Matukio yajayo")}</h2>
          <Link to="/events">{t("All visits", "Ziara zote")}</Link>
        </div>
        <EventList />
      </section>
      <div className="tint">
        <Block title={t("Our safeguarding promise", "Ahadi yetu ya ulinzi")}>
          <p>
            {t(
              "We keep private reports away from public pages and partners. We share only reviewed, grouped information about impact.",
              "Taarifa binafsi za ulinzi hazionyeshwi hadharani wala kwa washirika. Tunashiriki matokeo ya jumla yaliyohakikiwa tu.",
            )}
          </p>
          <div className="actions">
            <CTA icon={LockKeyhole} to="/privacy">
              {t("How we protect children", "Tunavyowalinda watoto")}
            </CTA>
            <CTA icon={HandHeart} to="/partners">
              {t("Become a partner", "Kuwa mshirika")}
            </CTA>
          </div>
        </Block>
      </div>
    </>
  );
}
export function Programs() {
  const t = useText();
  return (
    <>
      <Intro
        title={t("Our programs", "Programu zetu")}
        copy={t(
          "Three connected programmes for rights, participation and essential support.",
          "Programu tatu zinazounganisha haki, ushiriki na msaada muhimu.",
        )}
      />
      <div className="section">
        <Cards />
      </div>
      <Ages />
      <Block title={t("Upcoming events", "Matukio yajayo")}>
        <EventList />
      </Block>
    </>
  );
}
export function ProgramPage() {
  const t = useText(),
    { slug } = useParams(),
    p = programs(t).find((x) => x.slug === ({ "menstrual-support": "sauti-access", "voice-and-safety": "sauti-yangu", "accessible-visits": "sauti-access", "early-years": "haki-yangu" } as Record<string,string>)[slug || ""] || x.slug === slug);
  if (!p) return <Programs />;
  return (
    <>
      <Intro title={p.title} copy={p.copy} />
      <div className="wrap section split">
        <img className="detailPhoto" src={p.img} alt="" />
        <div>
          <h2>
            {t("Ages", "Miaka")} {p.age}
          </h2>
          <p>{p.detail}</p>
          <div className="actions">
            <CTA icon={School} to="/schools">
              {t("For schools", "Kwa shule")}
            </CTA>
            <CTA
              icon={HeartHandshake}
              to={p.slug === "sauti-access" ? "/events" : "/partners"}
            >
              {p.slug === "sauti-access"
                ? t("View events", "Ona matukio")
                : t("Get involved", "Shiriki")}
            </CTA>
          </div>
        </div>
      </div>
      <ProgramGuide slug={p.slug} />
      <div className="wrap section">
        <Link to="/programs">{t("All programs", "Programu zote")}</Link>
      </div>
    </>
  );
}
export function EventList({ partner = false }: { partner?: boolean }) {
  const t = useText(),
    [offset, set] = useState(0),
    row = useRef<HTMLDivElement>(null);
  const move = (sign: number) => {
    const el = row.current;
    if (el)
      el.scrollBy({
        left: sign * ((el.firstElementChild?.clientWidth || 0) + 16),
        behavior: matchMedia("(prefers-reduced-motion:reduce)").matches
          ? "instant"
          : "smooth",
      });
  };
  return (
    <Load<S["PublicVisit"][]> path={"/public/events?offset=" + offset}>
      {(items) => (
        <>
          {!items.length && (
            <p>
              {t(
                "No more visits have been published.",
                "Hakuna ziara nyingine zilizochapishwa.",
              )}
            </p>
          )}
          {items.length > 1 && (
            <div className="eventBtns">
              <button
                aria-label={t("Previous event", "Tukio lililopita")}
                onClick={() => move(-1)}
              >
                <ChevronLeft />
              </button>
              <button
                aria-label={t("Next event", "Tukio lijalo")}
                onClick={() => move(1)}
              >
                <ChevronRight />
              </button>
            </div>
          )}
          <div ref={row} className="visits">
            {items.map((v) => {
              const format = (opts: Intl.DateTimeFormatOptions) =>
                new Intl.DateTimeFormat(t("en-TZ", "sw-TZ"), {
                  timeZone: "Africa/Dar_es_Salaam",
                  ...opts,
                }).format(new Date(v.starts_at));
              return (
                <Link
                  key={v.id}
                  to={(partner ? "/partner" : "") + "/events/" + v.id}
                >
                  <time dateTime={v.starts_at}>
                    {format({ month: "short" })}
                    <strong>{format({ day: "numeric" })}</strong>
                    {format({
                      hour: "numeric",
                      minute: "2-digit",
                      hour12: false,
                    })}
                  </time>
                  <small>{date(v.starts_at, t)}</small>
                  <h3>{t(v.title_en, v.title_sw)}</h3>
                  <Features event={v} />
                  <b>{t("Visit details", "Maelezo ya ziara")}</b>
                </Link>
              );
            })}
          </div>
          <Pager {...{ offset, set, count: items.length }} />
        </>
      )}
    </Load>
  );
}
export function Pager({
  offset,
  set,
  count,
}: {
  offset: number;
  set: (x: number) => void;
  count: number;
}) {
  const t = useText();
  return (
    <div className="actions">
      {offset > 0 && (
        <button className="btn" onClick={() => set(offset - 50)}>
          <ChevronLeft />
          {t("Previous", "Iliyopita")}
        </button>
      )}
      {count === 50 && (
        <button className="btn" onClick={() => set(offset + 50)}>
          {t("Next", "Inayofuata")}
          <ChevronRight />
        </button>
      )}
    </div>
  );
}
export function date(v: string, t: T) {
  return (
    new Intl.DateTimeFormat(t("en-TZ", "sw-TZ"), {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "Africa/Dar_es_Salaam",
    }).format(new Date(v)) + " EAT"
  );
}
export const featureNames = (t: T) => ({
  sign_language_interpreter: t("Sign language", "Lugha ya alama"),
  wheelchair_accessible: t(
    "Wheelchair access",
    "Njia ya kiti cha magurudumu",
  ),
  braille_materials: t("Braille", "Nukta nundu"),
  audio_description: t("Audio description", "Maelezo ya sauti"),
  accessible_toilet: t("Accessible toilet", "Choo rafiki"),
  transport: t("Transport", "Usafiri"),
});
function Features({ event }: { event: S["PublicVisit"] }) {
  const t = useText(),
    names = featureNames(t);
  return (
    <ul>
      {Object.entries(names).map(([k, name]) => (
        <li key={k}>
          {event.features?.some((f) => f === k) ? <Check /> : <span>– </span>}
          {name}
          {!event.features?.some((f) => f === k) &&
            t(" (unconfirmed)", " (bado)")}
        </li>
      ))}
    </ul>
  );
}
export function Events({ token }: { token?: string }) {
  const t = useText();
  return (
    <>
      {!token && (
        <Intro
          title={t("Accessible visits & events", "Ziara na matukio jumuishi")}
          copy={t(
            "Explore school-approved activities and their accessibility arrangements. Times are in East Africa Time.",
            "Angalia shughuli zilizoidhinishwa na huduma za ufikivu. Saa ni za Afrika Mashariki.",
          )}
        />
      )}
      <Block title={t("Upcoming events", "Matukio yajayo")}>
        <EventList partner={!!token} />
      </Block>
      <div id="host">
        <Block title={t("Host a visit", "Andaa ziara")}>
          <RequestForm type="event-requests" token={token} />
        </Block>
      </div>
    </>
  );
}
export function Visit({ token }: { token?: string }) {
  const { id } = useParams(),
    t = useText();
  return (
    <div className="wrap section">
      <Load<S["PublicVisit"]>
        path={"/public/events/" + encodeURIComponent(id || "")}
      >
        {(v) => (
          <div className="split">
            <div>
              <h2>{t(v.title_en, v.title_sw)}</h2>
              <b>{date(v.starts_at, t)}</b>
              <p>{t(v.description_en, v.description_sw)}</p>
              <Features event={v} />
            </div>
            <div>
              <h2>{t("Join or support", "Shiriki au saidia")}</h2>
              <RequestForm
                key={v.id}
                type="event-requests"
                visit={v.id}
                token={token}
              />
            </div>
          </div>
        )}
      </Load>
    </div>
  );
}
export function ReachMetrics() {
  const t = useText();
  return <section className="wrap reach-band" aria-label={t("Verified reach", "Matokeo yaliyothibitishwa")}>
    <div className="sectionTitle"><h2>{t("Our reach", "Tumewafikia wangapi")}</h2><Link to="/stories">{t("Impact reports", "Ripoti za matokeo")}</Link></div>
    {preview ? <><div className="reach-grid">{[t("Children reached","Watoto waliofikiwa"),t("Schools reached","Shule zilizofikiwa"),t("Communities reached","Jamii zilizofikiwa")].map(label=><div key={label}><strong>—</strong><span>{label}</span></div>)}</div><p className="reach-note">{t("Awaiting verified pilot results.","Tunasubiri matokeo yaliyothibitishwa ya majaribio.")}</p></> : <Load<S["ReachSnapshot"]> path="/public/reach">{(data) => <>
      <div className="reach-grid">
        {[
          [t("Children reached", "Watoto waliofikiwa"), data.counts ? data.counts.children_reached_at_least.toLocaleString() + "+" : "—"],
          [t("Schools reached", "Shule zilizofikiwa"), data.counts?.schools_reached ?? "—"],
          [t("Communities reached", "Jamii zilizofikiwa"), data.counts?.communities_reached ?? "—"]
        ].map(([label,value]) => <div key={label}><strong>{value}</strong><span>{label}</span></div>)}
      </div>
      <p className="reach-note">{data.published_at ? t("Reviewed snapshot · ", "Matokeo yaliyohakikiwa · ") + date(data.published_at, t) : t("Awaiting verified pilot results. No invented numbers.", "Tunasubiri matokeo yaliyothibitishwa ya majaribio.")}</p>
      <small>{t("Counts reflect verified school learner records receiving support, deduplicated across programmes. Small groups are withheld for privacy; reach is not proof of improved outcomes.", "Idadi inahusu kumbukumbu za wanafunzi waliopata msaada, bila kuhesabu programu mara mbili. Makundi madogo hayatajwi kwa faragha; kufikiwa si uthibitisho wa mabadiliko.")}</small>
    </>}</Load>}
  </section>;
}
export function Impact() {
  const t = useText();
  return (
    <>
      <ReachMetrics />
      <Load<S["Public"]> path="/public/impact">
        {(stats) => (
          <div className="stats">
            <h3>
              {stats.approved_cards}{" "}
              {t("approved learning cards", "kadi za elimu zilizoidhinishwa")}
            </h3>
            <p>
              {stats.outcomes
                ? t(
                    "Confirmed deliveries of at least ",
                    "Zimepokelewa angalau pedi ",
                  ) +
                  stats.outcomes.pads_delivered_at_least +
                  t(" pads.", ".")
                : t(
                    "Pilot outcomes have yet to be published.",
                    "Matokeo ya majaribio bado hayajachapishwa.",
                  )}
            </p>
            <small>{date(stats.as_of, t)}</small>
          </div>
        )}
      </Load>
      <Articles kind="updates" />
    </>
  );
}
function Articles({ kind }: { kind: string }) {
  const t = useText();
  return (
    <Load<S["Published"][]> path={"/public/" + kind}>
      {(rows) =>
        rows.length ? (
          rows.map((row) => (
            <article key={row.id} className="paper">
              <h3>{t(row.title_en, row.title_sw)}</h3>
              <p>{t(row.description_en, row.description_sw)}</p>
              <small>{date(row.published, t)}</small>
            </article>
          ))
        ) : (
          <p>
            {kind === "stories"
              ? t(
                  "No reviewed stories yet.",
                  "Hakuna simulizi zilizohakikiwa bado.",
                )
              : t(
                  "No pilot updates published yet.",
                  "Hakuna habari za majaribio bado.",
                )}
          </p>
        )
      }
    </Load>
  );
}
export function Page({ page }: { page: string }) {
  const t = useText();
  if (page === "stories")
    return (
      <>
        <Intro
          title={t("Stories & impact", "Simulizi na matokeo")}
          copy={t(
            "We publish approved stories without identifying children.",
            "Tunachapisha simulizi zilizoidhinishwa bila kuwatambulisha watoto.",
          )}
        />
        <Chapter id="updates" title={t("Pilot updates", "Habari za majaribio")}>
          <Impact />
        </Chapter>
        <Block title={t("School stories", "Simulizi za shule")}>
          <Articles kind="stories" />
        </Block>
      </>
    );
  if (page === "privacy")
    return (
      <>
        <Intro
          title={t("Safeguarding & privacy", "Ulinzi na faragha")}
          copy={t(
            "Every child deserves to feel safe and be heard.",
            "Kila mtoto ana haki ya kujisikia salama na kusikilizwa.",
          )}
        />
        <Chapter
          id="consent"
          title={t("Who gives permission?", "Nani anatoa ridhaa?")}
        >
          <p>
            {t(
              "Ages 6–9 receive support through teachers and parents or guardians. Ages 10–19 may receive school-issued access. School approval and legally required parent or guardian consent must be verified before any real child data is collected. Learners aged 18 or 19 give their own consent.",
              "Wenye miaka 6–9 hupata msaada kupitia walimu na wazazi au walezi. Wenye miaka 10–19 wanaweza kupata akaunti kutoka shuleni. Idhini ya shule na ridhaa inayohitajika kisheria kutoka kwa mzazi au mlezi lazima zithibitishwe kabla ya kukusanya taarifa halisi za watoto. Wenye miaka 18 au 19 hutoa ridhaa yao wenyewe.",
            )}
          </p>
          <h3>{t("Private reports", "Taarifa za faragha")}</h3>
          <p>
            {t(
              "Only the assigned trained female teacher and assigned social welfare officer can read a case. Other students, partners and the public have no access.",
              "Mwalimu mlezi wa kike aliyefunzwa na afisa ustawi waliopangiwa suala hilo pekee wanaweza kulisoma. Wanafunzi wengine, washirika na umma hawawezi kuliona.",
            )}
          </p>
          <h3>{t("Protecting information", "Kulinda taarifa")}</h3>
          <p>
            {t(
              "We limit information collected and encrypt sensitive messages. Ask your school about withdrawing consent. Use the contact form for privacy questions only. Never include names of children or confidential reports.",
              "Tunakusanya taarifa chache na kulinda ujumbe nyeti kwa usimbaji fiche. Uliza shule kuhusu kuondoa ridhaa. Kwa maswali ya faragha tumia fomu ya mawasiliano bila majina ya watoto au taarifa za siri.",
            )}
          </p>
          <h3>{t("Images and privacy", "Picha na faragha")}</h3>
          <p>
            {t(
              "We publish photographs of real adults only with permission. Illustrations that show children are AI-generated and do not depict actual children or prove participation.",
              "Tunachapisha picha za watu wazima halisi pekee kwa ruhusa. Vielelezo vya watoto vinatengenezwa na akili bandia na havionyeshi watoto halisi wala kuthibitisha ushiriki.",
            )}
          </p>
          <p>
            <Link to="/privacy-policy">
              {t("Read our Privacy Policy", "Soma Sera ya Faragha")}
            </Link>
            {" · "}
            <Link to="/terms-of-use">
              {t("Terms of Use", "Masharti ya Matumizi")}
            </Link>
          </p>
          <h3 id="access">{t("Accessibility", "Ufikivu")}</h3>
          <p>
            {t(
              "Use the accessibility button in the header for large text and high contrast. Switch between English and Kiswahili on every page. If a page is hard to use, tell us which part you need help with.",
              "Tumia kitufe cha ufikivu juu ya ukurasa kuongeza ukubwa wa maandishi au kubadili utofauti wa rangi. Unaweza kutumia Kiswahili au Kiingereza. Ukipata ugumu kwenye ukurasa, tuambie sehemu unayohitaji msaada.",
            )}
          </p>
          <CTA icon={Mail} to="/contact">
            {t("Contact Sauti", "Wasiliana na Sauti")}
          </CTA>
        </Chapter>
      </>
    );
  if (page === "about") return <About />;
  const school = page === "schools",
    contact = page === "contact";
  return (
    <>
      <Intro
        title={
          school
            ? t("For schools", "Kwa shule")
            : contact
              ? t("Contact Sauti", "Wasiliana na Sauti")
              : t("For partners & NGOs", "Kwa washirika na mashirika")
        }
        copy={
          school
            ? t(
                "Join our proposed Dar es Salaam pilot for inclusive primary and secondary schools.",
                "Shiriki katika majaribio yanayopangwa kwa shule jumuishi za msingi na sekondari Dar es Salaam.",
              )
            : contact
              ? t(
                  "Reach our team with general questions.",
                  "Wasiliana na timu yetu kwa maswali ya kawaida.",
                )
              : t(
                  "Help children stay in school and participate on equal terms.",
                  "Saidia watoto waendelee na shule na kushiriki kwa usawa.",
                )
        }
      />
      <div className="wrap split section">
        <div>
          {contact ? (
            <>
              <h2>Dar es Salaam, Tanzania</h2>
              <p>
                <Mail />{" "}
                {t("Email address pending", "Anwani ya barua pepe itawekwa")}
              </p>
              <p>
                <MessageCircle /> WhatsApp ·{" "}
                {t("Number pending", "Namba itawekwa")}
              </p>
            </>
          ) : school ? (
            <>
              <h2>{t("What schools receive", "Shule zinapata nini?")}</h2>
              <p>
                {t(
                  "Plan supplies, identify barriers to participation and coordinate visits with trusted partners.",
                  "Panga vifaa, tambua vikwazo vya ushiriki na ratibu ziara na washirika wa kuaminika.",
                )}
              </p>
              <h3 id="requirements">
                {t("Pilot requirements", "Mahitaji ya majaribio")}
              </h3>
              <p>
                {t(
                  "School leadership must designate a trained female focal teacher, provide a private accessible space and agree on consent and safeguarding procedures. The focal teacher handles requests discreetly and coordinates referrals with a welfare officer.",
                  "Uongozi uteue mwalimu mlezi wa kike aliyefunzwa, utoe sehemu ya faragha inayofikika na ukubali taratibu za ridhaa na ulinzi. Mwalimu hushughulikia maombi kwa faragha na kushirikiana na afisa ustawi.",
                )}
              </p>
              <Link to="/privacy">
                {t("Read our safeguarding approach", "Soma kuhusu ulinzi")}
              </Link>
            </>
          ) : (
            <>
              <h2>{t("Ways to partner", "Njia za kushirikiana")}</h2>
              <p>
                {t(
                  "We welcome inquiries from the Ministry of Community Development, Gender, Women and Special Groups, UNICEF, NGOs, donors and companies, ward, district and regional education officers interested in inclusive education, gender equality, disability and social inclusion (GEDSI), and ending child marriage.",
                  "Tunakaribisha Wizara ya Maendeleo ya Jamii, Jinsia, Wanawake na Makundi Maalum, UNICEF, mashirika, wafadhili na kampuni, maafisa elimu wa kata, wilaya na mkoa kusaidia elimu jumuishi, usawa wa kijinsia, ujumuishi na kutokomeza ndoa za utotoni.",
                )}
              </p>
              <p>
                {t(
                  "Review approved institutional needs in the partner portal, pledge resources, provide interpreters, support wheelchair repair or accessible facilities, and follow confirmed delivery. Fund the pilot or host accessible visits.",
                  "Angalia mahitaji yaliyoidhinishwa kwenye akaunti ya mshirika, ahidi rasilimali, toa wakalimani, saidia matengenezo ya viti vya magurudumu au miundombinu jumuishi na fuatilia upokeaji. Fadhili majaribio au andaa ziara.",
                )}
              </p>
              <div className="actions">
                <CTA to="/register" icon={Users}>
                  {t("Register as partner", "Jisajili kama mshirika")}
                </CTA>
                <button disabled className="btn">
                  <Download />
                  {t("Concept note pending", "Andiko linaandaliwa")}
                </button>
              </div>
            </>
          )}
        </div>
        <div id="apply">
          <h2>
            {school
              ? t("Join the pilot", "Jiunge na majaribio")
              : contact
                ? t("Send a message", "Tuma ujumbe")
                : t("Partnership inquiry", "Omba ushirikiano")}
          </h2>
          <RequestForm
            type={
              school
                ? "pilot-applications"
                : contact
                  ? "contact"
                  : "partnership-inquiries"
            }
          />
        </div>
      </div>
    </>
  );
}
