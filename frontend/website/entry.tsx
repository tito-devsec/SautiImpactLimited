import logo from "../public/brand/sauti.svg";
import { useContext, useEffect, useRef, useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import { Mail, Phone, Clock3 } from "lucide-react";
import { api, preview, Failure, errorText, useText, type S } from "./shared";
import { openWorkspace, type Session } from "./accounts";
import { RequestForm, Login, Register } from "./portal";
import { Tools } from "./dashboard";

type Props = { login: (s: Session) => void; register?: boolean };
type Proof = S["Verified"];
type GoogleID = {
  initialize: (options: {
    client_id: string;
    nonce: string;
    auto_select: boolean;
    callback: (result: { credential: string }) => void;
  }) => void;
  renderButton: (node: HTMLElement, opts: Record<string, unknown>) => void;
};
declare global {
  interface Window {
    google?: { accounts: { id: GoogleID } };
  }
}
let loader: Promise<void> | undefined;
function googleScript() {
  if (window.google?.accounts.id) return Promise.resolve();
  if (!loader)
    loader = new Promise<void>((resolve, reject) => {
      const tag = document.createElement("script");
      tag.src = "https://accounts.google.com/gsi/client";
      tag.async = true;
      tag.onload = () => resolve();
      tag.onerror = () => {
        loader = undefined;
        reject(new Failure("google_unavailable"));
      };
      document.head.appendChild(tag);
    });
  return loader;
}
function GoogleButton({
  verify,
  unavailable,
}: {
  verify: (key: string, value: string) => void;
  unavailable: () => void;
}) {
  const t = useText(),
    lang = t("en", "sw"),
    mount = useRef<HTMLDivElement>(null),
    callback = useRef(verify);
  callback.current = verify;
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (preview) return;
    let active = true;
    const node = mount.current!;
    async function setup() {
      const start = await api<S["Challenge"]>("/auth/challenge", "", {
        channel: "google",
      });
      if (!active || !start.client_id) return;
      await googleScript();
      if (!active || !window.google) return;
      const id = window.google.accounts.id;
      id.initialize({
        client_id: start.client_id,
        nonce: start.challenge,
        auto_select: false,
        callback: (r) => {
          if (active) callback.current(start.challenge, r.credential);
        },
      });
      node.replaceChildren();
      id.renderButton(node, {
        theme: "outline",
        size: "large",
        text: "continue_with",
        width: Math.min(400, node.clientWidth),
        locale: lang,
      });
      setReady(true);
    }
    void setup().catch(() => setReady(false));
    const renew = setInterval(() => {
      if (!document.hidden) void setup().catch(() => setReady(false));
    }, 240000);
    return () => {
      active = false;
      clearInterval(renew);
      node.replaceChildren();
    };
  }, [lang]);
  return (
    <>
      <div ref={mount} className="google-mount" data-ready={ready} />
      {!ready && (
        <button type="button" className="entry-choice" onClick={unavailable}>
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="#4285F4"
              d="M22.6 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.95a5.08 5.08 0 0 1-2.2 3.34v2.78h3.58c2.1-1.93 3.27-4.78 3.27-8.13Z"
            />
            <path
              fill="#34A853"
              d="M12 23c2.97 0 5.46-.98 7.33-2.62l-3.58-2.78A6.62 6.62 0 0 1 12 18.68a6.66 6.66 0 0 1-6.28-4.61H2.04v2.86A11.07 11.07 0 0 0 12 23Z"
            />
            <path
              fill="#FBBC05"
              d="M5.72 14.07A6.44 6.44 0 0 1 5.72 9.93V7.07H2.04a11.1 11.1 0 0 0 0 9.86Z"
            />
            <path
              fill="#EA4335"
              d="M12 5.32c1.64 0 3.11.56 4.27 1.67l3.19-3.19A10.72 10.72 0 0 0 12 1a11.07 11.07 0 0 0-9.96 6.07l3.68 2.86A6.66 6.66 0 0 1 12 5.32Z"
            />
          </svg>
          {t("Continue with Google", "Endelea kwa Google")}
        </button>
      )}
    </>
  );
}

export function Entry({ register = false, login }: Props) {
  const t = useText(),
    tools = useContext(Tools),
    params = new URLSearchParams(useLocation().search),
    method = params.get("method");
  const [school, schoolMode] = useState(params.get("as") === "school");
  const [email, change] = useState(false),
    [address, edit] = useState(""),
    [key, challenge] = useState(""),
    [code, enter] = useState("");
  const [proof, set] = useState<Proof>(),
    [busy, wait] = useState(false),
    [err, fail] = useState<unknown>(),
    [reference, receipt] = useState("");
  const activation = params.has("activate"),
    legacy = method === "username" || activation,
    original = register && method === "form";
  const otp = !!key || proof?.step === "authenticator";
  const heading = register
    ? t("Create your account", "Fungua akaunti yako")
    : t("Welcome back", "Karibu tena");
  const field = email
    ? t("Email address", "Barua pepe")
    : t("Phone number", "Namba ya simu");
  const channel = email ? "email" : "phone";
  const valid = otp
    ? /^\d{6}$/.test(code)
    : email
      ? /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(address)
      : /^(0|\+?255)[67]\d{8}$/.test(address);
  const reset = () => {
    challenge("");
    edit("");
    enter("");
    set(undefined);
    fail(undefined);
  };
  async function run(action: () => Promise<void>) {
    if (busy) return;
    wait(true);
    fail(undefined);
    try {
      await action();
    } catch (e) {
      fail(e);
    } finally {
      wait(false);
    }
  }
  async function verify(challenge: string, credential: string) {
    const result = await api<Proof>("/auth/verify", "", {
      challenge,
      credential,
    });
    set(result);
    enter("");
    change(false);
  }
  async function next() {
    if (proof?.step === "authenticator") {
      const session = await api<S["WorkspaceToken"]>("/auth/complete", "", {
        ticket: proof.ticket,
        otp: code,
      });
      login(await openWorkspace(session));
    } else if (key) await verify(key, code);
    else
      challenge(
        (await api<S["Challenge"]>("/auth/challenge", "", { channel, address }))
          .challenge,
      );
  }
  if (["guardian", "student"].includes(params.get("as") || "") && register)
    return <Navigate replace to="/login" />;
  return (
    <section className="entry-screen">
      <div className="entry-tools">
        <Link
          to="/"
          aria-label={t("Sauti Impact home", "Mwanzo wa Sauti Impact")}
        >
          <img src={logo} alt="Sauti Impact Limited" width="120" height="28" />
        </Link>
        <button onClick={tools.toggle}>{t("SW", "EN")}</button>
      </div>
      <div
        className={
          "entry-column" +
          (proof?.step === "details" || original ? " entry-details" : "")
        }
      >
        {legacy ? (
          <Login login={login} />
        ) : original ? (
          <Register />
        ) : proof?.step === "details" ? (
          <>
            <h1>
              {school
                ? t("School details", "Taarifa za shule")
                : t("Organization details", "Taarifa za taasisi")}
            </h1>
            <p>
              {t(
                "Sauti will review your application before you can sign in.",
                "Sauti itahakiki ombi lako kabla ya kuruhusu kuingia.",
              )}
            </p>
            <button className="plain" onClick={() => schoolMode(!school)}>
              {school
                ? t(
                    "Register a partner organization",
                    "Sajili taasisi mshirika",
                  )
                : t(
                    "Register as school staff",
                    "Jisajili kama mtumishi wa shule",
                  )}
            </button>
            <RequestForm
              key={String(school)}
              type={school ? "pilot-applications" : "partner-applications"}
              proof={proof}
              applied={(id) => {
                receipt(id);
                set({ step: "pending" });
              }}
            />
          </>
        ) : proof && proof.step !== "authenticator" ? (
          <>
            <Clock3 aria-hidden="true" />
            <h1>
              {proof.step === "activate"
                ? t("Activate your account", "Washa akaunti yako")
                : proof.step === "pending"
                  ? t("Awaiting approval", "Inasubiri idhini")
                  : t("Application closed", "Ombi limefungwa")}
            </h1>
            <p>
              {proof.step === "activate"
                ? t(
                    "Use your private invitation to set up your authenticator.",
                    "Tumia mwaliko wako kuweka uthibitishaji.",
                  )
                : proof.step === "pending"
                  ? t(
                      "Your details are with Sauti for review. If approved, you’ll receive a private invitation.",
                      "Sauti inahakiki taarifa zako. Ukiidhinishwa utapokea mwaliko wa faragha.",
                    )
                  : t(
                      "Contact Sauti about your application.",
                      "Wasiliana na Sauti kuhusu ombi lako.",
                    )}
            </p>
            {reference && (
              <p>
                {t("Reference", "Kumbukumbu")} · {reference}
              </p>
            )}
            <Link
              className="entry-choice"
              to={proof.step === "activate" ? "/login?activate=1" : "/"}
            >
              {proof.step === "activate"
                ? t("Activate invitation", "Washa akaunti")
                : t("Return home", "Rudi mwanzo")}
            </Link>
          </>
        ) : (
          <>
            <h1>{otp ? t("Enter your code", "Weka msimbo wako") : heading}</h1>
            <p>
              {otp
                ? proof
                  ? t(
                      "Use the six-digit code in your authenticator.",
                      "Tumia msimbo wa tarakimu sita wa programu yako.",
                    )
                  : t("Enter the code sent to ", "Weka msimbo uliotumwa kwa ") +
                    address
                : email
                  ? t(
                      "Enter your email to continue",
                      "Weka barua pepe kuendelea",
                    )
                  : register
                    ? t(
                        "Enter your phone number to get started",
                        "Weka namba ya simu kuanza",
                      )
                    : t(
                        "Enter your phone number to continue",
                        "Weka namba ya simu kuendelea",
                      )}
            </p>
            <form
              className="entry-start"
              onSubmit={(e) => {
                e.preventDefault();
                if (valid) void run(next);
              }}
            >
              <label>
                {otp ? t("Verification code", "Msimbo wa uthibitisho") : field}
                {otp ? (
                  <input
                    key="code"
                    required
                    type="text"
                    inputMode="numeric"
                    maxLength={6}
                    value={code}
                    autoComplete="one-time-code"
                    onChange={(e) => enter(e.target.value)}
                  />
                ) : (
                  <input
                    key={channel}
                    required
                    type={email ? "email" : "tel"}
                    autoComplete={email ? "email" : "tel"}
                    value={address}
                    placeholder={email ? "name@example.org" : "0712345678"}
                    maxLength={email ? 254 : 16}
                    onChange={(e) => edit(e.target.value)}
                  />
                )}
              </label>
              <button className="entry-submit" disabled={busy || !valid}>
                {busy
                  ? t("Please wait…", "Subiri…")
                  : otp
                    ? t("Verify code", "Thibitisha msimbo")
                    : t("Send code", "Tuma msimbo")}
              </button>
            </form>
            {!!err && <p role="alert">{errorText(err, t)}</p>}
            {otp ? (
              <button className="plain" onClick={reset}>
                {t("Start again", "Anza tena")}
              </button>
            ) : (
              <>
                <div className="entry-divider">{t("OR", "AU")}</div>
                <GoogleButton
                  verify={(k, v) => void run(() => verify(k, v))}
                  unavailable={() =>
                    fail(
                      new Failure(preview ? "preview" : "google_unavailable"),
                    )
                  }
                />
                <button
                  className="entry-choice"
                  disabled={busy}
                  onClick={() => {
                    reset();
                    change(!email);
                  }}
                >
                  {email ? <Phone /> : <Mail />}
                  {email
                    ? t("Continue with phone", "Endelea kwa simu")
                    : t("Continue with email", "Endelea kwa barua pepe")}
                </button>
              </>
            )}
            <div className="entry-switch">
              {register
                ? t("Already have an account? ", "Una akaunti? ")
                : t("Don’t have an account? ", "Huna akaunti? ")}
              <Link to={register ? "/login" : "/register"}>
                {register ? t("Sign in", "Ingia") : t("Sign up", "Jisajili")}
              </Link>
            </div>
            <div className="entry-extra">
              {register ? (
                <Link
                  to={"/register?method=form" + (school ? "&as=school" : "")}
                >
                  {t("Apply directly", "Tuma ombi moja kwa moja")}
                </Link>
              ) : (
                <Link to="/login?method=username">
                  {t("Use username", "Tumia jina la mtumiaji")}
                </Link>
              )}
              <Link to="/login?activate=1">
                {t("Activate invitation", "Washa akaunti")}
              </Link>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
