import { Link, useParams } from "react-router-dom";
import { useState } from "react";
import {
  BookOpen,
  GraduationCap,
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
import { type T, type S, Block, Intro, CTA, Load, useText } from "./shared";
import { RequestForm } from "./portal";
import hero from "./images/hero.webp";
import a from "./images/program-0.webp";
import b from "./images/program-1.webp";
import c from "./images/program-2.webp";
import d from "./images/program-3.webp";

export const programs = (t: T) => [
  {
    slug: "menstrual-support",
    title: t("Menstrual support", "Msaada wa hedhi"),
    img: a,
    icon: HandHeart,
    age: "10–19",
    copy: t(
      "Ask for supplies privately and learn about periods in an accessible format.",
      "Omba vifaa kwa faragha na ujifunze kuhusu hedhi kwa njia inayokufaa.",
    ),
    detail: t(
      "A designated female teacher handles requests privately. Schools track supplies so they can plan ahead. Partners can offer kits without receiving girls’ names or individual requests.",
      "Mwalimu mlezi wa kike hupokea maombi kwa faragha. Shule hufuatilia akiba ili kupanga mapema. Washirika wanaweza kutoa vifaa bila kuona majina au maombi ya wasichana.",
    ),
  },
  {
    slug: "voice-and-safety",
    title: t("Student voice & safety", "Sauti na usalama"),
    img: b,
    icon: Speech,
    age: "10–19",
    copy: t(
      "Help girls speak up, know their rights and find trusted adults.",
      "Wasaidie wasichana kueleza mawazo, kujua haki na kupata msaada.",
    ),
    detail: t(
      "An inaccessible classroom, bullying or pressure to marry can interrupt a girl’s education. Schools can listen to suggestions and use a separate confidential process for safety concerns.",
      "Darasa lisilofikika, uonevu au shinikizo la kuolewa vinaweza kukatiza elimu. Shule zinaweza kusikiliza mapendekezo na kushughulikia masuala ya usalama kwa faragha.",
    ),
  },
  {
    slug: "accessible-visits",
    title: t("Accessible visits & events", "Ziara na matukio jumuishi"),
    img: c,
    icon: CalendarDays,
    age: "10–19",
    copy: t(
      "Plan activities with interpreters, accessible spaces and transport in mind.",
      "Panga shughuli zenye wakalimani, maeneo yanayofikika na usafiri.",
    ),
    detail: t(
      "Schools review each visit before students take part. Partners can propose a trip or offer support. Public listings show the arrangements that organizers have confirmed.",
      "Shule hupitia kila ziara kabla ya wanafunzi kushiriki. Washirika wanaweza kupendekeza ziara au kutoa msaada. Matukio yanaonyesha huduma zilizothibitishwa.",
    ),
  },
  {
    slug: "early-years",
    title: t("Early years support", "Msaada wa miaka ya awali"),
    img: d,
    icon: BookOpen,
    age: "6–9",
    copy: t(
      "Teachers and parents work together. Children in this group do not use the app.",
      "Walimu na wazazi hushirikiana. Watoto wa kundi hili hawatumii programu.",
    ),
    detail: t(
      "With a guardian’s consent, a teacher can follow up on attendance, barriers to learning and assistive devices that need attention. Adults can share rights stories with a child.",
      "Kwa ridhaa ya mzazi au mlezi, mwalimu hufuatilia mahudhurio, vikwazo vya kujifunza na vifaa saidizi vinavyohitaji matengenezo. Watu wazima wanaweza kumsomea mtoto hadithi za haki.",
    ),
  },
];
function Ages() {
  const t = useText();
  return (
    <div className="ages wrap">
      {[
        [
          BookOpen,
          "6–9",
          t("Early years", "Miaka ya awali"),
          t("Std 1–4 · Teacher & parent led", "Darasa 1–4 · Walimu na wazazi"),
        ],
        [
          School,
          "10–12",
          t("Upper primary", "Msingi wa juu"),
          t("Standard 5–7", "Darasa la 5–7"),
        ],
        [
          GraduationCap,
          "13–19",
          t("Secondary", "Sekondari"),
          t("O-Level & A-Level · Main focus", "Kidato 1–6 · Kipaumbele"),
        ],
      ].map(([ico, age, name, desc]) => {
        const Icon = ico as typeof BookOpen;
        return (
          <div key={String(age)}>
            <Icon />
            <div>
              <strong>{String(name)}</strong>
              <span>{t(String(age) + " years", "Miaka " + String(age))}</span>
              <small>{String(desc)}</small>
            </div>
          </div>
        );
      })}
    </div>
  );
}
function Cards() {
  const t = useText();
  return (
    <div className="cards">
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
export function Home() {
  const t = useText();
  return (
    <>
      <section className="hero">
        <img
          fetchPriority="high"
          className="cover"
          src={hero}
          alt={t(
            "Two students laughing together after class",
            "Wanafunzi wawili wakicheka pamoja baada ya somo",
          )}
        />
        <div className="wrap">
          <div className="kicker">
            <i />
            {t("Inclusive education in Tanzania", "Elimu jumuishi Tanzania")}
          </div>
          <h1>
            {t("Every girl.", "Kila msichana.")}
            <br />
            <em>{t("Every voice.", "Kila sauti.")}</em>
          </h1>
          <p>
            {t(
              "We help girls with disabilities stay in school, know their rights and be heard.",
              "Tunawasaidia wasichana wenye ulemavu kuendelea na shule, kujua haki zao na kusikilizwa.",
            )}
          </p>
          <div className="actions">
            <CTA to="/partners" icon={HeartHandshake}>
              {t("Partner with us", "Shirikiana nasi")}
            </CTA>
            <CTA to="/programs" icon={BookOpen} alt>
              {t("Our programs", "Programu zetu")}
            </CTA>
          </div>
        </div>
      </section>
      <Ages />
      <section className="wrap section split">
        <h2>
          {t(
            "What gets in the way of school?",
            "Nini huzuia wasichana kusoma?",
          )}
        </h2>
        <p>
          {t(
            "A lesson without interpretation. A toilet that a wheelchair cannot reach. A girl afraid to report violence or pressure to marry. Sauti brings girls, schools and trusted partners together to address these barriers.",
            "Somo bila mkalimani. Choo kisichofikika kwa kiti cha magurudumu. Msichana anayeogopa kuripoti ukatili au shinikizo la kuolewa. Sauti huunganisha wasichana, shule na washirika ili kuondoa vikwazo hivi.",
          )}
        </p>
      </section>
      <div className="tint">
        <Block title={t("Our programs", "Programu zetu")}>
          <Cards />
        </Block>
      </div>
      <Block title={t("How it works", "Inavyofanya kazi")}>
        <div className="cols">
          {[
            [
              Speech,
              t("Listen", "Sikiliza"),
              t(
                "Girls share what would help. For ages 6–9, parents and teachers speak with the child and manage the process.",
                "Wasichana hueleza mahitaji yao. Kwa miaka 6–9, wazazi na walimu huzungumza na mtoto na kusimamia mchakato.",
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
      <section className="story">
        <img loading="lazy" src={b} alt="" />
        <div className="wrap">
          <h2>{t("Starting in Dar es Salaam", "Tunaanzia Dar es Salaam")}</h2>
          <p>
            {t(
              "Our proposed pilot focuses on girls’ secondary schools. Jangwani Girls Secondary School is one potential school. Participation has yet to be confirmed.",
              "Tunapanga kuanza na shule za sekondari za wasichana. Jangwani ni mojawapo ya shule tunazopendekeza. Ushiriki bado haujathibitishwa.",
            )}
          </p>
          <CTA to="/schools" icon={School}>
            {t("Join the pilot", "Jiunge na majaribio")}
          </CTA>
        </div>
      </section>
      <Block title={t("Upcoming accessible visits", "Ziara jumuishi zijazo")}>
        <EventList />
      </Block>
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
              {t("How we protect girls", "Tunavyowalinda wasichana")}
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
          "Four ways to help girls take part in school life.",
          "Njia nne za kusaidia wasichana kushiriki shuleni.",
        )}
      />
      <div className="wrap section">
        <Cards />
      </div>
      <Ages />
    </>
  );
}
export function ProgramPage() {
  const t = useText(),
    { slug } = useParams(),
    p = programs(t).find((x) => x.slug === slug);
  if (!p) return <Programs />;
  return (
    <>
      <Intro title={p.title} copy={p.copy} />
      <div className="wrap section split">
        <img src={p.img} alt="" />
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
              to={p.img === c ? "/events" : "/partners"}
            >
              {p.img === c
                ? t("View events", "Ona matukio")
                : t("Get involved", "Shiriki")}
            </CTA>
          </div>
        </div>
      </div>
    </>
  );
}
export function EventList({ partner = false }: { partner?: boolean }) {
  const t = useText(),
    [offset, set] = useState(0);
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
          <div className="cards visits">
            {items.map((v) => (
              <Link
                key={v.id}
                to={(partner ? "/partner" : "") + "/events/" + v.id}
              >
                <div>
                  <b>
                    <CalendarDays />
                    {date(v.starts_at, t)}
                  </b>
                  <h3>{t(v.title_en, v.title_sw)}</h3>
                  <Features event={v} />
                </div>
              </Link>
            ))}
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
function Features({ event }: { event: S["PublicVisit"] }) {
  const t = useText(),
    names = {
      sign_language_interpreter: t("Sign language", "Lugha ya alama"),
      wheelchair_accessible: t(
        "Wheelchair access",
        "Njia ya kiti cha magurudumu",
      ),
      braille_materials: t("Braille", "Nukta nundu"),
      audio_description: t("Audio description", "Maelezo ya sauti"),
      accessible_toilet: t("Accessible toilet", "Choo rafiki"),
      transport: t("Transport", "Usafiri"),
    };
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
      <Block title={t("Host a visit", "Andaa ziara")}>
        <RequestForm type="event-requests" token={token} />
      </Block>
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
              <RequestForm type="event-requests" visit={v.id} token={token} />
            </div>
          </div>
        )}
      </Load>
    </div>
  );
}
export function Impact() {
  const t = useText();
  return (
    <>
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
        <Block title={t("Pilot updates", "Habari za majaribio")}>
          <Impact />
        </Block>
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
            "Every girl deserves to feel safe and be heard.",
            "Kila msichana ana haki ya kujisikia salama na kusikilizwa.",
          )}
        />
        <Block title={t("Who gives permission?", "Nani anatoa ridhaa?")}>
          <p>
            {t(
              "Ages 6–9 require parent or guardian consent. Teachers and parents manage support. Children do not sign in. Ages 10–19 use school-issued access with school consent.",
              "Miaka 6–9 huhitaji ridhaa ya mzazi au mlezi. Walimu na wazazi husimamia msaada. Watoto hawaingii kwenye programu. Miaka 10–19 huhitaji ridhaa na akaunti kutoka shuleni.",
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
          <CTA icon={Mail} to="/contact">
            {t("Contact Sauti", "Wasiliana na Sauti")}
          </CTA>
        </Block>
      </>
    );
  if (page === "about")
    return (
      <>
        <Intro
          title={t("About Sauti", "Kuhusu Sauti")}
          copy={t(
            "Sauti means voice in Kiswahili. We work towards inclusive education for girls with disabilities in Tanzania.",
            "Sauti hujitahidi kukuza elimu jumuishi kwa wasichana wenye ulemavu Tanzania.",
          )}
        />
        <div className="wrap split section">
          <img src={d} alt="" />
          <div>
            <h2>{t("Our mission", "Dhamira yetu")}</h2>
            <p>
              {t(
                "Help girls stay in school through accessible learning, menstrual support and protection from violence and child marriage.",
                "Kuwasaidia wasichana kuendelea na masomo kupitia elimu jumuishi, msaada wa hedhi na ulinzi dhidi ya ukatili na ndoa za utotoni.",
              )}
            </p>
            <h3>{t("Our vision", "Maono yetu")}</h3>
            <p>
              {t(
                "Every girl can learn, speak and participate safely.",
                "Kila msichana ajifunze, aseme na ashiriki kwa usalama.",
              )}
            </p>
            <h3>
              {t(
                "Why girls with disabilities?",
                "Kwa nini wasichana wenye ulemavu?",
              )}
            </h3>
            <p>
              {t(
                "Disability and gender barriers can overlap. We begin by listening, then work with families and schools to make support accessible.",
                "Vikwazo vya ulemavu na jinsia vinaweza kuambatana. Tunaanza kwa kusikiliza na kushirikiana na familia na shule ili msaada ufikike.",
              )}
            </p>
            <h3>{t("Our team", "Timu yetu")}</h3>
            <p>
              {t(
                "Team profiles are being prepared.",
                "Taarifa za timu zinaandaliwa.",
              )}
            </p>
          </div>
        </div>
      </>
    );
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
                "Join our proposed Dar es Salaam pilot for girls’ secondary schools.",
                "Shiriki katika majaribio yanayopangwa kwa shule za sekondari za wasichana Dar es Salaam.",
              )
            : contact
              ? t(
                  "Reach our team with general questions.",
                  "Wasiliana na timu yetu kwa maswali ya kawaida.",
                )
              : t(
                  "Help girls stay in school and participate on equal terms.",
                  "Saidia wasichana waendelee na shule na kushiriki kwa usawa.",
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
              <h3>{t("Pilot requirements", "Mahitaji ya majaribio")}</h3>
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
                  "We welcome inquiries from the Ministry of Community Development, Gender, Women and Special Groups, UNICEF, NGOs, donors and companies interested in girls’ education, gender equality, disability and social inclusion (GEDSI), and ending child marriage.",
                  "Tunakaribisha Wizara ya Maendeleo ya Jamii, Jinsia, Wanawake na Makundi Maalum, UNICEF, mashirika, wafadhili na kampuni kusaidia elimu ya wasichana, usawa wa kijinsia, ujumuishi na kutokomeza ndoa za utotoni.",
                )}
              </p>
              <p>
                {t(
                  "Fund the pilot, supply pads or kits, provide interpreters, host accessible visits or contribute technical support.",
                  "Fadhili majaribio, toa pedi, vifaa au wakalimani, andaa ziara jumuishi au toa msaada wa kiufundi.",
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
        <div>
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
