import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Accessibility,
  BookOpen,
  CheckCircle,
  Copy,
  Droplet,
  Lock,
  Package,
  Volume2,
} from "lucide-react";
import { api, Load, errorText, useText, type S, type T } from "./shared";
import { OrganizationPicker, Operation } from "./resources";
import mark from "../public/brand/icon.svg";

type Kind = S["ActivityInfo"]["activity"];
export const pollLabels = (t: T) => ({
  water: t("Clean water", "Maji safi"),
  supplies: t("School supplies", "Vifaa vya shule"),
  access: t("Accessibility", "Ufikivu"),
  privacy: t("Privacy", "Faragha"),
  learning: t("Learning", "Kujifunza"),
});
const icons = {
  water: Droplet,
  supplies: Package,
  access: Accessibility,
  privacy: Lock,
  learning: BookOpen,
};
export function ShareLinks({
  schools,
  token,
}: {
  schools: S["Accessible"][];
  token: string;
}) {
  const t = useText();
  return (
    <>
      <h2>{t("Participation links", "Viungo vya ushiriki")}</h2>
      <p>
        {t(
          "Give a link privately to one learner aged 10–19. Each link allows one response within 15 minutes. Creating a replacement for the same activity cancels the previous link.",
          "Mpe mwanafunzi mmoja wa miaka 10–19 kiungo kwa faragha. Kinafaa kwa jibu moja ndani ya dakika 15. Kiungo kipya cha shughuli hiyo hufuta cha awali.",
        )}
      </p>
      <OrganizationPicker orgs={schools}>
        {(org) => <Issue token={token} school={org.id} />}
      </OrganizationPicker>
    </>
  );
}
function Issue({ token, school }: { token: string; school: string }) {
  const t = useText(),
    [kind, choose] = useState<Kind>("feedback"),
    [grant, save] = useState<S["Grant"]>(),
    [copied, set] = useState(false);
  const base = "/organizations/" + school;
  const url = grant
    ? location.href.split("#")[0] + "#/participate/" + grant.token
    : "";
  if (grant)
    return (
      <section className="link-output">
        <h3>{t("Private link ready", "Kiungo kiko tayari")}</h3>
        <p>
          {t("Expires at ", "Mwisho saa ")}
          {new Date(grant.expires).toLocaleTimeString(t("en-GB", "sw-TZ"), {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </p>
        <label>
          {t("Copy and share privately", "Nakili na tuma kwa faragha")}
          <input readOnly value={url} onFocus={(e) => e.target.select()} />
        </label>
        <div className="actions">
          <button
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(url);
                set(true);
              } catch {
                document
                  .querySelector<HTMLInputElement>(".link-output input")
                  ?.select();
              }
            }}
          >
            <Copy />
            {copied
              ? t("Copied", "Imenakiliwa")
              : t("Copy link", "Nakili kiungo")}
          </button>
          <p>
            {t(
              "Sign out before sharing a device.",
              "Toka kwenye akaunti kabla ya kumpa mwingine kifaa.",
            )}
          </p>
          <button
            onClick={() => {
              save(undefined);
              set(false);
            }}
          >
            {t("Done", "Maliza")}
          </button>
        </div>
      </section>
    );
  return (
    <Load<S["Learner"][]>
      path={"/schools/" + school + "/learners"}
      token={token}
    >
      {(rows) => {
        const learners = rows.filter(
          (x) =>
            x.active &&
            x.age_band !== "6-9" &&
            x.consent_basis === "school" &&
            x.consent_until >=
              new Intl.DateTimeFormat("sv-SE", {
                timeZone: "Africa/Dar_es_Salaam",
              }).format(new Date()),
        );
        return (
          <>
            <p>
              <Link to="/school/learners">
                {t("Record or withdraw consent", "Hifadhi au ondoa ridhaa")}
              </Link>
            </p>
            {!learners.length ? (
              <p>
                {t(
                  "No eligible learners with current school consent.",
                  "Hakuna mwanafunzi mwenye ridhaa halali ya shule.",
                )}
              </p>
            ) : (
              <Operation
                label={t("Create private link", "Tengeneza kiungo")}
                run={async (f) => {
                  save(
                    await api<S["Grant"]>(
                      base + "/participation-links",
                      token,
                      {
                        learner_id: f.get("learner"),
                        activity: kind,
                        poll_id: kind === "vote" ? f.get("poll") : null,
                      },
                    ),
                  );
                }}
              >
                <label>
                  {t("Learner code", "Msimbo wa mwanafunzi")}
                  <select required name="learner">
                    <option value="">
                      {t("Choose a learner", "Chagua mwanafunzi")}
                    </option>
                    {learners.map((l) => (
                      <option key={l.id} value={l.id}>
                        {l.code} · {l.age_band}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t("Activity", "Shughuli")}
                  <select
                    value={kind}
                    onChange={(e) => choose(e.target.value as Kind)}
                  >
                    <option value="feedback">
                      {t("Feedback form", "Fomu ya maoni")}
                    </option>
                    <option value="vote">
                      {t(
                        "Vote in an approved poll",
                        "Piga kura iliyoidhinishwa",
                      )}
                    </option>
                    <option value="pads">
                      {t("Private pad request", "Ombi la pedi kwa faragha")}
                    </option>
                  </select>
                </label>
                {kind === "vote" && (
                  <label>
                    {t("Approved poll", "Kura iliyoidhinishwa")}
                    <Load<S["Poll"][]>
                      token={token}
                      path={base + "/participation-polls"}
                    >
                      {(polls) => (
                        <select required name="poll">
                          <option value="">
                            {polls.length
                              ? t("Choose a poll", "Chagua kura")
                              : t("No open polls", "Hakuna kura wazi")}
                          </option>
                          {polls.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.options
                                .map((x) => pollLabels(t)[x])
                                .join(" / ")}{" "}
                              · {p.closes} · {p.id.slice(0, 6)}
                            </option>
                          ))}
                        </select>
                      )}
                    </Load>
                  </label>
                )}
                <label className="check">
                  <input type="checkbox" required />
                  {t(
                    "I checked consent and the learner wants to participate.",
                    "Nimehakiki ridhaa na mwanafunzi anataka kushiriki.",
                  )}
                </label>
              </Operation>
            )}
          </>
        );
      }}
    </Load>
  );
}
export function Activity({ toggle }: { toggle: () => void }) {
  const { code } = useParams();
  return <Response key={code} token={code || ""} toggle={toggle} />;
}
function Response({ token, toggle }: { token: string; toggle: () => void }) {
  const t = useText(),
    [data, set] = useState<S["ActivityInfo"]>(),
    [failed, fail] = useState(false),
    [busy, wait] = useState(false),
    [done, finish] = useState(false),
    [err, error] = useState<unknown>();
  useEffect(() => {
    let live = true;
    api<S["ActivityInfo"]>("/participation/inspect", "", { token })
      .then((x) => {
        if (live) set(x);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, [token]);
  const pads = data?.activity === "pads",
    vote = data?.activity === "vote";
  const title = pads
    ? t("How many pads do you need?", "Unahitaji pedi ngapi?")
    : vote
      ? t("Which should our school work on first?", "Shule yetu ianze na nini?")
      : t("What could your school improve?", "Shule yako iboreshe nini?");
  const note = pads
    ? t(
        "The school focal teacher sees your learner code and request.",
        "Mwalimu mlezi ataona msimbo wako na ombi lako.",
      )
    : t(
        "Choose one. Your name will not appear with your answer.",
        "Chagua moja. Jina lako halitaonekana pamoja na jibu lako.",
      );
  return (
    <div className="participate">
      <div>
        <div className="heading">
          <img src={mark} alt="Sauti" width="48" />
          <button onClick={toggle}>{t("Kiswahili", "English")}</button>
        </div>
        {failed ? (
          <p role="alert">
            {t(
              "This link is unavailable or has expired. Ask your matron for help.",
              "Kiungo hakitumiki au muda wake umepita. Omba msaada kwa mlezi.",
            )}
          </p>
        ) : done ? (
          <p role="status">
            <CheckCircle />{" "}
            {t(
              "Thank you. Your response is saved. You can close this page.",
              "Asante. Jibu limehifadhiwa. Unaweza kufunga ukurasa huu.",
            )}
          </p>
        ) : !data ? (
          <p role="status">{t("Loading…", "Inapakia…")}</p>
        ) : (
          <>
            <h1>{title}</h1>
            <p>{note}</p>
            {"speechSynthesis" in window && (
              <button
                onClick={() => {
                  const speech = new SpeechSynthesisUtterance(
                    [
                      title,
                      note,
                      ...data.options.map((x) => pollLabels(t)[x]),
                    ].join(". "),
                  );
                  speech.lang = t("en-GB", "sw-TZ");
                  speechSynthesis.cancel();
                  speechSynthesis.speak(speech);
                }}
              >
                <Volume2 />
                {t("Read aloud", "Soma kwa sauti")}
              </button>
            )}
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (busy) return;
                const f = new FormData(e.currentTarget);
                wait(true);
                error(undefined);
                try {
                  await api("/participation/submit", "", {
                    token,
                    ...(pads
                      ? { units: Number(f.get("units")) }
                      : { category: f.get("category") }),
                  });
                  finish(true);
                } catch (e) {
                  error(e);
                } finally {
                  wait(false);
                }
              }}
            >
              <fieldset disabled={busy}>
                {pads ? (
                  <label>
                    {t("Quantity", "Idadi")}
                    <input
                      type="number"
                      name="units"
                      min="1"
                      max="30"
                      required
                    />
                  </label>
                ) : (
                  data.options.map((k) => {
                    const Icon = icons[k];
                    return (
                      <label key={k}>
                        <input
                          name="category"
                          required
                          type="radio"
                          value={k}
                        />
                        <Icon />
                        {pollLabels(t)[k]}
                      </label>
                    );
                  })
                )}
              </fieldset>
              {!!err && <p role="alert">{errorText(err, t)}</p>}
              <button className="btn" type="submit" disabled={busy}>
                {busy
                  ? t("Sending…", "Inatuma…")
                  : vote
                    ? t("Vote", "Piga kura")
                    : t("Send", "Tuma")}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
