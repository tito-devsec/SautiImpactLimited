import { Link } from "react-router-dom";
import { GraduationCap, Handshake, School } from "lucide-react";
import { api, Failure, useText, type S } from "./shared";

type Token = { token: string; expires: string };
export type PartnerSession = Token & { kind: "partner"; profile: S["Profile"] };
export type MemberSession = Token & {
  kind: "school" | "student" | "guardian" | "coordinator";
  organizations: S["Accessible"][];
};
export type Session = PartnerSession | MemberSession;
export const rolePath = (s: Session) => "/" + s.kind;
export const isPersonal = (s: Session) =>
  s.kind === "student" || s.kind === "guardian";

export async function signIn(
  fields: Record<string, string>,
  personal: boolean,
): Promise<Session> {
  const auth = await api<S["Token"]>(
    personal ? "/portal/login" : "/auth/login",
    "",
    fields,
  );
  const token = auth.access_token,
    expires = auth.expires_at;
  try {
    if (personal) {
      const learner = await api<S["PortalPrincipal"]>("/portal/me", token);
      return { token, expires, kind: learner.role, organizations: [] };
    }
    // The form choice changes instructions only. The server determines privileges.
    try {
      const profile = await api<S["Profile"]>("/partner/profile", token);
      return { token, expires, kind: "partner", profile };
    } catch (err) {
      if (!(err instanceof Failure && err.message === "partner_required"))
        throw err;
    }
    const [orgs, context] = await Promise.all([
      api<S["Accessible"][]>("/organizations", token),
      api<S["Context"]>("/events/context", token),
    ]);
    const organizations = orgs.filter((o) => o.verified && o.role);
    if (
      context.role !== "staff" ||
      (!organizations.length && !context.schools.some((s) => s.can_welfare))
    )
      throw new Failure("assignment_required");
    const school =
      organizations.some((o) => o.kind === "school") ||
      context.schools.some((s) => s.can_welfare);
    return {
      token,
      expires,
      kind: school ? "school" : "coordinator",
      organizations,
    };
  } catch (err) {
    await api(personal ? "/portal/logout" : "/auth/logout", token, {}).catch(
      () => {},
    );
    throw err;
  }
}

export function AccountLinks({
  selected,
  register = false,
}: {
  selected: string;
  register?: boolean;
}) {
  const t = useText();
  return (
    <nav
      className="account-links"
      aria-label={t("Account type", "Aina ya akaunti")}
    >
      {(
        [
          [
            "partner",
            Handshake,
            t("Partner or stakeholder", "Mshirika au mdau"),
          ],
          ["school", School, t("School staff", "Wafanyakazi wa shule")],
          [
            "student",
            GraduationCap,
            t("Student or guardian", "Mwanafunzi au mlezi"),
          ],
        ] as const
      ).map(([key, Icon, name]) => (
        <Link
          key={key}
          aria-current={selected === key ? "page" : undefined}
          to={
            register && key !== "student"
              ? "/register?as=" + key
              : "/login?as=" + key
          }
        >
          <Icon aria-hidden="true" />
          {name}
        </Link>
      ))}
    </nav>
  );
}
