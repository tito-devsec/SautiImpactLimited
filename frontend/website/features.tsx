import { Link } from "react-router-dom";
import { useText, CTA } from "./shared";
import {
  BookOpen,
  ShieldCheck,
  School,
  HandHeart,
  HeartHandshake,
  CalendarDays,
  Users,
  Speech,
  LockKeyhole,
  Accessibility,
} from "lucide-react";
import { useEffect, useState } from "react";
import hero from "./images/hero.webp";
import classroom from "./images/program-1.webp";
import teacher from "./images/school.webp";
import kits from "./images/kits.webp";
import trip from "./images/visit.webp";

export function Hero({ paused }: { paused: boolean }) {
  const t = useText(),
    [animated, animate] = useState(false);
  useEffect(() => {
    const motion = matchMedia(
      "(min-width: 800px) and (prefers-reduced-motion: no-preference)",
    );
    const update = () =>
      animate(
        !paused &&
          motion.matches &&
          !(navigator as Navigator & { connection?: { saveData?: boolean } })
            .connection?.saveData,
      );
    update();
    motion.addEventListener("change", update);
    return () => motion.removeEventListener("change", update);
  }, [paused]);
  return (
    <section className="hero">
      <img
        className="cover"
        fetchPriority="high"
        src={hero}
        alt={t(
          "Illustration of schoolchildren, including a wheelchair user",
          "Picha ya mfano ya wanafunzi, akiwemo anayetumia kiti cha magurudumu",
        )}
      />
      {animated && (
        <img
          className="cover second"
          src={classroom}
          alt=""
          fetchPriority="low"
        />
      )}
      <div className="wrap">
        <h1>
          {t("Every child.", "Kila mtoto.")}{" "}
          <span>{t("Every voice.", "Kila sauti.")}</span>
        </h1>
        <p>
          {t(
            "An open-source AI platform helping children with disabilities in Tanzania access essential resources, know their rights, learn and influence decisions affecting their lives.",
            "Mfumo huria wa akili bandia unaowawezesha watoto wenye ulemavu Tanzania kupata rasilimali, kujua haki zao, kujifunza na kushiriki maamuzi yanayowahusu.",
          )}
        </p>
        <div className="actions">
          <CTA to="/partners" icon={HeartHandshake}>
            {t("Partner with us", "Shirikiana nasi")}
          </CTA>
          <CTA to="/programs" icon={BookOpen}>
            {t("Our programs", "Programu zetu")}
          </CTA>
        </div>
      </div>
    </section>
  );
}
export function Ways() {
  const t = useText();
  return (
    <section>
      <div className="wrap split section">
        <h2>{t("Get involved", "Shiriki")}</h2>
        <p>
          {t(
            "A school can identify what needs to change. A partner can bring supplies, arrange interpretation or open a new place to learn.",
            "Shule inaweza kueleza kinachohitajika. Mshirika anaweza kuleta vifaa, kupanga ukalimani au kuandaa ziara ya kujifunza.",
          )}
        </p>
      </div>
      <div className="photos three">
        {[
          {
            to: "/schools",
            image: teacher,
            title: t("Join the pilot", "Jiunge na majaribio"),
            copy: t(
              "Bring Sauti to your school in Dar es Salaam.",
              "Leta Sauti katika shule yako Dar es Salaam.",
            ),
            link: t("For schools", "Kwa shule"),
          },
          {
            to: "/partners",
            image: kits,
            title: t("Supply kits", "Toa vifaa"),
            copy: t(
              "Help a school keep menstrual supplies on hand.",
              "Saidia shule kuwa na akiba ya vifaa vya hedhi.",
            ),
            link: t("For partners", "Kwa washirika"),
          },
          {
            to: "/events#host",
            image: trip,
            title: t("Host a visit", "Andaa ziara"),
            copy: t(
              "Invite a class to explore a museum, garden or workplace.",
              "Alika darasa kutembelea makumbusho, bustani au mahali pa kazi.",
            ),
            link: t("Plan an event", "Panga tukio"),
          },
        ].map((item) => (
          <Link key={item.to} to={item.to}>
            <img loading="lazy" src={item.image} alt="" />
            <div>
              <h3>{item.title}</h3>
              <p>{item.copy}</p>
              <b>{item.link}</b>
            </div>
          </Link>
        ))}
      </div>
    </section>
  );
}
export function Chapter({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section id={id} className="wrap chapter reveal">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
type Point = { icon: typeof BookOpen; name: string; copy: string };
export function Points({ items }: { items: Point[] }) {
  return (
    <div className="values">
      {items.map(({ icon: Icon, name, copy }) => (
        <article key={name}>
          <Icon />
          <div>
            <h3>{name}</h3>
            <p>{copy}</p>
          </div>
        </article>
      ))}
    </div>
  );
}
export function About() {
  const t = useText();
  return (
    <>
      <div className="intro embossed">
        <div className="wrap">
          <h1>{t("Our story", "Historia yetu")}</h1>
          <p>
            {t(
              "Our mission is to help children with disabilities stay in school, access resources, know their rights and influence decisions that affect them. Boys and girls are included, with special attention to barriers faced by girls.",
              "Dhamira yetu ni kuwasaidia watoto wenye ulemavu kuendelea na shule, kupata rasilimali, kujua haki zao na kutoa maoni. Wavulana na wasichana wote wanashirikishwa, kwa kuzingatia vikwazo vya wasichana.",
            )}
          </p>
        </div>
      </div>
      <Chapter title={t("Our vision", "Maono yetu")} id="vision">
        <p className="statement">
          {t(
            "A Tanzania where every child can access education, participate in decisions and request support with dignity.",
            "Tanzania ambako kila mtoto anaweza kupata elimu, kushiriki maamuzi na kuomba msaada kwa heshima.",
          )}
        </p>
      </Chapter>
      <Chapter title={t("Our values", "Maadili yetu")} id="values">
        <Points
          items={[
            {
              icon: HandHeart,
              name: t("Dignity", "Heshima"),
              copy: t(
                "A student can ask for menstrual supplies without explaining herself in front of her class.",
                "Mwanafunzi anaweza kuomba vifaa vya hedhi bila kueleza mahitaji yake mbele ya darasa.",
              ),
            },
            {
              icon: ShieldCheck,
              name: t("Trust", "Uaminifu"),
              copy: t(
                "We explain who can read a private report before a student shares it.",
                "Tunaeleza nani anaweza kusoma taarifa ya siri kabla ya mwanafunzi kuituma.",
              ),
            },
            {
              icon: Accessibility,
              name: t("Access", "Ufikivu"),
              copy: t(
                "We ask about language, transport and access to toilets while there is still time to plan.",
                "Tunauliza kuhusu lugha, usafiri na upatikanaji wa vyoo mapema ili kuwe na muda wa kupanga.",
              ),
            },
            {
              icon: Speech,
              name: t("Listening", "Kusikiliza"),
              copy: t(
                "Children can tell a teacher what is missing from a lesson or a school activity.",
                "Watoto wanaweza kumweleza mwalimu kinachokosekana katika somo au shughuli ya shule.",
              ),
            },
            {
              icon: Users,
              name: t("Partnership", "Ushirikiano"),
              copy: t(
                "Families, teachers and local organizations each have a role in keeping children in school.",
                "Familia, walimu na mashirika ya hapa nchini wana wajibu wa kuwasaidia watoto kuendelea na shule.",
              ),
            },
          ]}
        />
      </Chapter>
      <Chapter title={t("How it started", "Tulivyoanza")} id="beginnings">
        <p>
          {t(
            "In a boarding school, a girl who needs a pad may have no phone and nowhere private to ask. A classmate who uses sign language may find out on the day of a school trip that no interpreter is coming. Both children know exactly what would help. The question is whether anyone can hear them in time.",
            "Katika shule ya bweni, msichana anayehitaji pedi anaweza kukosa simu na sehemu ya kuomba kwa faragha. Mwenzake anayetumia lugha ya alama anaweza kugundua siku ya ziara kuwa hakuna mkalimani. Wote wanajua wanachohitaji. Je, kuna anayewasikiliza kwa wakati?",
          )}
        </p>
        <p>
          {t(
            "That question shaped Sauti. The name means “voice” in Kiswahili. We started in Dar es Salaam with a plan to connect children to a trusted female teacher through school facilities, so owning a smartphone would never be a condition for asking for help.",
            "Swali hilo ndilo chimbuko la Sauti. Tulianza Dar es Salaam kwa lengo la kuwaunganisha watoto na mwalimu mlezi wa kike kupitia vifaa vya shule, bila kulazimika kumiliki simu janja.",
          )}
        </p>
        <p>
          {t(
            "A school can share a need for supplies or interpretation with a partner while keeping individual requests and safety reports private. For younger children, teachers and parents lead every step.",
            "Shule inaweza kueleza hitaji la vifaa au ukalimani kwa mshirika huku ikitunza siri za maombi na taarifa za usalama. Kwa watoto wadogo, walimu na wazazi huongoza kila hatua.",
          )}
        </p>
        <p>{t("Schools and communities identify needs. Sauti verifies and organizes approved institutional requests; invited NGOs, companies and public-sector stakeholders can respond and track confirmed deliveries. For example, one school may need interpreters and menstrual kits, another accessible toilets or wheelchair repair. These are illustrative needs, not claims about an actual school.", "Shule na jamii hutambua mahitaji. Sauti hupanga maombi yaliyothibitishwa; mashirika, kampuni na wadau wa serikali walioalikwa wanaweza kutoa msaada na kufuatilia upokeaji. Kwa mfano, shule moja inaweza kuhitaji wakalimani na pedi, nyingine choo rafiki au matengenezo ya viti vya magurudumu. Hii ni mifano, si taarifa za shule halisi.")}</p>
        <Link to="/programs">
          {t("Explore our three programs", "Angalia programu zetu tatu")}
        </Link>
      </Chapter>
      <Chapter
        title={t("The Dar es Salaam pilot", "Majaribio Dar es Salaam")}
        id="pilot"
      >
        <div className="split">
          <div>
            <p>
              {t(
                "We plan to start with an inclusive school in Dar es Salaam, with boys and girls eligible across the platform. Jangwani Girls Secondary School is a possible pilot site. Participation is still to be confirmed.",
                "Tunapanga kuanza na shule jumuishi Dar es Salaam, huku wavulana na wasichana wakistahili kushiriki. Shule ya Sekondari ya Wasichana Jangwani inapendekezwa kwa majaribio. Ushiriki wake bado haujathibitishwa.",
              )}
            </p>
            <CTA icon={School} to="/schools">
              {t("Join the pilot", "Jiunge na majaribio")}
            </CTA>
          </div>
          <div>
            <h3>{t("What we will measure", "Tutapima nini?")}</h3>
            <p>
              {t(
                "How often supplies run out, whether visits have the promised access arrangements and how schools act on suggestions. Only reviewed group results will be shared.",
                "Mara ngapi vifaa vinaisha, kama huduma za ufikivu zilizoahidiwa zinapatikana na jinsi shule zinavyofanyia kazi maoni. Tutachapisha matokeo ya jumla yaliyohakikiwa pekee.",
              )}
            </p>
            <Link to="/stories">
              {t("Read pilot updates", "Soma habari za majaribio")}
            </Link>
          </div>
        </div>
      </Chapter>
      <Chapter id="founder" title={t("About the founder", "Kuhusu mwanzilishi")}>
        <div className="split founder">
          <div>
            <h3>Tito Oscar Mwaisengela</h3>
            <p>{t("Founder & software developer", "Mwanzilishi na mtengenezaji wa programu")}</p>
          </div>
          <div>
            <p>
              {t(
                "Tito is a software developer based in Dar es Salaam with a background in full-stack development and cybersecurity. He founded Sauti to help schools and communities make it easier for children with disabilities to access support, learn about their rights and be heard.",
                "Tito ni mtengenezaji wa programu anayeishi Dar es Salaam mwenye uzoefu wa kutengeneza mifumo ya programu na usalama wa kidijitali. Alianzisha Sauti kusaidia shule na jamii kuwawezesha watoto wenye ulemavu kupata msaada, kujifunza haki zao na kusikilizwa.",
              )}
            </p>
            <p>
              {t(
                "His approach brings together accessible technology, privacy and practical school-based services. Sauti's goal is to develop open-source tools that schools and their partners can use even where internet access and access to personal phones are limited.",
                "Mtazamo wake unaunganisha teknolojia inayofikika kwa wote, faragha na huduma zinazotolewa shuleni. Lengo la Sauti ni kutengeneza programu huria ambazo shule na washirika wao wanaweza kutumia hata pale ambapo intaneti na simu binafsi hazipatikani kwa urahisi.",
              )}
            </p>
            <Link to="/contact">{t("Contact Sauti", "Wasiliana na Sauti")}</Link>
          </div>
        </div>
      </Chapter>
      <Chapter id="team" title={t("Our team", "Timu yetu")}>
        <p>
          {t(
            "Sauti Impact Limited is a founder-led project in Dar es Salaam. Team profiles will appear here with permission.",
            "Sauti Impact Limited ni mradi unaoongozwa na mwanzilishi wake Dar es Salaam. Taarifa za timu zitawekwa hapa kwa idhini yao.",
          )}
        </p>
        <Link to="/contact">{t("Contact the team", "Wasiliana na timu")}</Link>
      </Chapter>
    </>
  );
}
export function ProgramGuide({ slug }: { slug: string }) {
  const t = useText();
  const guides: Record<string, Point[]> = {
    "haki-yangu": [
      {icon: BookOpen, name: t("Learn your rights","Jifunze haki zako"), copy: t("Reviewed age-appropriate lessons in English and Kiswahili; audio and sign-language resources when approved.","Masomo yaliyohakikiwa kulingana na umri kwa Kiingereza na Kiswahili; sauti na lugha ya alama vikishaidhinishwa.")},
      {icon: Speech, name: t("Find an answer","Pata jibu"), copy: t("Semantic retrieval is supported with an approved local model. Answers are sourced from reviewed material, not generated legal advice.","Utafutaji wa maana hutumia modeli ya ndani iliyoidhinishwa. Majibu hutoka kwenye taarifa zilizohakikiwa, si ushauri wa kisheria unaobuniwa.")},
      {icon: ShieldCheck, name: t("Ask a trusted adult","Muulize mtu mzima unayemwamini"), copy: t("A teacher or guardian can help children understand the next step safely.","Mwalimu au mlezi anaweza kusaidia mtoto kuelewa hatua inayofuata kwa usalama.")}
    ],
    "sauti-yangu": [
      {icon: Speech, name: t("Share your priorities","Toa vipaumbele vyako"), copy: t("School-issued anonymous suggestion passes protect identity. Priority polls offer icons and text, with optional device-local read-aloud when a suitable voice is installed.","Misimbo ya shule ya kutoa maoni bila jina hulinda utambulisho. Kura za vipaumbele zina alama na maandishi; usomaji wa sauti hutumika ikiwa sauti inayofaa ipo kwenye kifaa.")},
      {icon: School, name: t("Identify repeated needs","Tambua mahitaji yanayojirudia"), copy: t("Aggregate category trends and experimental machine learning help authorized school staff spot unusual weeks, not identify individual children.","Mwenendo wa maoni ya jumla na ujifunzaji wa mashine wa majaribio huwasaidia walimu kutambua wiki zisizo za kawaida, bila kutambua mtoto.")},
      {icon: ShieldCheck, name: t("Track the response","Fuatilia jibu"), copy: t("An anonymous receipt tracks the school response. Private safety cases are handled separately.","Risiti isiyo na jina hufuatilia jibu la shule. Taarifa za usalama hushughulikiwa kando kwa faragha.")}
    ],
    "sauti-access": [
      {icon: School, name: t("Verify needs","Thibitisha mahitaji"), copy: t("Teachers report institutional needs. School leadership independently approves quantities before invited partners see them.","Walimu huripoti mahitaji ya taasisi. Uongozi wa shule huidhinisha kiasi kabla ya washirika walioalikwa kukiona.")},
      {icon: HandHeart, name: t("Plan support","Panga msaada"), copy: t("Partners pledge against remaining needs; verified deliveries update the record. Pad and recurring supply forecasts use past aggregate demand, not child profiles.","Washirika huahidi msaada kwa mahitaji yaliyobaki; upokeaji uliothibitishwa husasisha rekodi. Utabiri wa pedi na vifaa vya kawaida hutumia mahitaji ya jumla, si taarifa za watoto.")},
      {icon: Accessibility, name: t("Include everyone","Jumuisha wote"), copy: t("Akiba ya Dada protects private menstrual requests. All children can benefit from accessible materials, spaces, visits and early-years support.","Akiba ya Dada hulinda maombi ya hedhi kwa faragha. Watoto wote wanaweza kunufaika na vifaa, maeneo, ziara na msaada wa miaka ya awali.")}
    ],
  };
  return <Chapter title={t("How it works", "Inavyofanya kazi")} id="steps"><Points items={guides[slug] || []} /></Chapter>;
}

export function PartnerShowcase({ paused }: { paused: boolean }) {
  const t = useText();
  const [stopped, setStopped] = useState(false);
  const samples = [
    {icon: School, label: t("Education partner","Mshirika wa elimu")},
    {icon: Accessibility, label: t("Disability inclusion partner","Mshirika wa ujumuishi")},
    {icon: ShieldCheck, label: t("Child rights partner","Mshirika wa haki za mtoto")},
    {icon: HandHeart, label: t("Community partner","Mshirika wa jamii")},
    {icon: HeartHandshake, label: t("Resource partner","Mshirika wa rasilimali")},
  ];
  return <section className="wrap partner-showcase" aria-label={t("Trusted partner showcase","Washirika wa kuaminika")}>
    <div className="sectionTitle"><div><h2>{t("Our trusted partners","Washirika wetu wa kuaminika")}</h2><p>{t("Illustrative partner slots · confirmed organizations will appear here with permission.","Nafasi za mfano · taasisi zilizothibitishwa zitaonekana hapa kwa ruhusa.")}</p></div><Link to="/partners">{t("Partner with Sauti","Shirikiana na Sauti")}</Link></div>
    <div className="partner-marquee" data-paused={paused || stopped}><div className="partner-track">
       {[0,1].map(i => <div className="partner-set" key={i} aria-hidden={i===1}>{samples.map(({icon: Icon,label}) => <div className="partner-slot" key={label}><Icon aria-hidden="true"/><span>{label}</span></div>)}</div>)}
    </div></div>
    <button className="plain partner-motion" onClick={()=>setStopped(!stopped)}>{stopped?t("Resume partner slider","Endelea kusogeza"):t("Pause partner slider","Simamisha kusogeza")}</button>
  </section>;
}
