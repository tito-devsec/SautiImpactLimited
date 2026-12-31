import { Tools } from "./dashboard";
import { Activity } from "./participation";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
} from "react-router-dom";
import {
  Accessibility,
  ChevronDown,
  Contrast,
  Globe2,
  LogIn,
  Menu,
  Type,
  X,
  Mail,
  HandHeart,
  Shield,
  LogOut,
  Pause,
} from "lucide-react";
import logo from "../public/brand/sauti-white.svg";
import { Language, useText, CTA, api, type S, type T } from "./shared";
import {
  Home,
  Programs,
  ProgramPage,
  programs,
  Page,
  Events,
  Visit,
} from "./pages";
import { Entry } from "./entry";
import { Portal, RequestForm } from "./portal";
import { PolicyPage } from "./policies";
import "@fontsource-variable/outfit";
import "@fontsource-variable/dm-sans";
import "./style.css";

import { isPersonal, rolePath, type Session } from "./accounts";
import "./dashboard.css";
import "./desk.css";
import "./inbox.css";
import "./entry.css";
import "./role-home.css";
const MemberDashboard = lazy(() => import("./member"));
function useSetting(key: string) {
  const [value, set] = useState(() => {
    try {
      return localStorage.getItem(key) === "1";
    } catch {
      return false;
    }
  });
  return [
    value,
    () => {
      try {
        localStorage.setItem(key, value ? "0" : "1");
      } catch {}
      set(!value);
    },
  ] as const;
}
function Site() {
  const [sw, toggle] = useSetting("sauti-language-sw"),
    [large, resize] = useSetting("sauti-large"),
    [dark, contrast] = useSetting("sauti-contrast"),
    [paused, togglePhotos] = useSetting("sauti-pause-photos");
  const [session, set] = useState<Session | null>(null),
    loc = useLocation(),
    main = useRef<HTMLElement>(null);
  const t: T = (a, b) => (sw ? b : a);
  useEffect(() => {
    document.documentElement.lang = sw ? "sw" : "en";
    document.documentElement.className = [
      large ? "large" : "",
      dark ? "contrast" : "",
    ].join(" ");
  }, [sw, large, dark]);
  useEffect(() => {
    const target = document.getElementById(loc.hash.slice(1));
    if (target) {
      target.scrollIntoView();
      target.tabIndex = -1;
      target.focus({ preventScroll: true });
    } else window.scrollTo(0, 0);
    if (!target) main.current?.focus({ preventScroll: true });
    if (
      !("IntersectionObserver" in window) ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    const observer = new IntersectionObserver(
      (entries) =>
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.remove("waiting");
            observer.unobserve(entry.target);
          }
        }),
      { rootMargin: "0px 0px 48px" },
    );
    document
      .querySelectorAll(
        "main .reveal, main .split, main .photos, main .values, footer .connect",
      )
      .forEach((el) => {
        if (el.getBoundingClientRect().top > innerHeight) {
          el.classList.add("waiting");
          observer.observe(el);
        }
      });
    return () => {
      observer.disconnect();
      document
        .querySelectorAll(".waiting")
        .forEach((el) => el.classList.remove("waiting"));
    };
  }, [loc]);
  useEffect(() => {
    if (!session) return;
    const id = setTimeout(
      () => set(null),
      Math.max(0, Date.parse(session.expires) - Date.now()),
    );
    return () => clearTimeout(id);
  }, [session]);
  useEffect(() => {
    const expire = () => set(null);
    window.addEventListener("sauti-session-expired", expire);
    return () => window.removeEventListener("sauti-session-expired", expire);
  }, []);
  const entry = loc.pathname === "/login" || loc.pathname === "/register";
  const activity = loc.pathname.startsWith("/participate/");
  const internal =
    !!session &&
    /^\/(school|partner|guardian|coordinator)(\/|$)/.test(loc.pathname);
  const logout = () => {
    if (session)
      void api(
        isPersonal(session) ? "/portal/logout" : "/auth/logout",
        session.token,
        {},
        "POST",
      ).catch(() => {});
    set(null);
  };
  return (
    <Language.Provider value={t}>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          main.current?.focus();
        }}
      >
        {t("Skip to content", "Ruka hadi maudhui")}
      </a>
      <Tools.Provider value={{ toggle, resize, contrast, large, dark }}>
        {!internal && !entry && !activity && (
          <Header
            {...{
              toggle,
              large,
              resize,
              dark,
              contrast,
              logout,
              paused,
              togglePhotos,
            }}
            logged={session ? rolePath(session) : ""}
          />
        )}
        <main tabIndex={-1} ref={main} id="main">
          <Routes>
            <Route
              path="/participate/:code"
              element={<Activity toggle={toggle} />}
            />
            <Route path="/" element={<Home paused={paused} />} />
            <Route path="/programs" element={<Programs />} />
            <Route path="/programs/:slug" element={<ProgramPage />} />
            {[
              "schools",
              "partners",
              "about",
              "privacy",
              "contact",
              "stories",
            ].map((page) => (
              <Route
                key={page}
                path={"/" + page}
                element={<Page key={page} page={page} />}
              />
            ))}
            <Route path="/privacy-policy" element={<PolicyPage />} />
            <Route path="/terms-of-use" element={<PolicyPage terms />} />
            <Route path="/events" element={<Events />} />
            <Route path="/events/:id" element={<Visit />} />
            <Route
              path="/login"
              element={
                session ? (
                  <Navigate to={rolePath(session)} replace />
                ) : (
                  <Entry key={loc.pathname + loc.search} login={set} />
                )
              }
            />
            {["school", "guardian", "coordinator"].map((kind) => (
              <Route
                key={kind}
                path={"/" + kind + "/*"}
                element={
                  !session ? (
                    <Navigate to="/login" replace />
                  ) : session.kind === "partner" || session.kind !== kind ? (
                    <Navigate to={rolePath(session)} replace />
                  ) : (
                    <Suspense
                      fallback={
                        <p className="wrap section" role="status">
                          {t("Loading…", "Inapakia…")}
                        </p>
                      }
                    >
                      <MemberDashboard
                        session={session}
                        logout={logout}
                        lang={sw ? "sw" : "en"}
                      />
                    </Suspense>
                  )
                }
              />
            ))}
            <Route
              path="/dashboard"
              element={
                <Navigate to={session ? rolePath(session) : "/login"} replace />
              }
            />
            <Route
              path="/register"
              element={
                session ? (
                  <Navigate to={rolePath(session)} replace />
                ) : (
                  <Entry key={loc.pathname + loc.search} login={set} register />
                )
              }
            />
            <Route
              path="/partner/*"
              element={
                session && session.kind !== "partner" ? (
                  <Navigate to={rolePath(session)} replace />
                ) : (
                  <Portal
                    session={session}
                    save={(profile) =>
                      session?.kind === "partner" &&
                      set({ ...session, profile })
                    }
                    logout={logout}
                  />
                )
              }
            />
            <Route
              path="*"
              element={
                <section className="wrap section">
                  <h1>404</h1>
                  <Link to="/">{t("Return home", "Rudi mwanzo")}</Link>
                </section>
              }
            />
          </Routes>
        </main>
        {!session && !entry && !activity && <Footer />}
      </Tools.Provider>
    </Language.Provider>
  );
}
type Controls = {
  toggle: () => void;
  large: boolean;
  resize: () => void;
  dark: boolean;
  contrast: () => void;
  paused: boolean;
  togglePhotos: () => void;
  logged: string;
  logout: () => void;
};
type Item = [string, string];
type Group = { key: string; label: string; columns: Item[][] };
function navigation(t: T): Group[] {
  const [rights, voice, access] = programs(t).map(
    (p) => ["/programs/" + p.slug, p.title] as Item,
  );
  return [
    {
      key: "programs",
      label: t("Programs", "Programu"),
      columns: [
        [["/programs", t("All programs", "Programu zote")], rights, voice],
        [
          access,
          ["/events", t("Upcoming visits", "Ziara zijazo")],
          ["/events#host", t("Host a visit", "Andaa ziara")],
        ],
        [
          ["/schools", t("Early years support", "Msaada wa miaka ya awali")],
          ["/programs#ages", t("Support by age", "Msaada kwa umri")],
          ["/privacy", t("Consent and privacy", "Ridhaa na faragha")],
        ],
      ],
    },
    {
      key: "join",
      label: t("Get involved", "Shiriki"),
      columns: [
        [
          ["/schools", t("For schools", "Kwa shule")],
          [
            "/schools#requirements",
            t("Pilot requirements", "Mahitaji ya majaribio"),
          ],
          ["/schools#apply", t("Join the pilot", "Jiunge na majaribio")],
          [
            "/register?as=school",
            t("Register your school", "Sajili shule yako"),
          ],
        ],
        [
          ["/partners", t("Partners & NGOs", "Washirika na mashirika")],
          ["/partners#apply", t("Partnership inquiry", "Omba ushirikiano")],
          ["/register", t("Register as a partner", "Jisajili kama mshirika")],
        ],
        [
          ["/events", t("Accessible events", "Matukio jumuishi")],
          ["/events#host", t("Host an event", "Andaa tukio")],
          ["/contact", t("Talk to Sauti", "Wasiliana nasi")],
        ],
      ],
    },
    {
      key: "about",
      label: t("About", "Kuhusu"),
      columns: [
        [
          ["/about", t("Our story", "Historia yetu")],
          ["/about#vision", t("Our vision", "Maono yetu")],
          ["/about#values", t("Our values", "Maadili yetu")],
          ["/about#founder", t("About the founder", "Kuhusu mwanzilishi")],
          ["/about#team", t("Our team", "Timu yetu")],
        ],
        [
          ["/stories", t("Stories & impact", "Simulizi na matokeo")],
          ["/about#pilot", t("Dar es Salaam pilot", "Majaribio Dar es Salaam")],
          ["/stories#updates", t("Pilot updates", "Habari za majaribio")],
        ],
        [
          ["/privacy", t("Safeguarding & privacy", "Ulinzi na faragha")],
          [
            "/privacy#consent",
            t("Who gives permission?", "Nani anatoa ridhaa?"),
          ],
          ["/privacy-policy", t("Privacy Policy", "Sera ya Faragha")],
          ["/terms-of-use", t("Terms of Use", "Masharti ya Matumizi")],
          ["/contact", t("Contact us", "Wasiliana nasi")],
        ],
      ],
    },
  ];
}
function Brand() {
  return (
    <Link to="/" className="logo">
      <img src={logo} alt="Sauti Impact Limited" />
      <span aria-hidden="true">Impact Limited</span>
    </Link>
  );
}
function Header({
  toggle,
  large,
  resize,
  dark,
  contrast,
  paused,
  togglePhotos,
  logged,
  logout,
}: Controls) {
  const t = useText(),
    loc = useLocation(),
    [open, show] = useState(""),
    [mobile, menu] = useState(false),
    [scroll, set] = useState(false);
  const ref = useRef<HTMLElement>(null),
    trigger = useRef<HTMLButtonElement>(null),
    hide = useRef<number | undefined>(undefined);
  const clear = () => window.clearTimeout(hide.current);
  const close = () => {
    clear();
    show("");
    menu(false);
  };
  useEffect(close, [loc]);
  useEffect(() => {
    if (!mobile) return;
    document.body.style.overflow = "hidden";
    ref.current
      ?.querySelector<HTMLButtonElement>("nav button")
      ?.focus({ preventScroll: true });
    return () => {
      document.body.style.overflow = "";
    };
  }, [mobile]);
  useEffect(() => {
    const update = () => set(window.scrollY > 72),
      outside = (e: Event) => {
        if (!ref.current?.contains(e.target as Node)) close();
      };
    const breakpoint = matchMedia("(max-width: 1080px)");
    breakpoint.addEventListener("change", close);
    update();
    window.addEventListener("scroll", update, { passive: true });
    document.addEventListener("pointerdown", outside);
    return () => {
      clear();
      breakpoint.removeEventListener("change", close);
      window.removeEventListener("scroll", update);
      document.removeEventListener("pointerdown", outside);
    };
  }, []);
  const [program, join, about] = navigation(t);
  const group = ({ key, label, columns }: Group) => (
    <div
      key={key}
      className="menu"
      onMouseEnter={() => {
        if (!mobile && matchMedia("(hover:hover)").matches) {
          clear();
          show(key);
        }
      }}
      onMouseLeave={() => {
        if (!mobile) {
          clear();
          hide.current = window.setTimeout(
            () => show((prev) => (prev === key ? "" : prev)),
            135,
          );
        }
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget))
          show((prev) => (prev === key ? "" : prev));
      }}
    >
      <button
        aria-expanded={open === key}
        aria-controls={"menu-" + key}
        onClick={(e) => {
          clear();
          show(
            open === key &&
              (mobile || !e.detail || !matchMedia("(hover:hover)").matches)
              ? ""
              : key,
          );
        }}
      >
        {label}
        <ChevronDown />
      </button>
      <div className="mega" id={"menu-" + key} hidden={open !== key}>
        {columns.map((col) => (
          <div key={col[0][0]}>
            {col.map(([url, title]) => (
              <Link key={url} to={url} onClick={close}>
                {title}
              </Link>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
  return (
    <header
      ref={ref}
      className={[
        loc.pathname === "/" ? "home" : "inner",
        scroll ? "stuck" : "",
        mobile ? "expanded" : "",
      ].join(" ")}
      onBlur={(e) => {
        if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget))
          close();
      }}
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          if (open) {
            ref.current
              ?.querySelector<HTMLButtonElement>(
                "button[aria-expanded=true]:not(.hamb)",
              )
              ?.focus();
            show("");
          } else if (mobile) {
            close();
            trigger.current?.focus();
          }
        }
        if (e.key === "Tab" && mobile) {
          const buttons = Array.from(
            ref.current!.querySelectorAll<HTMLElement>("button,a"),
          ).filter((x) => x.offsetWidth > 0);
          const first = buttons[0],
            last = buttons[buttons.length - 1];
          if (e.shiftKey && document.activeElement === first) {
            e.preventDefault();
            last.focus();
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault();
            first.focus();
          }
        }
      }}
    >
      <div className="bar">
        <Brand />
        <div className="rail">
          <nav aria-label={t("Main menu", "Menyu kuu")} id="primary">
            {group(program)}
            {group(join)}
            <Link to="/events">{t("Events", "Matukio")}</Link>
            <Link to="/stories">{t("Impact", "Matokeo")}</Link>
            {group(about)}
            <Link className="mobileOnly" to="/contact">
              {t("Contact us", "Wasiliana nasi")}
            </Link>
            {logged && (
              <button onClick={logout}>
                <LogOut />
                {t("Log out", "Toka")}
              </button>
            )}
          </nav>
          <div className="tools">
            <button
              onClick={toggle}
              aria-label={t("Badili kwenda Kiswahili", "Switch to English")}
            >
              <Globe2 />
              {t("SW", "EN")}
            </button>
            <div
              className="prefs"
              onBlur={(e) => {
                if (
                  !e.currentTarget.contains(e.relatedTarget) &&
                  open === "access"
                )
                  show("");
              }}
            >
              <button
                aria-label={t("Accessibility", "Ufikivu")}
                aria-expanded={open === "access"}
                onClick={() => show(open === "access" ? "" : "access")}
              >
                <Accessibility />
              </button>
              {open === "access" && (
                <div className="access">
                  <button onClick={resize} aria-pressed={large}>
                    <Type />
                    {t("Large text", "Maandishi makubwa")}
                  </button>
                  <button onClick={contrast} aria-pressed={dark}>
                    <Contrast />
                    {t("High contrast", "Utofauti mkubwa")}
                  </button>
                  <button onClick={togglePhotos} aria-pressed={paused}>
                    <Pause />
                    {t("Pause hero photos", "Sitisha picha za mwanzo")}
                  </button>
                </div>
              )}
            </div>
            <CTA to={logged || "/login"} icon={LogIn}>
              {logged ? t("My portal", "Akaunti") : t("Sign in", "Ingia")}
            </CTA>
            <button
              ref={trigger}
              className="hamb"
              aria-expanded={mobile}
              aria-controls="primary"
              aria-label={
                mobile ? t("Close menu", "Funga menyu") : t("Menu", "Menyu")
              }
              onClick={() => {
                show("");
                menu(!mobile);
              }}
            >
              {mobile ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
function Footer() {
  const t = useText(),
    { pathname } = useLocation();
  const publicPage =
    ["/", "/about", "/programs", "/privacy", "/stories"].includes(pathname) ||
    pathname.startsWith("/programs/");
  return (
    <footer>
      {publicPage && (
        <div className="connect" key={pathname}>
          <div className="wrap split">
            <div>
              <h2>{t("Get in touch", "Wasiliana nasi")}</h2>
              <p>
                {t(
                  "Have a question about Sauti or the school pilot? Send our team a message.",
                  "Una swali kuhusu Sauti au majaribio shuleni? Tuandikie.",
                )}
              </p>
              <RequestForm type="contact" />
            </div>
            <div>
              <h2>{t("Our story", "Historia yetu")}</h2>
              <p>
                {t(
                  "Sauti means voice in Kiswahili. Our work began with a question about school life in Tanzania. How can a child ask for help in private when she cannot bring a phone to school?",
                  "Sauti ilianza na swali kuhusu maisha ya shule nchini Tanzania. Mtoto anawezaje kuomba msaada kwa faragha ikiwa haruhusiwi kuwa na simu shuleni?",
                )}
              </p>
              <CTA to="/about#beginnings" icon={HandHeart}>
                {t("How it started", "Tulivyoanza")}
              </CTA>
            </div>
          </div>
        </div>
      )}
      <div className="foot">
        <div className="footTop">
          <Brand />
          <CTA to="/contact" icon={Mail}>
            {t("Contact us", "Wasiliana nasi")}
          </CTA>
        </div>
        <div className="directory">
          <div>
            <h3>{t("Where we work", "Tunapofanya kazi")}</h3>
            <p>
              Dar es Salaam,
              <br />
              Tanzania
            </p>
            <Link to="/about#pilot">
              {t("School pilot", "Majaribio shuleni")}
            </Link>
          </div>
          <div>
            <h3>{t("Schools", "Shule")}</h3>
            <Link to="/schools">{t("For schools", "Kwa shule")}</Link>
            <Link to="/programs">{t("Programs", "Programu")}</Link>
            <Link to="/events">{t("Accessible visits", "Ziara jumuishi")}</Link>
          </div>
          <div>
            <h3>{t("Contact us", "Wasiliana nasi")}</h3>
            <Link to="/contact">{t("Send a message", "Tuma ujumbe")}</Link>
            <Link to="/partners#apply">
              {t("Partner inquiries", "Maombi ya ushirikiano")}
            </Link>
          </div>
          <div>
            <h3>{t("Partners", "Washirika")}</h3>
            <Link to="/login">{t("Sign in", "Ingia")}</Link>
            <Link to="/register">{t("Register", "Jisajili")}</Link>
          </div>
        </div>
        <div className="footBottom">
          <div className="pledge">
            <Shield />
            {t(
              "Children’s rights in Tanzanian schools",
              "Haki za watoto shuleni Tanzania",
            )}
          </div>
          <div>
            <h3>{t("Accountability", "Uwajibikaji")}</h3>
            <Link to="/stories">
              {t("Stories and impact", "Simulizi na matokeo")}
            </Link>
            <Link to="/privacy">
              {t("Safeguarding and privacy", "Ulinzi na faragha")}
            </Link>
            <Link to="/about#values">{t("Our values", "Maadili yetu")}</Link>
          </div>
        </div>
      </div>
      <small>
        © {new Date().getFullYear()} Sauti Impact Limited ·{" "}
        <Link to="/privacy-policy">
          {t("Privacy Policy", "Sera ya Faragha")}
        </Link>{" "}
        ·{" "}
        <Link to="/terms-of-use">
          {t("Terms of Use", "Masharti ya Matumizi")}
        </Link>{" "}
        · <Link to="/privacy#access">{t("Accessibility", "Ufikivu")}</Link> ·{" "}
        <Link to="/privacy-policy#images">
          {t("About our illustrative images", "Kuhusu picha zetu za vielelezo")}
        </Link>
      </small>
    </footer>
  );
}
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <Site />
  </HashRouter>,
);
