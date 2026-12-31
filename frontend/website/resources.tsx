import { useLocation } from "react-router-dom";
import { useRef, useState, type FormEvent, type ReactNode } from "react";
import { api, Load, errorText, useText, type S } from "./shared";
import { resourceLabels } from "./portal";

type Organization = S["Accessible"];
type OrgProps = { token: string; org: Organization };
const today = () =>
  new Intl.DateTimeFormat("sv-SE", { timeZone: "Africa/Dar_es_Salaam" }).format(
    new Date(),
  );

export function OrganizationPicker({
  orgs,
  children,
}: {
  orgs: Organization[];
  children: (org: Organization) => ReactNode;
}) {
  const t = useText(),
    requested = new URLSearchParams(useLocation().search).get("org"),
    [selected, select] = useState(requested || orgs[0]?.id);
  const org = orgs.find((o) => o.id === selected) || orgs[0];
  if (!org)
    return (
      <p>{t("No verified assignment.", "Huna jukumu lililothibitishwa.")}</p>
    );
  return (
    <>
      <label>
        {t("Organization", "Taasisi")}
        <select value={org.id} onChange={(e) => select(e.target.value)}>
          {orgs.map((o) => (
            <option key={o.id} value={o.id}>
              {o.name} · {o.district}
            </option>
          ))}
        </select>
      </label>
      <div key={org.id}>{children(org)}</div>
    </>
  );
}

// Keep an operation key across retries, with a new key for changed input.
export function Operation({
  label,
  run,
  children,
}: {
  label: string;
  run: (fields: FormData, key: string) => Promise<void>;
  children?: ReactNode;
}) {
  const t = useText(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState<unknown>();
  const key = useRef<{ body: string; id: string } | undefined>(undefined);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(undefined);
    try {
      const form = new FormData(e.currentTarget),
        body = JSON.stringify([...form.entries()]);
      if (key.current?.body !== body)
        key.current = { body, id: crypto.randomUUID() };
      await run(form, key.current.id);
      key.current = undefined;
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit}>
      <fieldset disabled={busy}>{children}</fieldset>
      {!!error && <p role="alert">{errorText(error, t)}</p>}
      <button type="submit" disabled={busy}>
        {busy ? t("Saving…", "Inahifadhi…") : label}
      </button>
    </form>
  );
}
function Units({ max = 1000000 }: { max?: number }) {
  const t = useText();
  return (
    <label>
      {t("Quantity", "Kiasi")}
      <input
        type="number"
        min="1"
        max={max}
        name="units"
        required
        defaultValue={max === 1 ? 1 : undefined}
      />
    </label>
  );
}
function SchoolData({ org, token }: OrgProps) {
  const t = useText(),
    [version, setVersion] = useState(0),
    [kind, setKind] = useState<S["Need"]["kind"]>("interpreters");
  const root = "/organizations/" + org.id,
    labels = resourceLabels(t),
    matron = org.role === "matron",
    head = org.role === "head";
  const updated = () => setVersion((v) => v + 1);
  const post = async (path: string, body?: unknown, key?: string) => {
    await api(root + path, token, body, "POST", key);
    updated();
  };
  const roles = {
    head: t("Head of school", "Mkuu wa shule"),
    teacher: t("Teacher", "Mwalimu"),
    matron: t("Matron", "Mlezi"),
    safeguarding: t("Safeguarding", "Ulinzi"),
    coordinator: t("Coordinator", "Mratibu"),
  };
  return (
    <div className="school-data">
      <p>
        {org.role && roles[org.role]} ·{" "}
        {org.mode === "boarding"
          ? t("Boarding", "Bweni")
          : org.mode === "day"
            ? t("Day school", "Kutwa")
            : t("Boarding and day", "Bweni na kutwa")}
      </p>
      {version > 0 && (
        <p role="status">
          {t("School records updated.", "Taarifa za shule zimesasishwa.")}
        </p>
      )}
      <div key={version}>
        <Load<S["Balance"]> token={token} path={root + "/inventory/balance"}>
          {(b) => (
            <p className="stock-line">
              {t("Pads in stock", "Pedi zilizopo")} <strong>{b.stock}</strong>
            </p>
          )}
        </Load>
        {matron && (
          <>
            <details>
              <summary>
                {t("Record stock movement", "Rekodi mabadiliko ya akiba")}
              </summary>
              <Operation
                label={t("Record movement", "Hifadhi taarifa")}
                run={(f, key) =>
                  post(
                    "/inventory/movements",
                    {
                      day: today(),
                      kind: f.get("kind"),
                      units: Number(f.get("units")),
                    },
                    key,
                  )
                }
              >
                <label>
                  {t("Type", "Aina")}
                  <select name="kind">
                    <option value="opening">
                      {t("Opening stock", "Akiba ya mwanzo")}
                    </option>
                    <option value="issue">
                      {t(
                        "Issued outside requests",
                        "Zilizotolewa nje ya maombi",
                      )}
                    </option>
                    <option value="loss">{t("Loss", "Zilizopotea")}</option>
                  </select>
                </label>
                <Units />
              </Operation>
            </details>
            <details>
              <summary>{t("Request resources", "Omba rasilimali")}</summary>
              <Load<S["PartnerSummary"][]>
                path={root + "/partners"}
                token={token}
              >
                {(partners) =>
                  partners.length ? (
                    <Operation
                      label={t("Send for approval", "Tuma kwa idhini")}
                      run={(f, key) =>
                        post(
                          "/needs",
                          {
                            kind,
                            units: Number(f.get("units")),
                            due: f.get("due"),
                            partners: f.getAll("partners"),
                            topic:
                              kind === "workshop"
                                ? "rights"
                                : kind === "pads" || kind.endsWith("kits")
                                  ? "supplies"
                                  : "access",
                            community_id: f.get("community") || null,
                          },
                          key,
                        )
                      }
                    >
                      <label>
                        {t("Resource", "Rasilimali")}
                        <select
                          value={kind}
                          onChange={(e) =>
                            setKind(e.target.value as S["Need"]["kind"])
                          }
                        >
                          {Object.entries(labels).map(([k, v]) => (
                            <option key={k} value={k}>
                              {v}
                            </option>
                          ))}
                        </select>
                      </label>
                      <Units
                        key={kind}
                        max={kind === "workshop" ? 1 : 1000000}
                      />
                      <label>
                        {t("Needed by", "Inahitajika kabla ya")}
                        <input name="due" type="date" min={today()} required />
                      </label>
                      <Load<S["CommunityInfo"] | null>
                        token={token}
                        path={root + "/community"}
                      >
                        {(community) =>
                          community && (
                            <label className="check">
                              <input
                                type="checkbox"
                                name="community"
                                value={community.id}
                              />
                              {t("Community outreach", "Msaada wa jamii")} ·{" "}
                              {community.name}
                            </label>
                          )
                        }
                      </Load>
                      <label>
                        {t(
                          "Invite partners (choose 1–10)",
                          "Alika washirika (chagua 1–10)",
                        )}
                        <select name="partners" multiple required>
                          {partners.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.name}
                            </option>
                          ))}
                        </select>
                      </label>
                    </Operation>
                  ) : (
                    <p>
                      {t(
                        "No verified partners in this district yet.",
                        "Hakuna washirika waliothibitishwa wilayani bado.",
                      )}
                    </p>
                  )
                }
              </Load>
            </details>
          </>
        )}
        <h3>{t("Requests and deliveries", "Maombi na makabidhiano")}</h3>
        <Load<S["Need"][]> path={root + "/needs"} token={token}>
          {(items) => (
            <Load<S["Pledge"][]> path={root + "/pledges"} token={token}>
              {(pledges) =>
                items.length ? (
                  items.map((n) => (
                    <article className="entry" key={n.id}>
                      <h4>{labels[n.kind]}</h4>
                      <p>
                        {n.cancelled
                          ? t("Cancelled", "Limefutwa")
                          : !n.approved
                            ? t("Awaiting approval", "Linasubiri idhini")
                            : t("Approved", "Limeidhinishwa")}{" "}
                        · {n.due}
                      </p>
                      <p>
                        {t("Requested", "Kiasi kilichoombwa")} {n.units} ·{" "}
                        {t("Still needed", "Bado zinahitajika")} {n.remaining}
                      </p>
                      {head &&
                        !n.cancelled &&
                        !n.approved &&
                        n.due >= today() && (
                          <Operation
                            label={t("Approve request", "Idhinisha ombi")}
                            run={() => post("/needs/" + n.id + "/approve")}
                          />
                        )}
                      {!n.cancelled &&
                        pledges
                          .filter((p) => p.need_id === n.id && !p.cancelled)
                          .map((p) => {
                            const pads = n.kind === "pads",
                              workshop = n.kind === "workshop";
                            return (
                              <div key={p.id} className="delivery">
                                <p>
                                  {t("Received", "Imepokelewa")} {p.received}/
                                  {p.units} · {t("Delivery", "Makabidhiano")}{" "}
                                  {p.eta}
                                </p>
                                {!workshop &&
                                  (pads ? matron : head) &&
                                  p.eta >= today() &&
                                  p.received < p.units && (
                                    <Operation
                                      label={t(
                                        "Confirm delivery",
                                        "Thibitisha kupokea",
                                      )}
                                      run={(f, key) =>
                                        post(
                                          "/pledges/" +
                                            p.id +
                                            (pads
                                              ? "/receipts"
                                              : "/resource-receipts"),
                                          {
                                            units: Number(f.get("units")),
                                            reference: key,
                                          },
                                          key,
                                        )
                                      }
                                    >
                                      <Units max={p.units - p.received} />
                                      <label className="check">
                                        <input type="checkbox" required />
                                        {t(
                                          "I verified this delivery.",
                                          "Nimehakiki makabidhiano haya.",
                                        )}
                                      </label>
                                    </Operation>
                                  )}
                                {workshop &&
                                  head &&
                                  p.cleared &&
                                  p.eta === today() &&
                                  !p.received && (
                                    <Operation
                                      label={t(
                                        "Confirm visit completed",
                                        "Thibitisha ziara imekamilika",
                                      )}
                                      run={() =>
                                        post("/visits/" + p.id + "/complete")
                                      }
                                    />
                                  )}
                                {workshop &&
                                  !p.cleared &&
                                  org.role === "safeguarding" && (
                                    <Operation
                                      label={t(
                                        "Approve visit safeguards",
                                        "Thibitisha ulinzi wa ziara",
                                      )}
                                      run={async () => {
                                        await api(
                                          root +
                                            "/visits/" +
                                            p.id +
                                            "/clearance",
                                          token,
                                          {
                                            visitors_verified: true,
                                            staff_supervision: true,
                                            accessible_materials: true,
                                            no_child_identifiers: true,
                                          },
                                          "PUT",
                                        );
                                        updated();
                                      }}
                                    >
                                      <label className="check">
                                        <input type="checkbox" required />
                                        {t(
                                          "Visitors verified, staff supervision and accessible materials arranged, and no child identifiers shared.",
                                          "Wageni wamehakikiwa, usimamizi na vifaa jumuishi vipo, na utambulisho wa mtoto haujatolewa.",
                                        )}
                                      </label>
                                    </Operation>
                                  )}
                              </div>
                            );
                          })}
                    </article>
                  ))
                ) : (
                  <p>
                    {t(
                      "No resource requests yet.",
                      "Hakuna maombi ya rasilimali bado.",
                    )}
                  </p>
                )
              }
            </Load>
          )}
        </Load>
      </div>
    </div>
  );
}
export function SchoolResources({
  schools,
  token,
}: {
  schools: Organization[];
  token: string;
}) {
  const t = useText();
  return (
    <>
      <h2>{t("School needs & stock", "Mahitaji na akiba ya shule")}</h2>
      <OrganizationPicker orgs={schools}>
        {(org) => <SchoolData org={org} token={token} />}
      </OrganizationPicker>
    </>
  );
}
export function CoordinatorResources({
  orgs,
  token,
}: {
  orgs: Organization[];
  token: string;
}) {
  const t = useText(),
    [version, refresh] = useState(0),
    labels = resourceLabels(t);
  return (
    <>
      <h2>{t("Needs & pledges", "Mahitaji na ahadi")}</h2>
      <OrganizationPicker orgs={orgs}>
        {(org) => {
          const path = "/organizations/" + org.id;
          return (
            <div key={version}>
              {version > 0 && (
                <p role="status">{t("Pledge saved.", "Ahadi imehifadhiwa.")}</p>
              )}
              <Load<S["Need"][]> path={path + "/opportunities"} token={token}>
                {(needs) =>
                  needs.length ? (
                    needs.map((n) => (
                      <article key={n.id} className="entry">
                        <h3>{labels[n.kind]}</h3>
                        <p>
                          {t("Remaining", "Zilizobaki")} {n.remaining} · {n.due}
                        </p>
                        {n.remaining > 0 && (
                          <Operation
                            label={t("Pledge support", "Ahidi msaada")}
                            run={async (f, key) => {
                              await api(
                                path + "/opportunities/" + n.id + "/pledges",
                                token,
                                {
                                  units: Number(f.get("units")),
                                  eta: f.get("eta"),
                                },
                                "POST",
                                key,
                              );
                              refresh((x) => x + 1);
                            }}
                          >
                            <Units max={n.remaining} />
                            <label>
                              {t("Delivery date", "Tarehe ya makabidhiano")}
                              <input
                                type="date"
                                name="eta"
                                min={today()}
                                max={n.due}
                                required
                              />
                            </label>
                          </Operation>
                        )}
                      </article>
                    ))
                  ) : (
                    <p>
                      {t(
                        "No open needs shared with you.",
                        "Hakuna mahitaji uliyoshirikishwa.",
                      )}
                    </p>
                  )
                }
              </Load>
              <h3>{t("Commitments", "Ahadi")}</h3>
              <Load<S["Pledge"][]> path={path + "/commitments"} token={token}>
                {(items) =>
                  items.length ? (
                    items.map((p) => (
                      <p key={p.id}>
                        {p.eta} · {t("Received", "Imepokelewa")} {p.received}/
                        {p.units}{" "}
                        {p.cancelled ? t("Cancelled", "Imefutwa") : ""}
                      </p>
                    ))
                  ) : (
                    <p>{t("No commitments yet.", "Hakuna ahadi bado.")}</p>
                  )
                }
              </Load>
            </div>
          );
        }}
      </OrganizationPicker>
    </>
  );
}
