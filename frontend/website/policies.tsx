import { Link } from "react-router-dom";
import { Intro, useText, type T } from "./shared";
import { Chapter } from "./features";

type Section = { id: string; title: string; paragraphs: string[] };

function privacySections(t: T): Section[] {
  return [
    {
      id: "scope",
      title: t(
        "Who we are and what this covers",
        "Sisi ni nani na sera hii inahusu nini",
      ),
      paragraphs: [
        t(
          "Sauti Impact Limited is based in Dar es Salaam, Tanzania. This notice covers the public website, stakeholder portal and planned school-based services. Sauti and each participating school must establish their respective responsibilities for personal data before enrolling learners. The website is currently in development and the school pilot is proposed.",
          "Sauti Impact Limited iko Dar es Salaam, Tanzania. Sera hii inahusu tovuti ya umma, akaunti za washirika na huduma zinazopangwa shuleni. Sauti na kila shule inayoshiriki lazima zikubaliane kuhusu wajibu wa kulinda taarifa binafsi kabla ya kusajili wanafunzi. Tovuti inaendelezwa na majaribio shuleni bado yanapangwa.",
        ),
      ],
    },
    {
      id: "collection",
      title: t(
        "Information we collect and why",
        "Taarifa tunazokusanya na sababu zake",
      ),
      paragraphs: [
        t(
          "Public forms ask adults for a name, email address, telephone number, message and, where relevant, organization, region and area of interest. We use these details to respond, verify applications, coordinate visits and manage partnerships. An adult must agree to processing for these purposes before submitting a public request.",
          "Fomu za umma huomba jina la mtu mzima, barua pepe, namba ya simu, ujumbe na inapohitajika, jina la taasisi, mkoa na eneo la ushirikiano. Tunatumia taarifa hizi kujibu, kuhakiki maombi, kuratibu ziara na kusimamia ushirikiano. Mtu mzima lazima akubali matumizi haya kabla ya kutuma ombi.",
        ),
        t(
          "When available, the Google button loads from Google. If you choose it, we use your verified email and a protected account identifier to recognize your application. You can also request a one-time code by phone or email where enabled. Sauti reviews applications before granting access.",
          "Kitufe cha Google kikiwashwa, hupakiwa kutoka Google. Ukikitumia, tunatambua ombi lako kwa barua pepe iliyothibitishwa na kitambulisho cha akaunti kilicholindwa. Pia unaweza kuomba msimbo wa mara moja kwa simu au barua pepe huduma hizo zikiwashwa. Sauti hukagua maombi kabla ya kutoa ruhusa ya kuingia.",
        ),
        t(
          "Verified accounts use login credentials, authenticator codes, role and organization information. Security records help prevent misuse and investigate incidents. When school services are authorized, they may process coded learner profiles, age groups, consent records, accessibility needs, support requests, attendance, learning progress and safeguarding reports. We collect only information needed for the relevant service.",
          "Akaunti zilizohakikiwa hutumia taarifa za kuingia, misimbo ya uthibitishaji, majukumu na taarifa za taasisi. Kumbukumbu za usalama husaidia kuzuia matumizi mabaya na kuchunguza matukio. Huduma za shule zitakapoidhinishwa, zinaweza kutumia wasifu wa wanafunzi wenye misimbo, makundi ya umri, kumbukumbu za ridhaa, mahitaji ya ufikivu, maombi ya msaada, mahudhurio, maendeleo ya kujifunza na taarifa za ulinzi. Tunakusanya taarifa zinazohitajika kwa huduma husika pekee.",
        ),
      ],
    },
    {
      id: "children",
      title: t(
        "Children, consent and safeguarding",
        "Watoto, ridhaa na ulinzi",
      ),
      paragraphs: [
        t(
          "Children cannot create public accounts. Ages 6–9 receive support through teachers and parents or guardians. Ages 10–19 can participate through a private, single-use link from the school matron without a student account. School authorization is required for participation, and appropriate parent or guardian authorization must also be obtained for minors where required by law, including prior written consent for sensitive personal data when consent is the lawful basis. Learners aged 18 or 19 give their own consent. We seek children's age-appropriate assent and respect their right to decline voluntary participation.",
          "Watoto hawawezi kujifungulia akaunti za umma. Wenye miaka 6–9 hupata msaada kupitia walimu na wazazi au walezi. Wenye miaka 10–19 hutumia kiungo cha faragha cha mara moja kutoka kwa mlezi wa shule bila akaunti. Idhini ya shule inahitajika, pamoja na ridhaa ya mzazi au mlezi kwa watoto pale sheria inapohitaji, ikiwemo ridhaa ya maandishi kabla ya kutumia taarifa nyeti iwapo ridhaa ndiyo msingi wa kisheria. Wenye miaka 18 au 19 hutoa ridhaa yao wenyewe. Tunatafuta pia ukubali wa mtoto kulingana na umri wake na kuheshimu uamuzi wake wa kutoshiriki kwa hiari.",
        ),
        t(
          "Before collecting real learner records, we must verify that the school has the necessary permissions, appropriate consent records, a trained female focal teacher, an independent safeguarding referral route and accessible ways to participate. Safeguarding reports may require lawful referral to the appropriate authority to protect a child. Never submit a child's identity, health details or private case through our public or stakeholder forms.",
          "Kabla ya kukusanya taarifa halisi za wanafunzi, lazima tuhakikishe shule ina vibali vinavyohitajika, kumbukumbu za ridhaa, mwalimu mlezi wa kike aliyefunzwa, njia huru ya kupeleka taarifa za ulinzi na njia za kushiriki zinazofikika. Taarifa za ulinzi zinaweza kuhitaji kupelekwa kwa mamlaka husika kwa mujibu wa sheria ili kumlinda mtoto. Usiweke utambulisho wa mtoto, taarifa za afya wala kesi ya siri kwenye fomu za umma au za washirika.",
        ),
      ],
    },
    {
      id: "images",
      title: t(
        "Photography, permission and generated illustrations",
        "Picha, ruhusa na vielelezo vilivyotengenezwa",
      ),
      paragraphs: [
        t(
          "When we use photographs of real people on our public website, we use images of consenting adults only, with their documented permission for publication. We do not publish identifiable or other real photographs of children on the public website.",
          "Tunapotumia picha za watu halisi kwenye tovuti yetu ya umma, tunatumia picha za watu wazima pekee waliotoa ruhusa iliyorekodiwa ya kuchapisha picha zao. Hatuchapishi picha halisi za watoto kwenye tovuti ya umma, ziwe zinawatambulisha au la.",
        ),
        t(
          "Images showing children are AI-generated illustrations of situations relevant to our work in Tanzania. They are created to explain the challenges and opportunities our programs address. The children depicted are fictional, and the images do not document actual beneficiaries, school visits, testimonials or pilot outcomes. We do not use private learner records to create public illustrations.",
          "Picha zinazoonyesha watoto ni vielelezo vilivyotengenezwa na akili bandia kuonyesha hali zinazohusiana na kazi yetu Tanzania. Zinalenga kueleza changamoto na fursa zinazoshughulikiwa na programu zetu. Watoto wanaoonekana ni wa kubuniwa. Picha hizo hazithibitishi wanufaika halisi, ziara, ushuhuda au matokeo ya majaribio. Hatutumii taarifa za siri za wanafunzi kutengeneza vielelezo vya umma.",
        ),
      ],
    },
    {
      id: "sharing",
      title: t("Who can access information", "Nani anaweza kuona taarifa"),
      paragraphs: [
        t(
          "Authorized outreach staff review adult applications. Verified partners see their own organization information and requests, published visits and approved aggregate updates. They cannot access individual school support requests or safeguarding cases. School services restrict access by role and school membership. Confidential safeguarding case details are accessible through designated case-worker roles. Information may be disclosed to authorized authorities when lawfully required or necessary for protection.",
          "Wafanyakazi walioidhinishwa hukagua maombi ya watu wazima. Washirika waliohakikiwa huona taarifa na maombi ya taasisi zao, ziara zilizochapishwa na matokeo ya jumla yaliyoidhinishwa. Hawawezi kuona maombi binafsi ya wanafunzi wala kesi za ulinzi. Huduma za shule hudhibiti ufikiaji kwa jukumu na uanachama wa shule. Maelezo ya kesi za siri huonekana kupitia majukumu maalumu ya wahudumu wa kesi. Taarifa zinaweza kutolewa kwa mamlaka zilizoidhinishwa pale sheria inapohitaji au inapohitajika kwa ulinzi.",
        ),
        t(
          "Hosting, messaging or other service providers may process the minimum information needed to operate their service under appropriate safeguards. Before live use we will confirm provider responsibilities and any required authorization for international transfers. We do not sell personal data or use it for targeted advertising. Public impact reporting uses reviewed aggregates with checks against identifying individuals.",
          "Watoa huduma za uhifadhi wa mifumo, ujumbe au huduma nyingine wanaweza kutumia taarifa chache zinazohitajika kutoa huduma zao kwa ulinzi unaofaa. Kabla ya matumizi halisi tutathibitisha wajibu wa watoa huduma na vibali vinavyohitajika kwa uhamishaji wa taarifa nje ya nchi. Hatuuzi taarifa binafsi wala kuzitumia kwa matangazo yanayolenga mtu binafsi. Taarifa za matokeo kwa umma hutumia jumla zilizohakikiwa ili kuepuka kuwatambulisha watu.",
        ),
      ],
    },
    {
      id: "devices",
      title: t(
        "Browser storage, messages and automated tools",
        "Hifadhi ya kivinjari, ujumbe na mifumo otomatiki",
      ),
      paragraphs: [
        t(
          "The public website remembers language, text size, contrast and photo-animation preferences in browser storage. Partner sign-in tokens are held in memory during the session. The school offline tools are designed for approved lessons and selected aggregate entries; do not store or export private child information on shared devices. You can clear browser site data and sign out after use.",
          "Tovuti ya umma huhifadhi chaguo la lugha, ukubwa wa maandishi, utofauti wa rangi na mwendo wa picha kwenye kivinjari. Misimbo ya kuingia ya washirika huhifadhiwa kwenye kumbukumbu ya muda wa matumizi. Zana za shule zisizohitaji intaneti zimeundwa kwa masomo yaliyoidhinishwa na taarifa maalumu za jumla. Usihifadhi au kuhamisha taarifa za siri za watoto kwenye vifaa vinavyoshirikiwa. Unaweza kufuta taarifa za tovuti kwenye kivinjari na kutoka kwenye akaunti.",
        ),
        t(
          "Educational SMS is intended for verified, opted-in recipients who can stop delivery. It must not reveal safeguarding cases or private menstrual requests. Forecasts and search tools may help staff plan supplies or find reviewed learning material. They must not make final decisions about a child's rights, eligibility, safety or care, and private learner information must not be used to train public AI models.",
          "SMS za elimu zimekusudiwa kwa wapokeaji waliohakikiwa na waliojiunga kwa hiari ambao wanaweza kusitisha ujumbe. Zisifichue kesi za ulinzi au maombi ya siri ya vifaa vya hedhi. Zana za utabiri na utafutaji zinaweza kusaidia kupanga vifaa au kupata masomo yaliyohakikiwa. Hazipaswi kufanya maamuzi ya mwisho kuhusu haki, ustahiki, usalama au huduma za mtoto, na taarifa za siri za wanafunzi zisitumike kufundisha mifumo ya akili bandia ya umma.",
        ),
      ],
    },
    {
      id: "security",
      title: t(
        "Security and retention",
        "Usalama na muda wa kuhifadhi taarifa",
      ),
      paragraphs: [
        t(
          "The system uses role-based permissions, protected passwords, multi-factor authentication for adult staff, encrypted sensitive fields and audit records. The production environment must also use secured network connections, restricted infrastructure access and tested backups. No online service is completely free of risk. Please report suspected unauthorized access through our contact channel without including confidential evidence.",
          "Mfumo hutumia ruhusa kulingana na majukumu, nywila zilizolindwa, uthibitishaji wa hatua zaidi kwa wafanyakazi watu wazima, usimbaji fiche wa taarifa nyeti na kumbukumbu za ukaguzi. Mazingira halisi pia lazima yatumie miunganisho salama, ufikiaji mdogo wa miundombinu na nakala rudufu zilizojaribiwa. Hakuna huduma ya mtandaoni isiyo na hatari kabisa. Ripoti dalili za ufikiaji usioruhusiwa kupitia njia yetu ya mawasiliano bila kuweka ushahidi wa siri.",
        ),
        t(
          "We aim to keep identifiable information only while needed for the stated service, safeguarding obligations or lawful record retention. Expired access records and some aged records have automated maintenance rules. Record-specific retention and secure deletion arrangements must be agreed before real school data is collected. A request for deletion may be limited by lawful safety or recordkeeping duties.",
          "Tunalenga kuhifadhi taarifa zinazomtambulisha mtu kwa muda unaohitajika kwa huduma, wajibu wa ulinzi au matakwa ya kisheria. Kumbukumbu za ufikiaji zilizoisha muda na baadhi ya kumbukumbu za zamani zina taratibu za kufutwa kiotomatiki. Muda wa kuhifadhi kila aina ya taarifa na taratibu za kufuta kwa usalama lazima zikubaliwe kabla ya kukusanya taarifa halisi za shule. Ombi la kufuta linaweza kuzuiwa na wajibu wa kisheria wa ulinzi au uhifadhi wa kumbukumbu.",
        ),
      ],
    },
    {
      id: "rights",
      title: t(
        "Your choices and data protection rights",
        "Chaguo lako na haki za ulinzi wa taarifa",
      ),
      paragraphs: [
        t(
          "Under Tanzania's Personal Data Protection Act, you may have rights to understand processing, access or correct your information, seek deletion or limits on its use, receive transferable data, object, withdraw consent and challenge qualifying automated decisions. These rights are subject to applicable law. Contact Sauti or the participating school to make a request. We may need to verify your identity through a secure channel. You may also complain to Tanzania's Personal Data Protection Commission.",
          "Kwa mujibu wa Sheria ya Ulinzi wa Taarifa Binafsi ya Tanzania, unaweza kuwa na haki ya kuelewa matumizi ya taarifa, kupata au kusahihisha taarifa zako, kuomba zifutwe au matumizi yake yapunguzwe, kupata taarifa zinazoweza kuhamishwa, kupinga, kuondoa ridhaa na kupinga maamuzi fulani yaliyofanywa kiotomatiki. Haki hizi hutegemea sheria husika. Wasiliana na Sauti au shule inayoshiriki kuwasilisha ombi. Tunaweza kuhitaji kuthibitisha utambulisho wako kwa njia salama. Unaweza pia kulalamika kwa Tume ya Ulinzi wa Taarifa Binafsi Tanzania.",
        ),
      ],
    },
  ];
}

function termsSections(t: T): Section[] {
  return [
    {
      id: "agreement",
      title: t("Scope and eligibility", "Matumizi na ustahiki"),
      paragraphs: [
        t(
          "These terms govern use of Sauti Impact Limited's public website, stakeholder portal and school services when made available. By using the services you agree to follow these terms. Public forms and partner accounts are for adults acting on their own behalf or with an organization's authorization. A partner application does not guarantee approval, funding or a school partnership. Learners may only use age-appropriate services through authorized school access.",
          "Masharti haya yanasimamia matumizi ya tovuti ya umma, akaunti za washirika na huduma za shule za Sauti Impact Limited zitakapopatikana. Kwa kutumia huduma hizi unakubali kufuata masharti haya. Fomu za umma na akaunti za washirika ni za watu wazima wanaojiwakilisha au wenye idhini ya taasisi. Ombi la ushirikiano halihakikishi kibali, ufadhili wala ushirikiano na shule. Wanafunzi hutumia huduma zinazofaa umri wao kupitia ufikiaji ulioidhinishwa na shule pekee.",
        ),
      ],
    },
    {
      id: "accounts",
      title: t(
        "Accounts and school responsibilities",
        "Akaunti na wajibu wa shule",
      ),
      paragraphs: [
        t(
          "Provide accurate information, protect your password and verification codes, and use only your assigned account and role. Do not share access or impersonate another person or institution. Schools must obtain applicable permissions and consent, provide a private accessible way to participate, train designated staff and arrange independent safeguarding referrals. Partners must contact schools through authorized channels and respect their safeguarding requirements.",
          "Toa taarifa sahihi, linda nywila na misimbo ya uthibitishaji, na tumia akaunti na jukumu ulilopewa pekee. Usishiriki ufikiaji au kujifanya mtu au taasisi nyingine. Shule lazima zipate vibali na ridhaa zinazohitajika, ziandae njia ya faragha inayofikika ya kushiriki, ziwafunze wahudumu maalumu na kupanga njia huru za kupeleka taarifa za ulinzi. Washirika lazima wawasiliane na shule kupitia njia zilizoidhinishwa na kuheshimu masharti ya ulinzi.",
        ),
      ],
    },
    {
      id: "conduct",
      title: t(
        "Acceptable use and child protection",
        "Matumizi yanayokubalika na ulinzi wa watoto",
      ),
      paragraphs: [
        t(
          "Use Sauti to support education, inclusion and child safety. Do not harass, threaten, exploit, discriminate against or contact children without authorization. Do not upload private child information, identifying photographs, harmful content, malicious files or false claims. Do not bypass access controls, scrape personal data, disrupt the service or attempt to view another organization's records. Report suspected misuse through our contact channel. Responsible security disclosures must use the authorized process and test environments.",
          "Tumia Sauti kusaidia elimu, ujumuishi na usalama wa watoto. Usinyanyase, kutishia, kutumia vibaya, kubagua au kuwasiliana na watoto bila idhini. Usipakie taarifa za siri za watoto, picha za utambulisho, maudhui yenye madhara, faili hatari au madai ya uongo. Usikwepe udhibiti wa ufikiaji, kukusanya taarifa binafsi kwa wingi, kuvuruga huduma au kujaribu kuona kumbukumbu za taasisi nyingine. Ripoti matumizi mabaya kupitia njia yetu ya mawasiliano. Taarifa za udhaifu wa usalama zitolewe kupitia utaratibu ulioidhinishwa na mazingira ya majaribio.",
        ),
      ],
    },
    {
      id: "media",
      title: t(
        "Images, content and open-source software",
        "Picha, maudhui na programu huria",
      ),
      paragraphs: [
        t(
          "Public photographs of real people are limited to consenting adults with permission to publish. Children shown in our visual materials are AI-generated fictional depictions, never photographs of actual children or proof of participation. Do not reuse them to misidentify a child, claim a real school outcome or imply an endorsement. Respect copyright, individual image permissions and the Sauti name and logo.",
          "Picha za umma za watu halisi ni za watu wazima pekee wenye ruhusa ya kuchapishwa. Watoto wanaoonekana kwenye vielelezo vyetu ni wahusika wa kubuniwa kwa akili bandia. Si picha halisi za watoto wala uthibitisho wa ushiriki. Usizitumie kumtambulisha mtoto kwa uongo, kudai matokeo halisi ya shule au kuashiria uungwaji mkono. Heshimu hakimiliki, ruhusa za picha na jina na nembo ya Sauti.",
        ),
        t(
          "Software released in our open-source repository is governed by its published license, currently Apache License 2.0, and relevant dependency and asset licenses. These service terms do not reduce rights granted by those licenses or grant permission to use third-party images or Sauti trademarks.",
          "Programu iliyotolewa kwenye hifadhi yetu huria inasimamiwa na leseni yake iliyochapishwa, kwa sasa Apache License 2.0, pamoja na leseni za maktaba na nyenzo husika. Masharti haya ya huduma hayapunguzi haki zinazotolewa na leseni hizo wala kutoa ruhusa ya kutumia picha za wengine au alama za biashara za Sauti.",
        ),
      ],
    },
    {
      id: "safety",
      title: t(
        "Education, safety and service limitations",
        "Elimu, usalama na mipaka ya huduma",
      ),
      paragraphs: [
        t(
          "Sauti provides educational resources and coordination tools. Its materials are not individualized medical or legal advice. Forecasts, search results and suggested actions can contain errors and require human review. A safeguarding report is not an emergency call or a promise of immediate response. In urgent situations, seek help from a trusted adult, designated safeguarding contact or appropriate emergency authority.",
          "Sauti hutoa nyenzo za elimu na zana za kuratibu huduma. Maudhui yake si ushauri binafsi wa kitabibu au kisheria. Utabiri, matokeo ya utafutaji na mapendekezo yanaweza kuwa na makosa na yanahitaji kuhakikiwa na mtu. Taarifa ya ulinzi si simu ya dharura wala ahadi ya kupata jibu mara moja. Katika hali ya dharura, omba msaada kwa mtu mzima unayemwamini, mhudumu maalumu wa ulinzi au mamlaka husika za dharura.",
        ),
        t(
          "The platform may be unavailable during maintenance, limited connectivity or incidents. School or partner participation, delivery of supplies and event attendance depend on actual approvals and arrangements. A published event does not guarantee access for a particular person. Sauti may restrict access to protect children, users or infrastructure, with lawful processes and safeguarding continuity where appropriate.",
          "Mfumo unaweza kutopatikana wakati wa matengenezo, intaneti finyu au matukio ya kiusalama. Ushiriki wa shule au washirika, utoaji wa vifaa na mahudhurio ya matukio hutegemea idhini na mipango halisi. Tukio lililochapishwa halihakikishi ufikiaji kwa mtu fulani. Sauti inaweza kuzuia ufikiaji ili kulinda watoto, watumiaji au miundombinu kwa taratibu halali na kuendeleza ulinzi inapofaa.",
        ),
      ],
    },
    {
      id: "changes",
      title: t(
        "Applicable law, updates and questions",
        "Sheria husika, mabadiliko na maswali",
      ),
      paragraphs: [
        t(
          "These terms are intended to operate under applicable Tanzanian law. Nothing in them removes statutory rights or duties. We may update them as the service develops and will identify the updated date. Material changes affecting registered users will be communicated through appropriate channels. Ask Sauti for clarification before using a service you do not understand.",
          "Masharti haya yanalenga kufuata sheria zinazotumika Tanzania. Hayafuti haki wala wajibu uliowekwa na sheria. Tunaweza kuyasasisha huduma zinapoendelea na tutaonyesha tarehe ya mabadiliko. Mabadiliko muhimu yanayowahusu watumiaji waliosajiliwa yataelezwa kupitia njia zinazofaa. Uliza Sauti kabla ya kutumia huduma usiyoielewa.",
        ),
      ],
    },
  ];
}

export function PolicyPage({ terms = false }: { terms?: boolean }) {
  const t = useText();
  const sections = terms ? termsSections(t) : privacySections(t);
  return (
    <>
      <Intro
        title={
          terms
            ? t("Terms of Use", "Masharti ya Matumizi")
            : t("Privacy Policy", "Sera ya Faragha")
        }
        copy={t(
          "Sauti Impact Limited · Dar es Salaam, Tanzania",
          "Sauti Impact Limited · Dar es Salaam, Tanzania",
        )}
      />
      <div className="wrap policyNav">
        <p>
          {t(
            "Last updated 31 December 2026",
            "Ilisasishwa tarehe 31 Desemba 2026",
          )}
        </p>
        <nav aria-label={t("Page contents", "Yaliyomo")}>
          {sections.map((section) => (
            <Link
              key={section.id}
              to={
                (terms ? "/terms-of-use" : "/privacy-policy") + "#" + section.id
              }
            >
              {section.title}
            </Link>
          ))}
        </nav>
      </div>
      {sections.map((section) => (
        <Chapter key={section.id} id={section.id} title={section.title}>
          {section.paragraphs.map((paragraph, i) => (
            <p key={i}>{paragraph}</p>
          ))}
        </Chapter>
      ))}
      <Chapter
        id="contact"
        title={t(
          "Contact and related information",
          "Mawasiliano na taarifa zinazohusiana",
        )}
      >
        <p>
          {t(
            "For privacy or service questions, contact Sauti without sharing confidential child information. Use a safe channel for any subsequent identity verification.",
            "Kwa maswali kuhusu faragha au huduma, wasiliana na Sauti bila kutoa taarifa za siri za watoto. Tumia njia salama kwa uthibitishaji wa utambulisho baadaye.",
          )}
        </p>
        <div className="actions">
          <Link to="/contact">{t("Contact Sauti", "Wasiliana na Sauti")}</Link>
          <Link to="/privacy">{t("Safeguarding", "Ulinzi wa watoto")}</Link>
          <Link to={terms ? "/privacy-policy" : "/terms-of-use"}>
            {terms
              ? t("Privacy Policy", "Sera ya Faragha")
              : t("Terms of Use", "Masharti ya Matumizi")}
          </Link>
        </div>
        {!terms && (
          <p className="policySource">
            <a
              href="https://pdpc.go.tz/data-subject-rights/"
              target="_blank"
              rel="noopener noreferrer"
            >
              {t(
                "Personal Data Protection Commission · data rights",
                "Tume ya Ulinzi wa Taarifa Binafsi · haki za taarifa",
              )}
            </a>
            {" · "}
            <a
              href="https://pdpc.go.tz/documents/3/PERSONAL_DATA_PROTECTION_ACT_2022.pdf?download=1"
              target="_blank"
              rel="noopener noreferrer"
            >
              {t(
                "Personal Data Protection Act, 2022",
                "Sheria ya Ulinzi wa Taarifa Binafsi, 2022",
              )}
            </a>
          </p>
        )}
        {terms && (
          <p className="policySource">
            <a
              href="https://www.apache.org/licenses/LICENSE-2.0"
              target="_blank"
              rel="noopener noreferrer"
            >
              Apache License 2.0
            </a>
          </p>
        )}
      </Chapter>
    </>
  );
}
