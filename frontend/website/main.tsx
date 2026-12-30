import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, Link, Route, Routes, useLocation } from "react-router-dom";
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
  MapPin,
  LogOut,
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
import { Login, Portal, Register } from "./portal";
import "@fontsource-variable/outfit";
import "@fontsource-variable/dm-sans";
import "./style.css";

type Session = { token: string; profile: S["Profile"]; expires: string };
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
    [dark, contrast] = useSetting("sauti-contrast");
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
    window.scrollTo(0, 0);
    main.current?.focus({ preventScroll: true });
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
  const logout = () => {
    if (session)
      void api("/auth/logout", session.token, {}, "POST").catch(() => {});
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
      <Header
        {...{ toggle, large, resize, dark, contrast, logout }}
        logged={!!session}
      />
      <main tabIndex={-1} ref={main} id="main">
        <Routes>
          <Route path="/" element={<Home />} />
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
          <Route path="/events" element={<Events />} />
          <Route path="/events/:id" element={<Visit />} />
          <Route
            path="/login"
            element={<Login logged={!!session} login={set} />}
          />
          <Route path="/register" element={<Register />} />
          <Route
            path="/partner/*"
            element={
              <Portal
                session={session}
                save={(profile) => session && set({ ...session, profile })}
                logout={logout}
              />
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
      <Footer />
    </Language.Provider>
  );
}
type Controls = {
  toggle: () => void;
  large: boolean;
  resize: () => void;
  dark: boolean;
  contrast: () => void;
  logged: boolean;
  logout: () => void;
};
function Header({
  toggle,
  large,
  resize,
  dark,
  contrast,
  logged,
  logout,
}: Controls) {
  const t = useText(),
    loc = useLocation(),
    [open, show] = useState(""),
    [mobile, menu] = useState(false),
    [scroll, set] = useState(false);
  const ref = useRef<HTMLElement>(null),
    trigger = useRef<HTMLButtonElement>(null);
  const close = () => {
    show("");
    menu(false);
  };
  useEffect(close, [loc]);
  useEffect(() => {
    if (mobile)
      ref.current?.querySelector<HTMLButtonElement>("nav button")?.focus();
  }, [mobile]);
  useEffect(() => {
    const update = () => set(window.scrollY > 65),
      outside = (e: Event) => {
        if (!ref.current?.contains(e.target as Node)) close();
      };
    update();
    window.addEventListener("scroll", update, { passive: true });
    document.addEventListener("pointerdown", outside);
    return () => {
      window.removeEventListener("scroll", update);
      document.removeEventListener("pointerdown", outside);
    };
  }, []);
  const groups: [string, string, string[][]][] = [
    [
      "programs",
      t("Programs", "Programu"),
      [
        ["/programs", t("All programs", "Programu zote")],
        ...programs(t).map((x) => ["/programs/" + x.slug, x.title]),
      ],
    ],
    [
      "join",
      t("Get involved", "Shiriki"),
      [
        ["/schools", t("For schools", "Kwa shule")],
        ["/partners", t("For partners & NGOs", "Kwa washirika na mashirika")],
        ["/register", t("Register as a partner", "Jisajili kama mshirika")],
      ],
    ],
    [
      "about",
      t("About", "Kuhusu"),
      [
        ["/about", t("About Sauti", "Kuhusu Sauti")],
        ["/privacy", t("Safeguarding & privacy", "Ulinzi na faragha")],
        ["/contact", t("Contact us", "Wasiliana nasi")],
      ],
    ],
  ];
  const group = ([name, title, links]: (typeof groups)[number]) => (
    <div
      key={name}
      className="menu"
      onMouseEnter={() => {
        if (matchMedia("(hover:hover)").matches && !mobile) show(name);
      }}
      onMouseLeave={() => {
        if (!mobile) show("");
      }}
    >
      <button
        aria-expanded={open === name}
        onClick={(e) =>
          show(
            open === name &&
              (!e.detail || mobile || !matchMedia("(hover:hover)").matches)
              ? ""
              : name,
          )
        }
      >
        {title}
        <ChevronDown />
      </button>
      {open === name && (
        <div className={"drop " + name}>
          {links.map(([url, label]) => (
            <Link key={url} to={url}>
              {label}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
  return (
    <header
      ref={ref}
      className={
        (loc.pathname === "/" && !scroll && !mobile ? "clear " : "solid ") +
        (scroll ? "stuck" : "") +
        (loc.pathname === "/" ? " home" : "")
      }
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          if (open) {
            (
              ref.current?.querySelector(
                "button[aria-expanded=true]:not(.hamb)",
              ) as HTMLElement
            )?.focus();
            show("");
          } else {
            close();
            trigger.current?.focus();
          }
        }
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) close();
      }}
    >
      <div className="bar">
        <Link to="/" className="logo">
          <img src={logo} alt="Sauti Impact" />
        </Link>
        <nav
          aria-label={t("Main menu", "Menyu kuu")}
          className={mobile ? "shown" : ""}
        >
          {group(groups[0])}
          {group(groups[1])}
          <Link to="/events">{t("Events", "Matukio")}</Link>
          <Link to="/stories">{t("Impact", "Matokeo")}</Link>
          {group(groups[2])}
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
          <div className="menu">
            <button
              aria-label={t("Accessibility", "Ufikivu")}
              aria-expanded={open === "access"}
              onClick={() => show(open === "access" ? "" : "access")}
            >
              <Accessibility />
            </button>
            {open === "access" && (
              <div className="drop access">
                <button onClick={resize} aria-pressed={large}>
                  <Type />
                  {t("Large text", "Maandishi makubwa")}
                </button>
                <button onClick={contrast} aria-pressed={dark}>
                  <Contrast />
                  {t("High contrast", "Utofauti mkubwa")}
                </button>
              </div>
            )}
          </div>
          <CTA to={logged ? "/partner" : "/login"} icon={LogIn}>
            {logged ? t("My portal", "Akaunti") : t("Partner login", "Ingia")}
          </CTA>
          <button
            ref={trigger}
            className="hamb"
            aria-expanded={mobile}
            aria-label={t("Menu", "Menyu")}
            onClick={() => {
              show("");
              menu(!mobile);
            }}
          >
            {mobile ? <X /> : <Menu />}
          </button>
        </div>
      </div>
    </header>
  );
}
function Footer() {
  const t = useText();
  return (
    <footer>
      <div className="wrap">
        <div className="foot">
          <div>
            <Link className="logo" to="/">
              <img src={logo} alt="Sauti Impact" />
            </Link>
            <p>
              <MapPin />
              Dar es Salaam, Tanzania
            </p>
          </div>
          <div>
            <h3>{t("Our work", "Kazi yetu")}</h3>
            <Link to="/programs">{t("Programs", "Programu")}</Link>
            <Link to="/events">{t("Accessible visits", "Ziara jumuishi")}</Link>
            <Link to="/stories">
              {t("Stories & impact", "Simulizi na matokeo")}
            </Link>
          </div>
          <div>
            <h3>{t("Get involved", "Shiriki")}</h3>
            <Link to="/schools">{t("For schools", "Kwa shule")}</Link>
            <Link to="/partners">{t("For partners", "Kwa washirika")}</Link>
            <Link to="/register">{t("Register", "Jisajili")}</Link>
          </div>
          <div>
            <CTA to="/contact" icon={Mail}>
              {t("Contact us", "Wasiliana nasi")}
            </CTA>
            <Link to="/privacy">
              {t("Safeguarding & privacy", "Ulinzi na faragha")}
            </Link>
            <Link to="/about">{t("About Sauti", "Kuhusu Sauti")}</Link>
          </div>
        </div>
        <small>© {new Date().getFullYear()} Sauti Impact Limited</small>
      </div>
    </footer>
  );
}
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <Site />
  </HashRouter>,
);
