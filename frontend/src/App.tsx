import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { SOURCES, type Event, type Source } from "./types";
import ConnectTiles from "./components/ConnectTiles";
import ImportDialog from "./components/ImportDialog";
import DayStrip from "./components/DayStrip";
import Agenda from "./components/Agenda";
import { startOfDay } from "./dates";

export default function App() {
  const [events, setEvents] = useState<Event[]>([]);
  const [error, setError] = useState("");
  const [importing, setImporting] = useState<Source | null>(null);
  const [hidden, setHidden] = useState<Set<Source>>(new Set());
  const [day, setDay] = useState<number | null>(null);
  const [query, setQuery] = useState("");
  const [showDone, setShowDone] = useState(false);

  const refresh = useCallback(() => {
    api.events().then(setEvents).catch((e) => setError(e.message));
  }, []);
  useEffect(refresh, [refresh]);

  const counts = useMemo(() => {
    const c: Record<Source, number> = { canvas: 0, gradescope: 0, outlook: 0 };
    events.forEach((e) => c[e.source]++);
    return c;
  }, [events]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return events.filter(
      (e) =>
        !hidden.has(e.source) &&
        (showDone || !e.done) &&
        (day === null || startOfDay(new Date(e.start)) === day) &&
        (!q || `${e.title} ${e.course} ${e.location}`.toLowerCase().includes(q))
    );
  }, [events, hidden, showDone, day, query]);

  const next = events.find((e) => !e.done && e.kind !== "event" && new Date(e.start) > new Date());

  const toggleDone = async (e: Event) => {
    setEvents((all) => all.map((x) => (x.id === e.id ? { ...x, done: !x.done } : x)));
    await api.setDone(e.id, !e.done).catch(refresh);
  };

  const toggleSource = (s: Source) =>
    setHidden((h) => {
      const n = new Set(h);
      n.has(s) ? n.delete(s) : n.add(s);
      return n;
    });

  return (
    <>
      <header className="top">
        <div className="wrap">
          <div className="head">
            <div>
              <h1>Student Aggregate Success Tool</h1>
              <p className="sub">Connect a platform to pull its deadlines and events into one place.</p>
              <ConnectTiles counts={counts} onOpen={setImporting} />
            </div>
            <div className="next">
              <small>Next deadline</small>
              {next ? (
                <>
                  <b>{next.title}</b>
                  <span>
                    {SOURCES[next.source].name}
                    {next.course && ` · ${next.course}`} · {new Date(next.start).toLocaleString()}
                  </span>
                </>
              ) : (
                <span>Nothing coming up</span>
              )}
            </div>
          </div>
          <DayStrip events={events.filter((e) => !hidden.has(e.source))} selected={day} onSelect={setDay} />
        </div>
      </header>

      <main className="wrap">
        {error && <p className="err">{error}</p>}
        <div className="bar">
          {(Object.keys(SOURCES) as Source[]).map((s) => (
            <label key={s} className="chip" style={{ borderColor: SOURCES[s].color }}>
              <input type="checkbox" checked={!hidden.has(s)} onChange={() => toggleSource(s)} />
              {SOURCES[s].name}
            </label>
          ))}
          <label className="chip">
            <input type="checkbox" checked={showDone} onChange={() => setShowDone(!showDone)} />
            Show done
          </label>
          <input className="search" placeholder="Search…" value={query} onChange={(e) => setQuery(e.target.value)} />
          {day !== null && (
            <button className="btn ghost" onClick={() => setDay(null)}>
              Clear day filter
            </button>
          )}
        </div>
        <Agenda
          events={visible}
          onToggle={toggleDone}
          onLoadDemo={
            events.length === 0
              ? () => api.loadSample("all").then(refresh).catch((e) => setError(e.message))
              : undefined
          }
        />
      </main>

      {importing && (
        <ImportDialog
          source={importing}
          connected={counts[importing] > 0}
          onClose={() => setImporting(null)}
          onDone={() => {
            setImporting(null);
            refresh();
          }}
        />
      )}
    </>
  );
}
