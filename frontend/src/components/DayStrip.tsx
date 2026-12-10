import { SOURCES, type Event } from "../types";
import { DAY_MS, startOfDay } from "../dates";

interface Props {
  events: Event[];
  selected: number | null;
  onSelect: (day: number | null) => void;
}

/** 14 columns, one per day, with a coloured block per item so busy days stand out. */
export default function DayStrip({ events, selected, onSelect }: Props) {
  const today = startOfDay(new Date());
  const days = Array.from({ length: 14 }, (_, i) => today + i * DAY_MS);

  return (
    <div className="strip" aria-label="Next 14 days">
      {days.map((d) => {
        const items = events.filter((e) => !e.done && startOfDay(new Date(e.start)) === d);
        const date = new Date(d);
        return (
          <button
            key={d}
            className={`day${selected === d ? " sel" : ""}`}
            onClick={() => onSelect(selected === d ? null : d)}
            title={`${items.length} item(s)`}
          >
            <small>{date.toLocaleDateString([], { weekday: "short" })}</small>
            <b>{date.getDate()}</b>
            <div className="blocks">
              {items.map((e) => (
                <i
                  key={e.id}
                  style={{ background: SOURCES[e.source].color, opacity: e.kind === "event" ? 0.45 : 1 }}
                />
              ))}
            </div>
          </button>
        );
      })}
    </div>
  );
}
