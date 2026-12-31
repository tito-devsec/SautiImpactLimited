/// <reference types="vite/client" />
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { Link } from "react-router-dom";
import { RefreshCw, type LucideIcon } from "lucide-react";
import type { components } from "../src/api";
export type S = components["schemas"];
export type T = (en: string, sw: string) => string;
export const Language = createContext<T>((en) => en);
export const useText = () => useContext(Language);
export const preview = import.meta.env.MODE === "preview";
export class Failure extends Error {}
export async function api<T>(
  path: string,
  token = "",
  body?: unknown,
  method = body ? "POST" : "GET",
  idempotencyKey?: string,
): Promise<T> {
  if (preview) throw new Failure("preview");
  const ctrl = new AbortController(),
    timer = setTimeout(() => ctrl.abort(), 18000);
  try {
    const res = await fetch("/api/v1" + path, {
      method,
      signal: ctrl.signal,
      cache: "no-store",
      headers: {
        ...(token ? { Authorization: "Bearer " + token } : {}),
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...(idempotencyKey ? { "Idempotency-Key": idempotencyKey } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 401 && token)
      window.dispatchEvent(new Event("sauti-session-expired"));
    const data = await res.json().catch(() => undefined);
    if (!res.ok || data === undefined)
      throw new Failure(data?.code || "unavailable");
    return data;
  } finally {
    clearTimeout(timer);
  }
}
export function errorText(e: unknown, t: T) {
  const code = e instanceof Failure ? e.message : "";
  if (code === "google_unavailable")
    return t(
      "Google sign-in is unavailable. Choose another method.",
      "Kuingia kwa Google hakupatikani. Chagua njia nyingine.",
    );
  if (code === "delivery_unavailable" || code === "identity_unavailable")
    return t(
      "Verification is unavailable. Use another method or try later.",
      "Uthibitishaji haupatikani. Tumia njia nyingine au jaribu baadaye.",
    );
  if (code === "poll_unavailable")
    return t(
      "This poll is closed or a vote has already been issued.",
      "Kura imefungwa au mwanafunzi tayari amepata nafasi ya kupiga kura.",
    );
  if (code === "open_pad_request")
    return t("A pad request is already open.", "Tayari kuna ombi la pedi.");
  if (code === "preview")
    return t(
      "Private preview. Live services are disconnected.",
      "Onyesho la faragha. Huduma za moja kwa moja hazijaunganishwa.",
    );
  if (code === "invalid_pass" || code === "receipt_unknown")
    return t(
      "This code is invalid, expired or already used.",
      "Msimbo si sahihi, umeisha muda au umetumika.",
    );
  if (code === "open_request")
    return t(
      "There is already an open request for this resource.",
      "Tayari kuna ombi la rasilimali hii.",
    );
  if (code === "insufficient_stock")
    return t("There is insufficient stock.", "Akiba haitoshi.");
  if (code === "opening_already_recorded")
    return t(
      "Opening stock has already been recorded.",
      "Akiba ya mwanzo tayari ilirekodiwa.",
    );
  if (code === "action_required")
    return t("Select a completed action.", "Chagua hatua iliyokamilika.");
  if (code === "retry_later")
    return t(
      "Too many attempts. Please wait before trying again.",
      "Umejaribu mara nyingi. Subiri kisha ujaribu tena.",
    );
  if (code === "invalid_input")
    return t(
      "Check the information you entered.",
      "Hakiki taarifa ulizoandika.",
    );
  if (code === "assignment_required" || code === "school_not_verified")
    return t(
      "School or organization access has not been verified. Contact Sauti.",
      "Ruhusa ya shule au taasisi haijathibitishwa. Wasiliana na Sauti.",
    );
  if (code === "partner_required")
    return t(
      "A verified partner account is required.",
      "Unahitaji akaunti ya mshirika iliyothibitishwa.",
    );
  if (code === "invalid_credentials")
    return t(
      "Check your username, password and verification code.",
      "Hakiki jina la mtumiaji, nenosiri na msimbo.",
    );
  if (code === "invite_unavailable" || code === "setup_already_started")
    return t(
      "This invitation is unavailable. Contact Sauti for a new invitation.",
      "Mwaliko hautumiki. Wasiliana na Sauti upate mwingine.",
    );
  if (code === "overallocated" || code === "invalid_eta")
    return t(
      "The amount or date is no longer available. Refresh the page and check the current need.",
      "Kiasi au tarehe haipatikani. Sasisha ukurasa na kagua hitaji la sasa.",
    );
  if (code === "partner_organization_required")
    return t(
      "Sauti must verify your institutional access before you can pledge.",
      "Sauti lazima ithibitishe ufikiaji wa taasisi kabla ya kuahidi msaada.",
    );
  if (code === "visit_unavailable")
    return t(
      "This event is no longer available.",
      "Tukio hili halipatikani tena.",
    );
  return t(
    "Could not reach this service. Please try again.",
    "Huduma haipatikani. Tafadhali jaribu tena.",
  );
}
export function Load<A>({
  path,
  token = "",
  children,
}: {
  path: string;
  token?: string;
  children: (data: A) => ReactNode;
}) {
  const t = useText(),
    [tryNo, retry] = useState(0),
    [result, set] = useState<{ data?: A; error?: unknown }>({});
  useEffect(() => {
    let live = true;
    set({});
    api<A>(path, token)
      .then((data) => {
        if (live) set({ data });
      })
      .catch((error) => {
        if (live) set({ error });
      });
    return () => {
      live = false;
    };
  }, [path, token, tryNo]);
  if (result.error)
    return (
      <div role="status" className="notice">
        {errorText(result.error, t)}{" "}
        {!preview && (
          <button className="plain" onClick={() => retry(tryNo + 1)}>
            <RefreshCw />
            {t("Retry", "Jaribu tena")}
          </button>
        )}
      </div>
    );
  return result.data === undefined ? (
    <p role="status">{t("Loading…", "Inapakia…")}</p>
  ) : (
    <>{children(result.data)}</>
  );
}
export function CTA({
  to,
  icon: Icon,
  children,
  alt = false,
}: {
  to: string;
  icon: LucideIcon;
  children: ReactNode;
  alt?: boolean;
}) {
  return (
    <Link className={"btn " + (alt ? "alt" : "")} to={to}>
      <Icon />
      {children}
    </Link>
  );
}
export function Intro({ title, copy }: { title: string; copy: string }) {
  return (
    <div className="intro">
      <div className="wrap">
        <h1>{title}</h1>
        <p>{copy}</p>
      </div>
    </div>
  );
}
export function Block({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="wrap section">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
