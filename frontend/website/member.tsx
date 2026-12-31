import { StaffHome } from "./staff-home";
import { Inbox } from "./inbox";
import { ShareLinks } from "./participation";
import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import {
  Bell,
  BookOpen,
  CalendarDays,
  CalendarCheck,
  ClipboardList,
  GraduationCap,
  HandHeart,
  Home,
  Megaphone,
  Package,
  Plus,
  ShieldCheck,
  Users,
  MessageCircle,
} from "lucide-react";
import { Dashboard } from "../src/events";
import { type MemberSession, rolePath, isPersonal } from "./accounts";
import { Overview, DashboardFrame, type Destination } from "./dashboard";
import { Load, useText, type S } from "./shared";
import { SchoolResources, CoordinatorResources } from "./resources";
import { Suggestions } from "./suggestions";

type Props = { session: MemberSession; logout: () => void; lang: "en" | "sw" };
export default function MemberDashboard(props: Props) {
  return (
    <Load<S["Context"]> path="/events/context" token={props.session.token}>
      {(ctx) => <Member {...props} ctx={ctx} />}
    </Load>
  );
}
function Member({ session, logout, lang, ctx }: Props & { ctx: S["Context"] }) {
  const t = useText(),
    root = rolePath(session),
    requested = new URLSearchParams(useLocation().search).get("org"),
    { token, organizations } = session;
  const student = ctx.role === "student",
    guardian = ctx.role === "guardian";
  const focal = ctx.schools.some((s) => s.can_approve),
    welfare = ctx.schools.some((s) => s.can_welfare);
  const schools = organizations.filter((o) => o.kind === "school");
  const coordinators = organizations.filter((o) => o.role === "coordinator");
  const educators = schools.filter(
    (o) => o.role === "teacher" || o.role === "head",
  );
  const title = student
    ? t("My dashboard", "Akaunti yangu")
    : guardian
      ? t("Guardian dashboard", "Akaunti ya mlezi")
      : session.kind === "coordinator"
        ? t("Partner coordination", "Uratibu wa ushirikiano")
        : schools.length
          ? t("School dashboard", "Akaunti ya shule")
          : t("Welfare dashboard", "Akaunti ya ustawi wa jamii");
  const links: Destination[] = [
    { path: "", label: t("Overview", "Muhtasari"), icon: Home },
  ];
  const add = (path: string, label: string, icon: Destination["icon"]) =>
    links.push({ path, label, icon });
  const assignedMatrons = schools.filter((o) => o.role === "matron");
  const matrons = schools.filter(
    (o) =>
      o.role === "matron" &&
      ctx.schools.some((c) => c.id === o.id && c.can_approve),
  );
  if (matrons.length)
    add("links", t("Participation links", "Viungo vya ushiriki"), HandHeart);
  if (schools.length)
    add("resources", t("School needs & stock", "Mahitaji na akiba"), Package);
  if (coordinators.length)
    add(
      "coordination",
      t("Needs & pledges", "Mahitaji na ahadi"),
      ClipboardList,
    );
  if (focal)
    add("learners", t("Learner consent", "Ridhaa za wanafunzi"), GraduationCap);
  if (focal || student || guardian)
    add("learning", t("Haki Yangu · Learn", "Haki Yangu · Jifunze"), BookOpen);
  if (student || educators.length)
    add("voice", t("Sauti Yangu · Vote", "Sauti Yangu · Kura"), Megaphone);
  if (
    student ||
    educators.length ||
    schools.some((o) => o.role === "safeguarding")
  )
    add("suggestions", t("Suggestions", "Mapendekezo"), MessageCircle);
  if (student || focal)
    add("menstrual", t("Pad support", "Msaada wa pedi"), HandHeart);
  if (student || focal || welfare)
    add("safety", t("Safety & support", "Usalama na msaada"), ShieldCheck);
  if (focal || guardian)
    add("early", t("Early years", "Miaka ya awali"), Users);
  if (student || focal || ctx.schools.some((s) => s.can_create))
    add("events", t("Accessible events", "Matukio jumuishi"), CalendarDays);
  if (ctx.schools.some((s) => s.can_create))
    add("create", t("Create event", "Ongeza tukio"), Plus);
  if (student) add("my", t("My events", "Matukio yangu"), CalendarCheck);
  add("notices", t("Notifications", "Taarifa"), Bell);
  const subtitle = student
    ? t("School-issued account", "Akaunti iliyotolewa na shule")
    : guardian
      ? t("Early years · Ages 6–9", "Miaka ya awali · Miaka 6–9")
      : [
          ...new Set([
            ...organizations.map((o) => o.name),
            ...ctx.schools.filter((s) => s.can_welfare).map((s) => s.name),
          ]),
        ].join(" · ");
  return (
    <DashboardFrame
      token={token}
      {...{ root, links, subtitle, logout }}
      title={
        assignedMatrons.length ? t("School matron", "Mlezi wa shule") : title
      }
    >
      <Routes>
        <Route
          index
          element={
            assignedMatrons.length || session.kind === "coordinator" ? (
              <StaffHome
                token={token}
                root={root}
                orgs={assignedMatrons.length ? assignedMatrons : coordinators}
                focalMatrons={matrons}
                links={links}
              />
            ) : (
              <Overview
                token={token}
                root={root}
                title={subtitle || title}
                description={title}
                links={links}
                name={
                  guardian
                    ? t("Guardian", "Mzazi")
                    : schools.length
                      ? schools[0].name
                      : t("Welfare officer", "Afisa ustawi")
                }
                org={schools[0] || coordinators[0]}
              />
            )
          }
        />
        {links.slice(1).map(({ path }) => (
          <Route
            key={path}
            path={path}
            element={
              path === "notices" ? (
                <Inbox />
              ) : path === "links" ? (
                <ShareLinks schools={matrons} token={token} />
              ) : path === "resources" ? (
                <SchoolResources schools={schools} token={token} />
              ) : path === "coordination" ? (
                <CoordinatorResources orgs={coordinators} token={token} />
              ) : path === "suggestions" ? (
                <Suggestions
                  schools={schools}
                  token={token}
                  student={student}
                />
              ) : (
                <Dashboard
                  key={path + (requested || "")}
                  preferredOrg={requested}
                  initial={path}
                  mode={isPersonal(session) ? "portal" : "staff"}
                  token={token}
                  t={t}
                  lang={lang}
                  onLogout={logout}
                />
              )
            }
          />
        ))}
        <Route path="*" element={<Navigate replace to={root} />} />
      </Routes>
    </DashboardFrame>
  );
}
