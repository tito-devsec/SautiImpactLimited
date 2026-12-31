import { partnerHomes } from "./partner-homes";
import { Inbox } from "./inbox";
import { Overview, DashboardFrame, type Destination } from "./dashboard";
import {
  guardianName,
  signIn,
  type Session,
  type PartnerSession,
} from "./accounts";
import { useRef, useState, type ReactNode, type FormEvent } from "react";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import {
  Accessibility,
  BookOpenCheck,
  Bus,
  CheckCircle,
  Droplets,
  GraduationCap,
  HandHeart,
  RefreshCw,
  School,
  ShowerHead,
  Speech,
  Wrench,
  Download,
  KeyRound,
  LogIn,
  House,
  Package,
  Bell,
  CalendarDays,
  BookOpen,
  ChartNoAxesColumn,
  UserRound,
  Send,
  Save,
} from "lucide-react";
import {
  api,
  Block,
  errorText,
  Intro,
  Load,
  preview,
  useText,
  type S,
  type T,
  Failure,
} from "./shared";
import { Events, Impact, Pager, programs, Visit } from "./pages";

type Profile = S["Profile"];

type Fields = Record<string, string>;
const kinds = (t: T) => ({
  ngo: t("NGO partner", "Shirika lisilo la serikali"),
  government: t("Government / ministry", "Serikali au wizara"),
  donor: t("Donor / company", "Mfadhili au kampuni"),
  school: t(
    "School representative (partner access only)",
    "Mwakilishi wa shule (huduma za mshirika pekee)",
  ),
  community: t("Social welfare / community", "Ustawi wa jamii au jumuiya"),
});
const interests = (t: T) => ({
  funding: t("Fund the pilot", "Kufadhili majaribio"),
  kits: t("Pads and kits", "Pedi na vifaa"),
  interpreters: t("Sign language interpreters", "Wakalimani wa lugha ya alama"),
  visits: t("Accessible visits", "Ziara jumuishi"),
  technical: t("Technical support", "Msaada wa kiufundi"),
  education: t("Education", "Elimu"),
  inclusion: t("Inclusion", "Ujumuishi"),
});
function Options({
  label,
  name,
  options,
  value,
}: {
  label: string;
  name: string;
  options: Fields;
  value?: string;
}) {
  const t = useText();
  return (
    <label>
      {label}
      <select name={name} required defaultValue={value || ""}>
        <option disabled value="">
          {t("Choose an option", "Chagua")}
        </option>
        {Object.entries(options).map(([key, name]) => (
          <option key={key} value={key}>
            {name}
          </option>
        ))}
      </select>
    </label>
  );
}
function Form({
  submit,
  children,
  label,
  icon: Icon = Send,
}: {
  submit: (f: Fields) => Promise<void>;
  children: ReactNode;
  label: string;
  icon?: typeof Send;
}) {
  const t = useText(),
    [busy, setBusy] = useState(false),
    [err, error] = useState<unknown>(),
    [bad, invalid] = useState(false);
  async function run(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || preview) return;
    const form = e.currentTarget;
    const fields = Object.fromEntries(
      Array.from(new FormData(form), ([k, v]) => [
        k,
        k === "password" ? String(v) : String(v).trim(),
      ]),
    );
    const fail = Array.from(
      form.querySelectorAll<
        HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement
      >("select,input,textarea"),
    ).find(
      (el) =>
        !el.validity.valid ||
        ("minLength" in el && fields[el.name]?.length < el.minLength),
    );
    invalid(!!fail);
    error(undefined);
    if (fail) {
      fail.focus();
      return;
    }
    setBusy(true);
    try {
      await submit(fields);
    } catch (e) {
      error(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form noValidate className={bad ? "invalid" : ""} onSubmit={run}>
      {preview && (
        <p className="notice" role="status">
          {errorText(new Failure("preview"), t)}
        </p>
      )}
      <fieldset disabled={preview}>{children}</fieldset>
      {bad && (
        <p role="alert">
          {t(
            "Check the highlighted field and fill in all required details.",
            "Hakiki sehemu iliyoangaziwa na ujaze taarifa zote zinazohitajika.",
          )}
        </p>
      )}
      {!!err && <p role="alert">{errorText(err, t)}</p>}
      <button className="btn" type="submit" disabled={busy || preview}>
        <Icon />
        {busy ? t("Please wait…", "Subiri…") : label}
      </button>
    </form>
  );
}
export function RequestForm({
  type,
  token,
  visit,
  initial,
  onSave,
  proof,
  applied,
}: {
  proof?: S["Verified"];
  applied?: (id: string) => void;
  type: string;
  token?: string;
  visit?: string;
  initial?: Profile;
  onSave?: (p: Profile) => void;
}) {
  const t = useText(),
    [success, set] = useState(""),
    contact = type === "contact",
    school = type === "pilot-applications",
    event = type === "event-requests",
    edit = !!initial;
  if (success)
    return (
      <div className="notice" role="status">
        <CheckCircle />{" "}
        {edit
          ? t("Profile saved.", "Taarifa zimehifadhiwa.")
          : t(
              "Received. Keep this reference for follow-up.",
              "Imepokelewa. Hifadhi kumbukumbu hii.",
            )}{" "}
        {!edit && <code>{success}</code>}
        {(type === "partner-applications" || school) && (
          <p>
            {t(
              "After verification, Sauti will share an invitation through a confirmed adult contact.",
              "Baada ya uhakiki, Sauti itatoa mwaliko kupitia mawasiliano ya mtu mzima aliyethibitishwa.",
            )}
          </p>
        )}
        <button className="plain" onClick={() => set("")}>
          {edit
            ? t("Edit again", "Hariri tena")
            : t("New request", "Ombi jipya")}
        </button>
      </div>
    );
  return (
    <Form
      icon={edit ? Save : Send}
      label={
        edit
          ? t("Save profile", "Hifadhi taarifa")
          : type === "partner-applications"
            ? t("Submit application", "Tuma maombi")
            : t("Send", "Tuma")
      }
      submit={async (f) => {
        const body = {
          ...f,
          consent: undefined,
          ...(!token || edit ? { consent: true } : {}),
          ...(visit ? { visit } : {}),
        };
        if (proof) {
          const row = await api<S["ID"]>("/auth/apply", "", {
            ticket: proof.ticket,
            school,
            profile: body,
          });
          applied?.(row.id);
        } else if (edit) {
          const saved = await api<Profile>(
            "/partner/profile",
            token,
            body,
            "PATCH",
          );
          onSave?.(saved);
          set("saved");
        } else {
          const result = await api<S["ID"]>(
            (token ? "/partner/" : "/public/") + type,
            token,
            body,
          );
          set(result.id);
        }
      }}
    >
      {!edit && (
        <p>
          {t(
            "Adults only. Leave out children’s names, private reports and medical details.",
            "Kwa watu wazima tu. Usiweke majina ya watoto, taarifa za siri au za matibabu.",
          )}
        </p>
      )}
      {(!token || edit) && (
        <>
          {!contact && (
            <>
              <label>
                {school
                  ? t("School name", "Jina la shule")
                  : t("Organization name", "Jina la taasisi")}
                <input
                  name="organization"
                  required
                  minLength={2}
                  maxLength={120}
                  readOnly={edit}
                  defaultValue={initial?.organization}
                />
              </label>
              {school || edit ? (
                <input
                  type="hidden"
                  name="kind"
                  value={initial?.kind || "school"}
                />
              ) : (
                <Options
                  name="kind"
                  label={t("Organization type", "Aina ya taasisi")}
                  options={kinds(t)}
                />
              )}
            </>
          )}
          <label>
            {t("Contact person", "Mtu wa kuwasiliana naye")}
            <input
              autoComplete="name"
              name="contact"
              required
              minLength={2}
              maxLength={120}
              defaultValue={initial?.contact}
            />
          </label>
          <label>
            {t("Email", "Barua pepe")}
            <input
              name="email"
              required
              autoComplete="email"
              type="email"
              maxLength={254}
              pattern=".+@.+[.].+"
              readOnly={!!proof?.email}
              defaultValue={proof?.email ?? initial?.email}
            />
          </label>
          <label>
            {t(
              "Phone · 9–15 digits, no spaces",
              "Simu · tarakimu 9–15 bila nafasi",
            )}
            <input
              name="phone"
              autoComplete="tel"
              required
              type="tel"
              pattern="[+]?[0-9]{9,15}"
              readOnly={!!proof?.phone}
              defaultValue={proof?.phone ?? initial?.phone}
            />
          </label>
          {!contact && (
            <>
              <label>
                {t("Region", "Mkoa")}
                <input
                  name="region"
                  required
                  minLength={2}
                  maxLength={120}
                  defaultValue={initial?.region}
                />
              </label>
              <Options
                name="interest"
                label={t("Area of interest", "Eneo la ushirikiano")}
                options={interests(t)}
                value={initial?.interest}
              />
            </>
          )}
        </>
      )}
      {event &&
        (visit ? (
          <Options
            label={t("How would you like to participate?", "Ushiriki gani?")}
            name="action"
            options={{
              join: t("Join", "Kushiriki"),
              support: t("Support", "Kusaidia"),
              host: t("Host", "Kuandaa"),
            }}
          />
        ) : (
          <input type="hidden" name="action" value="host" />
        ))}
      {!edit && (
        <label>
          {t("Message · 5–1,600 characters", "Ujumbe · herufi 5–1,600")}
          <textarea name="message" required minLength={5} maxLength={1600} />
        </label>
      )}
      <label className="check">
        <input type="checkbox" name="consent" required />
        {t(
          "I am an adult and agree that Sauti may use these details to respond and manage my request.",
          "Mimi ni mtu mzima na nakubali Sauti itumie taarifa hizi kujibu na kushughulikia ombi langu.",
        )}
      </label>
      <p className="legalLinks">
        <Link to="/privacy-policy">
          {t("Privacy Policy", "Sera ya Faragha")}
        </Link>
        {" · "}
        <Link to="/terms-of-use">
          {t("Terms of Use", "Masharti ya Matumizi")}
        </Link>
      </p>
    </Form>
  );
}
export function Register() {
  const t = useText(),
    account = new URLSearchParams(useLocation().search).get("as"),
    school = account === "school";
  if (account === "student" || account === "guardian")
    return <Navigate replace to="/login" />;
  const kind = school ? "school" : "partner";
  return (
    <>
      <Intro
        title={
          school
            ? t("Register your school", "Sajili shule yako")
            : t("Register as a partner", "Jisajili kama mshirika")
        }
        copy={t(
          "Students access Sauti through their school.",
          "Wanafunzi hupata huduma za Sauti kupitia shule zao.",
        )}
      />
      <div className="wrap section narrow">
        <Link to={school ? "/register" : "/register?as=school"}>
          {school
            ? t("Register an organization instead", "Sajili taasisi nyingine")
            : t("Register a school", "Sajili shule")}
        </Link>
        {school && (
          <p>
            {t(
              "Use your school contact details. Include the district and your staff role in the message. Sauti verifies the school and your role before issuing an invitation.",
              "Tumia mawasiliano ya shule. Andika wilaya na wadhifa wako kwenye ujumbe. Sauti itahakiki shule na wadhifa kabla ya kutoa mwaliko.",
            )}
          </p>
        )}
        <p>
          {t(
            "Your application is reviewed before access is granted. Already invited?",
            "Maombi yako yatahakikiwa kabla ya kupata akaunti. Una mwaliko?",
          )}{" "}
          <Link
            to={school ? "/login?activate=1&as=school" : "/login?activate=1"}
          >
            {t("Activate account", "Washa akaunti")}
          </Link>
        </p>
        <RequestForm
          key={kind}
          type={school ? "pilot-applications" : "partner-applications"}
        />
        <Link to="/login">
          {t("Already have an account? Sign in", "Una akaunti? Ingia")}
        </Link>
      </div>
    </>
  );
}
export function Login({ login }: { login: (s: Session) => void }) {
  const t = useText(),
    loc = useLocation(),
    params = new URLSearchParams(loc.search),
    activate = params.get("activate") === "1",
    [username, change] = useState(""),
    personal = !activate && guardianName(username);
  const [setup, set] = useState<{
      token: string;
      secret: string;
      name: string;
    } | null>(null),
    [done, finish] = useState(false);
  return (
    <div className="wrap section narrow account-entry">
      <h1>
        {activate
          ? t("Activate account", "Washa akaunti")
          : t("Sign in", "Ingia")}
      </h1>
      <p>
        {activate
          ? t(
              "Use the invitation issued after verification.",
              "Tumia mwaliko baada ya uhakiki.",
            )
          : t(
              "Schools and partners sign in after Sauti reviews and approves their registration. Your verified account opens the right dashboard.",
              "Shule na wadau huingia baada ya Sauti kuhakiki na kukubali usajili. Akaunti yako itafungua huduma zako.",
            )}
      </p>
      {!activate && (
        <p>
          {t(
            "Students use a private link from their matron. No student account is needed.",
            "Wanafunzi hutumia kiungo cha faragha kutoka kwa mlezi wa shule. Hawahitaji akaunti.",
          )}
        </p>
      )}
      {done && !activate && (
        <p role="status">
          {t(
            "Account activated. Sign in below.",
            "Akaunti iko tayari. Ingia hapa chini.",
          )}
        </p>
      )}
      <Form
        key={String(activate) + !!setup}
        icon={activate ? KeyRound : LogIn}
        label={activate ? t("Continue", "Endelea") : t("Log in", "Ingia")}
        submit={async (f) => {
          if (activate && !setup) {
            const data = await api<S["Setup"]>(
              "/auth/invitations/setup",
              "",
              f,
            );
            set({
              token: f.token,
              secret: data.otp_secret,
              name: data.username,
            });
            return;
          }
          if (activate && setup) {
            await api("/auth/invitations/confirm", "", {
              token: setup.token,
              otp: f.otp,
            });
            set(null);
            finish(true);
            window.location.hash = "/login?method=username";
            return;
          }
          login(await signIn(f));
        }}
      >
        {activate ? (
          setup ? (
            <div>
              <p>
                {t(
                  "Add this private setup key to your authenticator and save your username. Do not share this key.",
                  "Ongeza ufunguo huu kwenye programu ya uthibitishaji na hifadhi jina lako. Usimpe mwingine ufunguo.",
                )}
              </p>
              <b>{setup.name}</b>
              <code>{setup.secret}</code>
            </div>
          ) : (
            <label>
              {t("Invitation code", "Msimbo wa mwaliko")}
              <input
                required
                name="token"
                autoComplete="off"
                minLength={43}
                maxLength={43}
              />
            </label>
          )
        ) : (
          <label>
            {t("Username", "Jina la mtumiaji")}
            <input
              required
              name="username"
              onChange={(e) => change(e.target.value)}
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              pattern={personal ? "p-[a-f0-9]{24}" : "[a-z0-9._\\-]{3,64}"}
            />
          </label>
        )}
        {(!activate || !setup) && (
          <label>
            {t(
              "Password · 12 or more characters",
              "Nenosiri · herufi 12 au zaidi",
            )}
            <input
              type="password"
              name="password"
              required
              minLength={12}
              maxLength={256}
              autoComplete={activate ? "new-password" : "current-password"}
            />
          </label>
        )}
        {!personal && (!activate || setup) && (
          <label>
            {t("6-digit authenticator code", "Msimbo wa tarakimu 6")}
            <input
              required
              autoComplete="one-time-code"
              name="otp"
              inputMode="numeric"
              pattern="[0-9]{6}"
            />
          </label>
        )}
      </Form>
      <p className="legalLinks">
        <Link to="/privacy-policy">
          {t("Privacy Policy", "Sera ya Faragha")}
        </Link>
        {" · "}
        <Link to="/terms-of-use">
          {t("Terms of Use", "Masharti ya Matumizi")}
        </Link>
      </p>
      <div className="actions">
        <Link
          to={activate ? "/login?method=username" : "/login?activate=1"}
          onClick={() => {
            change("");
            set(null);
          }}
        >
          {activate
            ? t("Sign in", "Ingia")
            : t("Activate invitation", "Washa akaunti")}
        </Link>
        <Link to="/register">
          {t("Register an organization", "Sajili taasisi")}
        </Link>
        <Link to="/register?as=school">
          {t("Register a school", "Sajili shule")}
        </Link>
      </div>
    </div>
  );
}
function Resources({ token }: { token: string }) {
  const t = useText();
  function file(title: string, content: string) {
    return (
      <a
        key={title}
        className="download"
        download={title + ".txt"}
        href={
          "data:text/plain;charset=utf-8," +
          encodeURIComponent(title + "\n\n" + content)
        }
      >
        <Download />
        {title}
      </a>
    );
  }
  return (
    <Block title={t("Resources", "Nyenzo")}>
      <p>{t("Program briefs", "Muhtasari wa programu")}</p>
      {programs(t).map((p) =>
        file(p.title, p.age + "\n" + p.copy + "\n" + p.detail),
      )}
      <h3>{t("Approved documents", "Nyaraka zilizoidhinishwa")}</h3>
      <p>
        {t(
          "The concept note and formal safeguarding policy will appear here once approved.",
          "Andiko na sera rasmi ya ulinzi zitaonekana hapa zikishaidhinishwa.",
        )}
      </p>
      <Link to="/privacy">
        {t("Read safeguarding guidance", "Soma mwongozo wa ulinzi")}
      </Link>
      <Load<S["Published"][]> path="/partner/resources" token={token}>
        {(items) =>
          items.length ? (
            items.map((r) =>
              file(
                t(r.title_en, r.title_sw),
                t(r.description_en, r.description_sw),
              ),
            )
          ) : (
            <p>
              {t("No additional files yet.", "Hakuna faili nyingine bado.")}
            </p>
          )
        }
      </Load>
    </Block>
  );
}
export const resourceLabels = (
  t: T,
): Record<S["Opportunity"]["kind"], string> => ({
  pads: t("Menstrual supplies (pads)", "Vifaa vya hedhi (pedi)"),
  workshop: t("Education workshop (session)", "Semina ya elimu"),
  interpreters: t(
    "Sign-language interpretation (sessions)",
    "Ukalimani wa lugha ya alama (vipindi)",
  ),
  wheelchair_repair: t(
    "Wheelchair repair (jobs)",
    "Matengenezo ya viti vya magurudumu",
  ),
  accessible_toilet: t("Accessible toilet (facilities)", "Vyoo vinavyofikika"),
  transport: t("Accessible transport (trips)", "Usafiri jumuishi (safari)"),
  braille_materials: t("Braille materials (items)", "Vifaa vya nukta nundu"),
  learning_kits: t("Learning kits (kits)", "Vifaa vya kujifunzia"),
  hygiene_kits: t("Hygiene kits (kits)", "Vifaa vya usafi"),
  retention_support: t(
    "School retention support (sessions)",
    "Msaada wa kuendelea na elimu (vipindi)",
  ),
});
function OfferForm({
  token,
  need,
  onDone,
}: {
  token: string;
  need: S["Opportunity"];
  onDone: () => void;
}) {
  const t = useText(),
    key = useRef<{ body: string; id: string } | undefined>(undefined);
  return (
    <Form
      label={t("Confirm pledge", "Thibitisha ahadi")}
      submit={async (f) => {
        const body = { units: Number(f.units), eta: f.eta };
        if (
          !Number.isSafeInteger(body.units) ||
          body.units < 1 ||
          body.units > need.remaining ||
          !body.eta ||
          body.eta > need.due
        )
          throw new Failure("invalid_input");
        const signature = JSON.stringify(body);
        if (key.current?.body !== signature)
          key.current = { body: signature, id: crypto.randomUUID() };
        await api<S["ID"]>(
          "/partner/opportunities/" + need.id + "/pledges",
          token,
          body,
          "POST",
          key.current.id,
        );
        onDone();
      }}
    >
      <label>
        {t("Quantity", "Kiasi")}
        <input
          name="units"
          type="number"
          min={1}
          max={need.remaining}
          required
        />
      </label>
      <label>
        {t("Delivery date", "Tarehe ya kuwasilisha")}
        <input name="eta" type="date" max={need.due} required />
      </label>
    </Form>
  );
}
const needIcons = {
  pads: Droplets,
  workshop: BookOpenCheck,
  interpreters: Speech,
  wheelchair_repair: Wrench,
  accessible_toilet: Accessibility,
  transport: Bus,
  braille_materials: BookOpen,
  learning_kits: Package,
  hygiene_kits: ShowerHead,
  retention_support: GraduationCap,
} satisfies Record<S["Opportunity"]["kind"], typeof Package>;

function NeedCard({
  need,
  token,
  onDone,
}: {
  need: S["Opportunity"];
  token: string;
  onDone: () => void;
}) {
  const t = useText(),
    Icon = needIcons[need.kind],
    title = resourceLabels(t)[need.kind];
  const delivered = need.delivered >= need.units;
  const due = new Intl.DateTimeFormat(t("en-GB", "sw-TZ"), {
    dateStyle: "medium",
    timeZone: "UTC",
  }).format(new Date(need.due));
  return (
    <article className="need-card" aria-labelledby={"need-" + need.id}>
      <div className="need-top">
        <span className="need-symbol">
          <Icon aria-hidden="true" />
        </span>
        <div>
          {t("Needed by", "Inahitajika kufikia")}
          <time dateTime={need.due}>{due}</time>
        </div>
      </div>
      <h3 id={"need-" + need.id}>{title}</h3>
      <p className="need-place">
        <School aria-hidden="true" size={18} />
        <span>
          <strong>{need.school_name}</strong> · {need.district}
          {need.community_name ? " · " + need.community_name : ""}
        </span>
      </p>
      <div className="need-progress">
        <dl>
          <div>
            <dt>{t("Required", "Inahitajika")}</dt>
            <dd>{need.units}</dd>
          </div>
          <div>
            <dt>{t("Unallocated", "Bado wazi")}</dt>
            <dd>{need.remaining}</dd>
          </div>
          <div>
            <dt>{t("Delivered", "Imepokelewa")}</dt>
            <dd>{need.delivered}</dd>
          </div>
        </dl>
        <div className="need-meter" aria-hidden="true">
          <span style={{ width: (100 * need.delivered) / need.units + "%" }} />
          <span
            style={{
              width:
                (100 *
                  Math.max(0, need.units - need.remaining - need.delivered)) /
                  need.units +
                "%",
            }}
          />
        </div>
      </div>
      {need.remaining > 0 ? (
        <details>
          <summary>
            <HandHeart aria-hidden="true" size={19} />
            {t("Pledge support", "Ahidi msaada")}
            <span className="need-toggle" aria-hidden="true" />
          </summary>
          <OfferForm need={need} token={token} onDone={onDone} />
        </details>
      ) : (
        <div className="need-covered">
          <CheckCircle size={19} aria-hidden="true" />
          {delivered
            ? t("Fully delivered", "Yote yamepokelewa")
            : t("Fully pledged", "Yote yameahidiwa")}
        </div>
      )}
    </article>
  );
}
function Needs({ token }: { token: string }) {
  const selected = new URLSearchParams(useLocation().search).get("need");
  const t = useText(),
    [offset, setOffset] = useState(0),
    [revision, refresh] = useState(0),
    [submitted, setSubmitted] = useState(false);
  return (
    <Block
      title={t(
        "Verified school & community needs",
        "Mahitaji yaliyothibitishwa ya shule na jamii",
      )}
    >
      <p>
        {t(
          "Schools share approved needs with your organization. A pledge reserves the quantity you offer. Children’s names and private requests stay confidential.",
          "Shule hushiriki mahitaji yaliyoidhinishwa na taasisi yako. Ukiahidi msaada, kiasi hicho kinatengwa. Majina na maombi binafsi ya watoto hubaki siri.",
        )}
      </p>
      <button
        className="plain refresh-needs"
        onClick={() => refresh((x) => x + 1)}
      >
        <RefreshCw size={17} aria-hidden="true" />{" "}
        {t("Refresh needs", "Sasisha mahitaji")}
      </button>
      {submitted && (
        <p className="notice" role="status">
          {t(
            "Your pledge was recorded. The school will confirm delivery.",
            "Ahadi yako imerekodiwa. Shule itathibitisha upokeaji.",
          )}
        </p>
      )}
      <Load<S["Opportunity"][]>
        key={revision}
        path={"/partner/opportunities?offset=" + offset}
        token={token}
      >
        {(items) => (
          <>
            {!items.length && (
              <p>
                {t(
                  "No assigned needs are currently available. Ask Sauti to verify your organization and coordinate school access.",
                  "Hakuna mahitaji yaliyopewa taasisi yako sasa. Omba Sauti ithibitishe taasisi na kuratibu ufikiaji wa shule.",
                )}
              </p>
            )}
            {items.length > 0 && (
              <div className="needs-grid">
                {[...items].sort((a, b) =>
                  Number(b.id === selected) - Number(a.id === selected)
                ).map((n) => (
                  <NeedCard
                    key={n.id}
                    need={n}
                    token={token}
                    onDone={() => {
                      setSubmitted(true);
                      refresh((x) => x + 1);
                    }}
                  />
                ))}
              </div>
            )}
            <Pager offset={offset} set={setOffset} count={items.length} />
          </>
        )}
      </Load>
      <h3>{t("Organization commitments", "Ahadi za taasisi")}</h3>
      <Load<S["Pledge"][]>
        key={"pledges-" + revision}
        path="/partner/commitments"
        token={token}
      >
        {(items) =>
          items.length ? (
            <div className="needs-grid">
              {items.map((p) => (
                <article className="need-card commitment-card" key={p.id}>
                  <strong>
                    {p.cancelled
                      ? t("Cancelled", "Imefutwa")
                      : p.received === p.units
                        ? t("Delivered", "Imepokelewa")
                        : t("Awaiting delivery", "Inasubiri upokeaji")}
                  </strong>
                  <div>
                    {t("Delivery date", "Tarehe ya kuwasilisha")} ·{" "}
                    <time dateTime={p.eta}>{p.eta}</time>
                  </div>
                  <dl>
                    <div>
                      <dt>{t("Promised", "Ahadi")}</dt>
                      <dd>{p.units}</dd>
                    </div>
                    <div>
                      <dt>{t("Received", "Imepokelewa")}</dt>
                      <dd>{p.received}</dd>
                    </div>
                  </dl>
                </article>
              ))}
            </div>
          ) : (
            <p>{t("No commitments yet.", "Hakuna ahadi bado.")}</p>
          )
        }
      </Load>
    </Block>
  );
}
export function Portal({
  session,
  save,
  logout,
}: {
  session: PartnerSession | null;
  save: (p: Profile) => void;
  logout: () => void;
}) {
  const t = useText(),
    loc = useLocation();
  if (!session) return <Navigate to="/login" replace />;
  const { profile: p, token } = session;
  const Home = p.kind === "ngo" ? null : partnerHomes[p.kind];
  const links: Destination[] = [
    { path: "", label: t("Overview", "Muhtasari"), icon: House },
    {
      path: "needs",
      label: t("Verified needs", "Mahitaji yaliyothibitishwa"),
      icon: Package,
    },
    {
      path: "requests",
      label: t("Notifications", "Taarifa"),
      icon: Bell,
    },
    { path: "events", label: t("Events", "Matukio"), icon: CalendarDays },
    { path: "resources", label: t("Resources", "Nyenzo"), icon: BookOpen },
    { path: "impact", label: t("Impact", "Matokeo"), icon: ChartNoAxesColumn },
    {
      path: "profile",
      label: t("Edit profile", "Hariri taarifa"),
      icon: UserRound,
    },
  ];
  const priority = {
    ngo: ["needs", "events", "requests"],
    government: ["impact", "needs", "resources"],
    donor: ["needs", "impact", "requests"],
    community: ["events", "resources", "requests"],
    school: ["requests", "events", "resources"],
  }[p.kind];
  const rank = (item: Destination) =>
    !item.path
      ? -1
      : priority.includes(item.path)
        ? priority.indexOf(item.path)
        : priority.length;
  links.sort((a, b) => rank(a) - rank(b));
  return (
    <DashboardFrame
      token={token}
      title={p.organization}
      subtitle={kinds(t)[p.kind] + " · " + p.region}
      root="/partner"
      links={links}
      logout={logout}
    >
      <Load<Profile> key={loc.pathname} path="/partner/profile" token={token}>
        {() => (
          <Routes>
            <Route
              index
              element={
                Home ? (
                  <Home token={token} profile={p} />
                ) : (
                  <Overview
                    token={token}
                    links={links}
                    name={p.contact}
                    title={p.organization}
                    description={interests(t)[p.interest]}
                    root="/partner"
                  />
                )
              }
            />
            <Route
              path="inquiry"
              element={
                <Block
                  title={t(
                    "New partnership inquiry",
                    "Ombi jipya la ushirikiano",
                  )}
                >
                  <RequestForm type="requests" token={token} />
                </Block>
              }
            />
            <Route path="requests" element={<Inbox />} />
            <Route path="needs" element={<Needs token={token} />} />
            <Route path="events" element={<Events token={token} />} />
            <Route path="events/:id" element={<Visit token={token} />} />
            <Route path="resources" element={<Resources token={token} />} />
            <Route
              path="impact"
              element={
                <Block title={t("Impact updates", "Habari za matokeo")}>
                  <Impact />
                </Block>
              }
            />
            <Route
              path="profile"
              element={
                <Block title={t("Organization profile", "Taarifa za taasisi")}>
                  <RequestForm
                    type="profile"
                    token={token}
                    initial={p}
                    onSave={save}
                  />
                </Block>
              }
            />
            <Route path="*" element={<Navigate to="/partner" replace />} />
          </Routes>
        )}
      </Load>
    </DashboardFrame>
  );
}
