import { SOURCES, type Event } from "../types";
import { dayLabel, startOfDay } from "../dates";

interface Props {
  events: Event[];
  onToggle: (e: Event) => void;
}

/** Day-by-day list, with anything past due and not done grouped under "Overdue". */
export default function Agenda({ events, onToggle }: Props) {
  const today = startOfDay(new Date());
  const groups = new Map<string, Event[]>();
  for (const e of events) {
    const d = startOfDay(new Date(e.start));
    const key = d < today ? (e.done || e.kind === "event" ? "Past" : "Overdue") : dayLabel(d);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key)!.push(e);
  }

  if (!events.length) return <p className="empty">Nothing to show. Import a platform above to get started.</p>;

  return (
    <div className="agenda">
      {[...groups].map(([label, items]) => (
        <section key={label}>
          <h3 className={label === "Overdue" ? "overdue" : ""}>{label}</h3>
          {items.map((e) => (
            <div key={e.id} className={`row${e.done ? " done" : ""}`}>
              <input type="checkbox" checked={e.done} onChange={() => onToggle(e)} aria-label="Done" />
              <span className="dot" style={{ background: SOURCES[e.source].color }} />
              <div className="what">
                <b>{e.title}</b>
                <small>
                  {[SOURCES[e.source].name, e.course, e.location, e.kind === "exam" ? "Exam" : ""]
                    .filter(Boolean)
                    .join(" · ")}
                </small>
              </div>
              <span className="time">
                {e.all_day
                  ? "All day"
                  : new Date(e.start).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}
              </span>
              {e.url && (
                <a href={e.url} target="_blank" rel="noreferrer">
                  Open
                </a>
              )}
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}
