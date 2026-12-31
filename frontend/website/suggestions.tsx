import { useState } from "react";
import { api, Load, useText, type S } from "./shared";
import { Operation, OrganizationPicker } from "./resources";

export function Suggestions({
  schools,
  token,
  student,
}: {
  schools: S["Accessible"][];
  token: string;
  student: boolean;
}) {
  const t = useText(),
    [receipt, setReceipt] = useState(""),
    [result, setResult] = useState<S["Status"]>(),
    [version, refresh] = useState(0);
  const categories: Record<string, string> = {
    water: t("Water", "Maji"),
    supplies: t("Supplies", "Vifaa"),
    privacy: t("Privacy", "Faragha"),
    access: t("Accessibility", "Ufikivu"),
    learning: t("Learning", "Kujifunza"),
  };
  const stages = {
    received: t("Received", "Imepokelewa"),
    reviewed: t("Reviewed", "Imehakikiwa"),
    planned: t("Planned", "Imepangwa"),
    resolved: t("Resolved", "Imetatuliwa"),
    reopened: t("Reopened", "Imefunguliwa tena"),
  };
  const actions = {
    pending: t("Pending", "Inasubiri"),
    access_check: t("Accessibility check", "Ukaguzi wa ufikivu"),
    replenish: t("Restock", "Ongeza akiba"),
    repair: t("Repair", "Matengenezo"),
    lesson: t("Lesson", "Somo"),
    privacy_review: t("Privacy review", "Ukaguzi wa faragha"),
  };
  const options = (values: Record<string, string>) =>
    Object.entries(values).map(([key, name]) => (
      <option value={key} key={key}>
        {name}
      </option>
    ));
  if (student)
    return (
      <>
        <h2>{t("Anonymous suggestions", "Mapendekezo bila jina")}</h2>
        <p>
          {t(
            "Ask your teacher for a single-use code. Choose one school priority. For a safety concern, use Safety & support.",
            "Omba msimbo wa matumizi moja kwa mwalimu. Chagua kipaumbele cha shule. Kwa suala la usalama, tumia Usalama na msaada.",
          )}
        </p>
        {receipt ? (
          <div className="notice" role="status">
            {t(
              "Save this private receipt to check progress.",
              "Hifadhi stakabadhi hii ya siri kufuatilia hatua.",
            )}
            <code>{receipt}</code>
            <button onClick={() => setReceipt("")}>
              {t("Hide receipt", "Ficha stakabadhi")}
            </button>
          </div>
        ) : (
          <Operation
            label={t("Send suggestion", "Tuma pendekezo")}
            run={async (f) => {
              const sent = await api<S["AccessCode"]>("/voice", "", {
                token: f.get("token"),
                category: f.get("category"),
              });
              setReceipt(sent.token);
            }}
          >
            <label>
              {t("Single-use code", "Msimbo wa matumizi moja")}
              <input
                name="token"
                autoComplete="off"
                required
                minLength={42}
                maxLength={64}
              />
            </label>
            <label>
              {t("Priority", "Kipaumbele")}
              <select required name="category" defaultValue="">
                <option disabled value="">
                  {t("Choose", "Chagua")}
                </option>
                {options(categories)}
              </select>
            </label>
          </Operation>
        )}
        <h3>{t("Check progress", "Fuatilia hatua")}</h3>
        <Operation
          label={t("Check receipt", "Kagua stakabadhi")}
          run={async (f) => {
            setResult(undefined);
            setResult(
              await api<S["Status"]>("/voice/status", "", {
                token: f.get("token"),
              }),
            );
          }}
        >
          <label>
            {t("Receipt", "Stakabadhi")}
            <input
              name="token"
              autoComplete="off"
              required
              minLength={42}
              maxLength={64}
              onChange={() => setResult(undefined)}
            />
          </label>
        </Operation>
        {result && (
          <p role="status">
            {stages[result.stage]} · {actions[result.action]}
          </p>
        )}
      </>
    );
  return (
    <>
      <h2>{t("School suggestions", "Mapendekezo ya shule")}</h2>
      <OrganizationPicker
        orgs={schools.filter(
          (o) =>
            o.role === "teacher" ||
            o.role === "head" ||
            o.role === "safeguarding",
        )}
      >
        {(org) => {
          const root = "/organizations/" + org.id;
          return (
            <>
              {(org.role === "teacher" || org.role === "head") && (
                <IssueCode token={token} root={root} />
              )}
              {(org.role === "head" || org.role === "safeguarding") && (
                <Load<S["Item"][]>
                  key={version}
                  path={root + "/voice"}
                  token={token}
                >
                  {(items) =>
                    items.length ? (
                      items.map((item) => (
                        <article className="entry" key={item.id}>
                          <h3>
                            {categories[item.category]} · {item.week}
                          </h3>
                          <Operation
                            label={t("Update status", "Sasisha hali")}
                            run={async (f) => {
                              await api(
                                root + "/voice/" + item.id,
                                token,
                                {
                                  stage: f.get("stage"),
                                  action: f.get("action"),
                                },
                                "PUT",
                              );
                              refresh((v) => v + 1);
                            }}
                          >
                            <label>
                              {t("Status", "Hali")}
                              <select name="stage" defaultValue={item.stage}>
                                {options(stages)}
                              </select>
                            </label>
                            <label>
                              {t("Action", "Hatua")}
                              <select name="action" defaultValue={item.action}>
                                {options(actions)}
                              </select>
                            </label>
                          </Operation>
                        </article>
                      ))
                    ) : (
                      <p>
                        {t("No suggestions yet.", "Hakuna mapendekezo bado.")}
                      </p>
                    )
                  }
                </Load>
              )}
            </>
          );
        }}
      </OrganizationPicker>
    </>
  );
}
function IssueCode({ token, root }: { token: string; root: string }) {
  const t = useText(),
    [code, setCode] = useState("");
  return code ? (
    <div role="status">
      <p>
        {t(
          "Give this code privately to one student. It expires in 15 minutes.",
          "Mkabidhi mwanafunzi mmoja msimbo huu kwa faragha. Muda wake ni dakika 15.",
        )}
      </p>
      <code>{code}</code>
      <button onClick={() => setCode("")}>
        {t("Hide code", "Ficha msimbo")}
      </button>
    </div>
  ) : (
    <Operation
      label={t("Issue single-use code", "Toa msimbo wa matumizi moja")}
      run={async () => {
        setCode(
          (await api<S["AccessCode"]>(root + "/passes", token, {})).token,
        );
      }}
    />
  );
}
