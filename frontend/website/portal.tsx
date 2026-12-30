import { useState, type ReactNode, type FormEvent } from "react";
import {
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import {
  CheckCircle,
  Download,
  KeyRound,
  LogIn,
  LogOut,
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
import { date, Events, Impact, Pager, programs, Visit } from "./pages";

type Profile = S["Profile"];
type Session = { token: string; profile: Profile; expires: string };
type Fields = Record<string, string>;
const kinds = (t: T) => ({
  ngo: t("NGO partner", "Shirika lisilo la serikali"),
  government: t("Government / ministry", "Serikali au wizara"),
  donor: t("Donor / company", "Mfadhili au kampuni"),
  school: t("School representative", "Mwakilishi wa shule"),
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
      {preview && <p role="status">{errorText(new Failure("preview"), t)}</p>}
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
}: {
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
        {type === "partner-applications" && (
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
        if (edit) {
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
              defaultValue={initial?.email}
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
              defaultValue={initial?.phone}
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
  const t = useText();
  return (
    <>
      <Intro
        title={t("Register as a partner", "Jisajili kama mshirika")}
        copy={t(
          "Students access Sauti through their school.",
          "Wanafunzi hupata huduma za Sauti kupitia shule zao.",
        )}
      />
      <div className="wrap section narrow">
        <p>
          {t(
            "Your application is reviewed before access is granted. Already invited?",
            "Maombi yako yatahakikiwa kabla ya kupata akaunti. Una mwaliko?",
          )}{" "}
          <Link to="/login?activate=1">
            {t("Activate account", "Washa akaunti")}
          </Link>
        </p>
        <RequestForm type="partner-applications" />
      </div>
    </>
  );
}
export function Login({
  logged,
  login,
}: {
  logged: boolean;
  login: (s: Session) => void;
}) {
  const t = useText(),
    loc = useLocation(),
    activate = loc.search.includes("activate=1");
  const [setup, set] = useState<{
      token: string;
      secret: string;
      name: string;
    } | null>(null),
    [done, finish] = useState(false);
  if (logged) return <Navigate replace to="/partner" />;
  return (
    <div className="wrap section narrow">
      <h1>
        {activate
          ? t("Activate account", "Washa akaunti")
          : t("Partner login", "Ingia kama mshirika")}
      </h1>
      <p>
        {t(
          "Students access Sauti through their school.",
          "Wanafunzi hupata huduma za Sauti kupitia shule zao.",
        )}
      </p>
      {done && (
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
            window.location.hash = "/login";
            return;
          }
          const auth = await api<S["Token"]>("/auth/login", "", f);
          try {
            const profile = await api<Profile>(
              "/partner/profile",
              auth.access_token,
            );
            login({
              profile,
              token: auth.access_token,
              expires: auth.expires_at,
            });
          } catch (e) {
            await api("/auth/logout", auth.access_token, {}).catch(() => {});
            throw e;
          }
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
              autoComplete="username"
              pattern="[a-z0-9._\-]{3,64}"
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
        {(!activate || setup) && (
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
          onClick={() => set(null)}
          to={activate ? "/login" : "/login?activate=1"}
        >
          {activate
            ? t("Log in", "Ingia")
            : t("Activate invitation", "Tumia mwaliko")}
        </Link>
        <Link to="/register">
          {t("Register as partner", "Jisajili kama mshirika")}
        </Link>
      </div>
    </div>
  );
}
function History({ token }: { token: string }) {
  const t = useText(),
    [offset, set] = useState(0);
  const labels: Fields = {
    application: t("Registration", "Usajili"),
    event: t("Event request", "Ombi la tukio"),
    inquiry: t("Inquiry", "Swali"),
    approved: t("Approved", "Limeidhinishwa"),
    in_review: t("Under review", "Linahakikiwa"),
    submitted: t("Submitted", "Limetumwa"),
    declined: t("Declined", "Limekataliwa"),
    closed: t("Closed", "Limefungwa"),
  };
  return (
    <Block title={t("My requests", "Maombi yangu")}>
      <Load<S["RequestSummary"][]>
        path={"/partner/requests?offset=" + offset}
        token={token}
      >
        {(items) => (
          <>
            {!items.length && (
              <p>{t("No requests here.", "Hakuna maombi hapa.")}</p>
            )}
            {items.map((item) => (
              <article key={item.id} className="paper">
                <h3>
                  {labels[item.kind]} · {labels[item.status]}
                </h3>
                {date(item.updated, t)}
                <code>{item.id}</code>
              </article>
            ))}
            <Pager {...{ offset, set, count: items.length }} />
          </>
        )}
      </Load>
    </Block>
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
export function Portal({
  session,
  save,
  logout,
}: {
  session: Session | null;
  save: (p: Profile) => void;
  logout: () => void;
}) {
  const t = useText(),
    loc = useLocation();
  if (!session) return <Navigate to="/login" replace />;
  const { profile: p, token } = session;
  return (
    <>
      <div className="intro">
        <div className="wrap">
          <h1>{p.organization}</h1>
          <p>
            {kinds(t)[p.kind]} · {p.region}
          </p>
          <button className="plain" onClick={logout}>
            <LogOut />
            {t("Log out", "Toka")}
          </button>
        </div>
      </div>
      <nav className="wrap portal">
        {Object.entries({
          "": t("Home", "Mwanzo"),
          requests: t("My requests", "Maombi yangu"),
          events: t("Events", "Matukio"),
          resources: t("Resources", "Nyenzo"),
          impact: t("Impact", "Matokeo"),
          profile: t("Edit profile", "Hariri taarifa"),
        }).map(([key, label]) => (
          <NavLink
            key={key}
            end={!key}
            to={"/partner" + (key ? "/" + key : "")}
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <Load<Profile> key={loc.pathname} path="/partner/profile" token={token}>
        {() => (
          <Routes>
            <Route
              index
              element={
                <Block title={t("Welcome, ", "Karibu, ") + p.contact}>
                  <p>
                    {p.email} · {p.phone}
                  </p>
                  <p>{interests(t)[p.interest]}</p>
                  <h3>
                    {t("New partnership inquiry", "Ombi jipya la ushirikiano")}
                  </h3>
                  <RequestForm type="requests" token={token} />
                </Block>
              }
            />
            <Route path="requests" element={<History token={token} />} />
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
    </>
  );
}
