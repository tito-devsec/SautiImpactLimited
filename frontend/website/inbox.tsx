import { createContext, useContext, useEffect, useState, useRef } from "react";
import {
  Bell,
  CalendarDays,
  CheckCheck,
  ChevronDown,
  MessageCircle,
  School,
  Search,
  Settings,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { api, errorText, useText, type S, type T } from "./shared";
import { Pager } from "./pages";

type Category = "updates" | "reminders" | "alerts";
type Item = {
  id: string;
  title: string;
  body: string;
  when: string;
  read: boolean;
  category: Category;
  icon: typeof Bell;
};
const zone = "Africa/Dar_es_Salaam";
function describe(n: S["RequestNotice"] | S["EventNotice"], t: T): Item {
  const shared = { id: n.id, read: !!n.read_at };
  if ("title_en" in n)
    return {
      ...shared,
      title: t(n.title_en, n.title_sw),
      body: t(n.body_en, n.body_sw),
      when: n.created,
      category:
        n.kind === "event_cancelled"
          ? "alerts"
          : n.kind === "event_pending"
            ? "reminders"
            : "updates",
      icon: CalendarDays,
    };
  const event = n.kind === "event",
    registration = n.kind === "application";
  const status = {
    submitted: t(
      "Received. We’ll review your request.",
      "Tumepokea ombi lako. Tutalipitia.",
    ),
    in_review: t("Your request is under review.", "Ombi lako linahakikiwa."),
    approved: t("Your request has been approved.", "Ombi lako limeidhinishwa."),
    declined: t("Your request was declined.", "Ombi lako limekataliwa."),
    closed: t("Your request is now closed.", "Ombi lako limefungwa."),
  };
  return {
    ...shared,
    title: event
      ? t("Event request", "Ombi la tukio")
      : registration
        ? t("Registration", "Usajili")
        : t("Inquiry", "Swali"),
    body: status[n.status],
    when: n.updated,
    category:
      n.status === "declined"
        ? "alerts"
        : n.status === "in_review"
          ? "reminders"
          : "updates",
    icon: event ? CalendarDays : registration ? School : MessageCircle,
  };
}
export function useInbox(token: string, root: string) {
  const partner = root === "/partner",
    t = useText(),
    location = useLocation();
  const target = root + (partner ? "/requests" : "/notices");
  const [items, save] = useState<(S["RequestNotice"] | S["EventNotice"])[]>([]);
  const [offset, page] = useState(0),
    [revision, reload] = useState(0),
    [loading, load] = useState(true),
    [saving, setSaving] = useState(false),
    [error, fail] = useState<unknown>();
  const [selected, select] = useState("");
  const pos = location.pathname === target ? offset : 0;
  useEffect(() => {
    let active = true;
    if (location.pathname !== target) page(0);
    load(true);
    fail(undefined);
    api<typeof items>(
      partner
        ? "/partner/notifications?offset=" + pos
        : "/events/notifications",
      token,
    )
      .then((rows) => {
        if (active) save(rows);
      })
      .catch((e) => {
        if (active) {
          save([]);
          fail(e);
        }
      })
      .finally(() => {
        if (active) load(false);
      });
    return () => {
      active = false;
    };
  }, [token, partner, revision, pos, location.pathname, target]);
  const messages = items.map((n) => describe(n, t));
  const unread = messages.filter((m) => !m.read);
  async function mark(rows: Item[]) {
    if (!rows.length || saving) return;
    setSaving(true);
    fail(undefined);
    try {
      if (partner)
        await api(
          "/partner/notifications/read",
          token,
          {
            ids: rows.map((x) => x.id),
            through: rows
              .map((x) => x.when)
              .sort()
              .reverse()[0],
          },
          "PUT",
        );
      else
        for (const n of rows)
          await api(
            "/events/notifications/" + n.id + "/read",
            token,
            undefined,
            "PUT",
          );
      save((prev) =>
        prev.map((n) =>
          rows.some(
            (x) =>
              x.id === n.id &&
              x.when === ("updated" in n ? n.updated : n.created),
          )
            ? { ...n, read_at: new Date().toISOString() }
            : n,
        ),
      );
    } catch (e) {
      fail(e);
    } finally {
      setSaving(false);
    }
  }
  const retry = () => reload((x) => x + 1);
  return {
    target,
    messages,
    unread,
    mark,
    saving,
    loading,
    error,
    retry,
    offset: pos,
    page,
    partner,
    selected,
    select,
  };
}
type Feed = ReturnType<typeof useInbox>;
export const InboxContext = createContext<Feed | null>(null);
function dates(when: string, t: T) {
  const locale = t("en-GB", "sw-TZ"),
    date = new Date(when);
  const day = (d: Date) =>
    d.toLocaleDateString(locale, { timeZone: zone, dateStyle: "medium" });
  const heading =
    day(date) === day(new Date())
      ? t("Today", "Leo")
      : day(date) === day(new Date(Date.now() - 86400000))
        ? t("Yesterday", "Jana")
        : day(date);
  return {
    heading,
    time: date.toLocaleTimeString(locale, {
      timeZone: zone,
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }),
    short:
      day(date) === day(new Date())
        ? null
        : date.toLocaleDateString(locale, {
            timeZone: zone,
            month: "short",
            day: "numeric",
          }),
  };
}
const labels = (t: T) => ({
  all: t("All", "Zote"),
  updates: t("Updates", "Habari"),
  reminders: t("Reminders", "Vikumbusho"),
  alerts: t("Alerts", "Tahadhari"),
});
function State({ feed, empty }: { feed: Feed; empty: boolean }) {
  const t = useText();
  if (feed.error)
    return (
      <p role="alert">
        {errorText(feed.error, t)}{" "}
        <button className="plain" onClick={feed.retry}>
          {t("Retry", "Jaribu tena")}
        </button>
      </p>
    );
  if (feed.loading) return <p role="status">{t("Loading…", "Inapakia…")}</p>;
  if (empty)
    return (
      <p role="status">
        {feed.messages.length
          ? t("No matching notifications.", "Hakuna taarifa zinazolingana.")
          : t("No notifications yet.", "Hakuna taarifa bado.")}
      </p>
    );
  return null;
}
export function InboxBell({
  feed,
  open,
  close,
  toggle,
}: {
  feed: Feed;
  open: boolean;
  close: () => void;
  toggle: () => void;
}) {
  const t = useText(),
    ref = useRef<HTMLButtonElement>(null),
    pop = useRef<HTMLDivElement>(null);
  const [tab, set] = useState(0);
  useEffect(() => {
    if (!open) return;
    function outside(e: Event) {
      if (
        !ref.current?.contains(e.target as Node) &&
        !pop.current?.contains(e.target as Node)
      )
        close();
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
    };
  }, [open, close]);
  const list = feed.messages
    .filter((m) => tab === 0 || (tab === 1 ? !m.read : m.read))
    .slice(0, 4);
  return (
    <>
      <button
        ref={ref}
        className="ring inbox-bell"
        aria-expanded={open}
        aria-label={
          t("Notifications", "Taarifa") + " (" + feed.unread.length + ")"
        }
        onClick={() => {
          set(0);
          toggle();
        }}
      >
        <Bell />
        {feed.unread.length > 0 && <i />}
      </button>
      {open && (
        <div
          className="mini-inbox"
          ref={pop}
          onKeyDown={(e) => {
            if (e.key === "Escape") ref.current?.focus();
          }}
        >
          <div className="mini-tabs">
            {[
              t("All", "Zote"),
              t("Unread", "Mpya"),
              t("Read", "Zilizosomwa"),
            ].map((label, i) => (
              <button key={i} aria-pressed={i === tab} onClick={() => set(i)}>
                {label}
              </button>
            ))}
            <button aria-label={t("Close", "Funga")} onClick={close}>
              <ChevronDown />
            </button>
          </div>
          <div className="mini-body">
            <State feed={feed} empty={!list.length} />
            {!feed.loading &&
              list.map((m) => {
                const d = dates(m.when, t);
                return (
                  <Link
                    key={m.id}
                    to={feed.target}
                    className="mini-row"
                    onClick={() => {
                      feed.select(m.id);
                      if (!m.read) void feed.mark([m]);
                      close();
                    }}
                  >
                    <span className="inbox-symbol" data-new={!m.read}>
                      <m.icon />
                    </span>
                    <div>
                      <strong>{m.title}</strong>
                      <small>{m.body}</small>
                    </div>
                    <time dateTime={m.when}>{d.short || d.time}</time>
                  </Link>
                );
              })}
            <Link
              className="see-inbox"
              to={feed.target}
              onClick={() => {
                feed.select("");
                close();
              }}
            >
              {t("View all notifications", "Tazama taarifa zote")}
            </Link>
          </div>
        </div>
      )}
    </>
  );
}
export function Inbox() {
  const feed = useContext(InboxContext)!,
    t = useText(),
    types = labels(t);
  const [tab, set] = useState<keyof typeof types>("all"),
    [search, find] = useState(""),
    [settings, show] = useState(false),
    [only, filter] = useState(false);
  const { selected, select, loading, unread, messages, saving, mark } = feed;
  useEffect(() => {
    if (selected) {
      find("");
      set("all");
      filter(false);
    }
  }, [selected]);
  useEffect(() => {
    if (selected && !loading)
      document
        .getElementById("notice-" + selected)
        ?.scrollIntoView({ block: "nearest" });
  }, [selected, loading]);
  const matches = messages.filter(
    (m) =>
      (!only || !m.read) &&
      [m.title, m.body, m.id]
        .join(" ")
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  const list = matches.filter((m) => tab === "all" || tab === m.category);
  const groups = new Map<string, Item[]>();
  for (const m of list) {
    const key = dates(m.when, t).heading;
    groups.set(key, [...(groups.get(key) || []), m]);
  }
  return (
    <section className="inbox">
      <div className="inbox-top">
        <div>
          <h2>{t("Notifications", "Taarifa")}</h2>
          <p aria-live="polite">
            {t("Unread on this page", "Taarifa mpya hapa")} · {unread.length}
          </p>
        </div>
        <button
          className="plain"
          title={t(
            "Mark all on this page as read",
            "Weka zote hapa kuwa zimesomwa",
          )}
          aria-label={t(
            "Mark all on this page as read",
            "Weka zote hapa kuwa zimesomwa",
          )}
          disabled={!unread.length || loading || saving}
          onClick={() => mark(unread)}
        >
          <CheckCheck />
        </button>
        <button
          className="plain"
          aria-label={t("Notification settings", "Mipangilio ya taarifa")}
          aria-expanded={settings}
          onClick={() => show(!settings)}
        >
          <Settings />
        </button>
      </div>
      {settings && (
        <label className="inbox-option">
          <input
            type="checkbox"
            checked={only}
            onChange={(e) => filter(e.target.checked)}
          />
          {t("Show unread only", "Onyesha mpya pekee")}
        </label>
      )}
      <div className="inbox-toolbar">
        <div>
          {(Object.keys(types) as (keyof typeof types)[]).map((k) => (
            <button
              key={k}
              className="plain"
              aria-pressed={tab === k}
              onClick={() => set(k)}
            >
              {types[k]} (
              {matches.filter((m) => k === "all" || m.category === k).length})
            </button>
          ))}
        </div>
        <label>
          <Search />
          <input
            type="search"
            value={search}
            onChange={(e) => find(e.target.value)}
            placeholder={t("Search…", "Tafuta…")}
            aria-label={t("Search notifications", "Tafuta taarifa")}
          />
        </label>
      </div>
      <State feed={feed} empty={!list.length} />
      {!loading &&
        Array.from(groups, ([day, rows]) => (
          <section key={day} className="inbox-day">
            <h3>{day}</h3>
            {rows.map((m) => (
              <article
                id={"notice-" + m.id}
                key={m.id}
                className="inbox-line"
                data-new={!m.read}
              >
                <span className="inbox-symbol">
                  <m.icon />
                </span>
                <div>
                  <div className="inbox-subject">
                    <strong>{m.title}</strong>
                    <span data-category={m.category}>{types[m.category]}</span>
                  </div>
                  <p>{m.body}</p>
                  <button
                    className="plain"
                    aria-expanded={selected === m.id}
                    onClick={() => {
                      select(selected === m.id ? "" : m.id);
                      if (!m.read) void mark([m]);
                    }}
                  >
                    {selected === m.id
                      ? t("Hide details", "Ficha maelezo")
                      : t("View details", "Angalia maelezo")}
                  </button>
                  {selected === m.id && (
                    <p>
                      {new Date(m.when).toLocaleString(t("en-GB", "sw-TZ"), {
                        timeZone: zone,
                      })}{" "}
                      EAT{" "}
                      {feed.partner && (
                        <>
                          {" "}
                          · {t("Reference", "Kumbukumbu")} {m.id}
                        </>
                      )}
                    </p>
                  )}
                </div>
                <div className="inbox-time">
                  {!m.read && <i role="img" aria-label={t("Unread", "Mpya")} />}
                  <time dateTime={m.when}>{dates(m.when, t).time}</time>
                </div>
              </article>
            ))}
          </section>
        ))}
      {feed.partner && (
        <Pager offset={feed.offset} count={messages.length} set={feed.page} />
      )}
    </section>
  );
}
