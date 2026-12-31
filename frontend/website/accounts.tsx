import { api, type S } from "./shared";
export const guardianName = (name: string) =>
  /^p-[a-f0-9]{24}$/.test(name.trim());
type Token = { token: string; expires: string };
export type PartnerSession = Token & { kind: "partner"; profile: S["Profile"] };
export type MemberSession = Token & {
  kind: "school" | "guardian" | "coordinator";
  organizations: S["Accessible"][];
};
export type Session = PartnerSession | MemberSession;
export const rolePath = (s: Session) => "/" + s.kind;
export const isPersonal = (s: Session) => s.kind === "guardian";

export async function signIn(fields: Record<string, string>): Promise<Session> {
  const auth = await api<S["WorkspaceToken"]>(
    "/auth/workspace-login",
    "",
    fields,
  );
  return openWorkspace(auth);
}
export async function openWorkspace(
  auth: S["WorkspaceToken"],
): Promise<Session> {
  const { access_token: token, expires_at: expires, workspace: kind } = auth;
  try {
    if (kind === "partner")
      return {
        token,
        expires,
        kind,
        profile: await api<S["Profile"]>("/partner/profile", token),
      };
    const organizations =
      kind === "guardian"
        ? []
        : (await api<S["Accessible"][]>("/organizations", token)).filter(
            (o) => o.verified && o.role,
          );
    return { token, expires, kind, organizations };
  } catch (error) {
    await api(
      kind === "guardian" ? "/portal/logout" : "/auth/logout",
      token,
      {},
    ).catch(() => {});
    throw error;
  }
}
