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
          "Two school friends laughing together",
          "Marafiki wawili wakicheka pamoja shuleni",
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
          {t("Every girl.", "Kila msichana.")}{" "}
          <span>{t("Every voice.", "Kila sauti.")}</span>
        </h1>
        <p>
          {t(
            "We help girls with disabilities in Tanzania stay in school, know their rights and be heard.",
            "Tunawasaidia wasichana wenye ulemavu Tanzania kuendelea na shule, kujua haki zao na kusikilizwa.",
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
              "Our mission is to help girls with disabilities stay in school, know their rights and have a say in decisions that affect them.",
              "Dhamira yetu ni kuwasaidia wasichana wenye ulemavu kuendelea na shule, kujua haki zao na kutoa maoni kuhusu maamuzi yanayowahusu.",
            )}
          </p>
        </div>
      </div>
      <Chapter title={t("Our vision", "Maono yetu")} id="vision">
        <p className="statement">
          {t(
            "A Tanzania where every girl can enter her classroom, take part in a lesson and ask for help in a way that works for her.",
            "Tanzania ambako kila msichana anaweza kuingia darasani, kushiriki katika somo na kuomba msaada kwa njia inayomfaa.",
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
                "Girls can tell a teacher what is missing from a lesson or a school activity.",
                "Wasichana wanaweza kumweleza mwalimu kinachokosekana katika somo au shughuli ya shule.",
              ),
            },
            {
              icon: Users,
              name: t("Partnership", "Ushirikiano"),
              copy: t(
                "Families, teachers and local organizations each have a role in keeping girls in school.",
                "Familia, walimu na mashirika ya hapa nchini wana wajibu wa kuwasaidia wasichana kuendelea na shule.",
              ),
            },
          ]}
        />
      </Chapter>
      <Chapter title={t("How it started", "Tulivyoanza")} id="beginnings">
        <p>
          {t(
            "In a boarding school, a girl who needs a pad may have no phone and nowhere private to ask. A classmate who uses sign language may find out on the day of a school trip that no interpreter is coming. Both girls know exactly what would help. The question is whether anyone can hear them in time.",
            "Katika shule ya bweni, msichana anayehitaji pedi anaweza kukosa simu na sehemu ya kuomba kwa faragha. Mwenzake anayetumia lugha ya alama anaweza kugundua siku ya ziara kuwa hakuna mkalimani. Wote wanajua wanachohitaji. Je, kuna anayewasikiliza kwa wakati?",
          )}
        </p>
        <p>
          {t(
            "That question shaped Sauti. The name means “voice” in Kiswahili. We started in Dar es Salaam with a plan to connect girls to a trusted female teacher through school facilities, so owning a smartphone would never be a condition for asking for help.",
            "Swali hilo ndilo chimbuko la Sauti. Tulianza Dar es Salaam kwa lengo la kuwaunganisha wasichana na mwalimu mlezi wa kike kupitia vifaa vya shule, bila kulazimika kumiliki simu janja.",
          )}
        </p>
        <p>
          {t(
            "A school can share a need for supplies or interpretation with a partner while keeping individual requests and safety reports private. For younger children, teachers and parents lead every step.",
            "Shule inaweza kueleza hitaji la vifaa au ukalimani kwa mshirika huku ikitunza siri za maombi na taarifa za usalama. Kwa watoto wadogo, walimu na wazazi huongoza kila hatua.",
          )}
        </p>
        <Link to="/programs">
          {t("Explore our four programs", "Angalia programu zetu nne")}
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
                "We plan to start with girls’ secondary schools in Dar es Salaam. Jangwani Girls Secondary School is a possible pilot site. Participation is still to be confirmed.",
                "Tunapanga kuanza na shule za sekondari za wasichana Dar es Salaam. Shule ya Sekondari ya Wasichana Jangwani inapendekezwa kwa majaribio. Ushiriki wake bado haujathibitishwa.",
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
                "Tito is a software developer based in Dar es Salaam with a background in full-stack development and cybersecurity. He founded Sauti to help schools and communities make it easier for girls with disabilities to access support, learn about their rights and be heard.",
                "Tito ni mtengenezaji wa programu anayeishi Dar es Salaam mwenye uzoefu wa kutengeneza mifumo ya programu na usalama wa kidijitali. Alianzisha Sauti kusaidia shule na jamii kuwawezesha wasichana wenye ulemavu kupata msaada, kujifunza haki zao na kusikilizwa.",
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
    "menstrual-support": [
      {
        icon: LockKeyhole,
        name: t("Ask in private", "Omba kwa faragha"),
        copy: t(
          "Use the school’s private access point or speak to the designated female teacher.",
          "Tumia sehemu ya faragha ya shule au zungumza na mwalimu mlezi wa kike.",
        ),
      },
      {
        icon: HandHeart,
        name: t("Collect supplies", "Pokea vifaa"),
        copy: t(
          "Agree on a discreet place to collect supplies with the teacher.",
          "Kubalianeni na mwalimu mahali pa kuchukua vifaa kwa faragha.",
        ),
      },
      {
        icon: School,
        name: t("Plan ahead", "Panga mapema"),
        copy: t(
          "The school can use its stock records to see when to request more kits.",
          "Shule inaweza kutumia kumbukumbu za akiba kujua lini iombe vifaa zaidi.",
        ),
      },
    ],
    "voice-and-safety": [
      {
        icon: Speech,
        name: t("Share an idea", "Toa wazo"),
        copy: t(
          "A suggestion can be about a club, a lesson or an inaccessible room.",
          "Pendekezo linaweza kuhusu klabu, somo au chumba kisichofikika.",
        ),
      },
      {
        icon: ShieldCheck,
        name: t("Raise a concern", "Eleza tatizo"),
        copy: t(
          "Use the separate school reporting process for violence, bullying or pressure to marry.",
          "Tumia njia maalumu ya shule kuripoti ukatili, uonevu au shinikizo la kuolewa.",
        ),
      },
      {
        icon: LockKeyhole,
        name: t("Know who reads it", "Jua nani anasoma"),
        copy: t(
          "Only the assigned trained female teacher and welfare officer have access to a case.",
          "Mwalimu mlezi aliyefunzwa na afisa ustawi waliopangiwa suala hilo pekee wanaweza kulisoma.",
        ),
      },
    ],
    "accessible-visits": [
      {
        icon: CalendarDays,
        name: t("Choose a visit", "Chagua ziara"),
        copy: t(
          "Check the day, time and confirmed arrangements before making plans.",
          "Angalia siku, saa na huduma zilizothibitishwa kabla ya kupanga.",
        ),
      },
      {
        icon: Accessibility,
        name: t("Check the route", "Kagua njia"),
        copy: t(
          "Consider transport, the entrance and access to a toilet at the venue.",
          "Angalia usafiri, njia ya kuingia na upatikanaji wa choo.",
        ),
      },
      {
        icon: Speech,
        name: t("Arrange support", "Panga msaada"),
        copy: t(
          "Confirm interpreters, Braille or audio description with the host early.",
          "Thibitisha mapema huduma za wakalimani, nukta nundu au maelezo ya sauti na mwenyeji.",
        ),
      },
    ],
    "early-years": [
      {
        icon: Users,
        name: t("Family consent", "Ridhaa ya familia"),
        copy: t(
          "A parent or guardian gives permission before a teacher creates a child profile.",
          "Mzazi au mlezi hutoa idhini kabla ya mwalimu kuweka taarifa za mtoto.",
        ),
      },
      {
        icon: BookOpen,
        name: t("Learn together", "Jifunzeni pamoja"),
        copy: t(
          "An adult can read a short rights story with the child. No child login is needed.",
          "Mtu mzima anaweza kusoma simulizi fupi ya haki pamoja na mtoto. Mtoto hahitaji akaunti.",
        ),
      },
      {
        icon: School,
        name: t("Follow up", "Fuatilia"),
        copy: t(
          "The teacher can discuss attendance or a broken learning aid with the family.",
          "Mwalimu anaweza kuzungumzia mahudhurio au kifaa cha kujifunzia kilichoharibika na familia.",
        ),
      },
    ],
  };
  return (
    <Chapter title={t("How it works", "Inavyofanya kazi")} id="steps">
      <Points items={guides[slug]} />
    </Chapter>
  );
}
