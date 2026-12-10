import { useState } from "react";
import { api } from "../api";
import { SOURCES, type Source } from "../types";

const STEPS: Record<Source, string[]> = {
  canvas: [
    "In Canvas, open Calendar.",
    'Click "Calendar Feed" in the right sidebar and copy the link.',
    "Paste it below (or upload the downloaded .ics file).",
  ],
  outlook: [
    "In Outlook on the web: Settings → Calendar → Shared calendars.",
    'Under "Publish a calendar", publish and copy the ICS link.',
    "Paste it below (or upload an exported .ics file).",
  ],
  gradescope: [
    "Gradescope has no calendar export, so the backend signs in for you.",
    "Leave blank to use GRADESCOPE_EMAIL / GRADESCOPE_PASSWORD from backend/.env.",
    'Using school SSO? Set a Gradescope password first via "Forgot password".',
  ],
};

interface Props {
  source: Source;
  connected: boolean;
  onClose: () => void;
  onDone: () => void;
}

export default function ImportDialog({ source, connected, onClose, onDone }: Props) {
  const [url, setUrl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setMsg("");
    try {
      await fn();
      onDone();
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const submit = () =>
    run(() => {
      if (source === "gradescope") return api.importGradescope(email, password);
      if (file) return api.importFile(source, file);
      return api.importUrl(source, url);
    });

  return (
    <div className="overlay" onClick={onClose}>
      <div className="dialog" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
        <h2 style={{ color: SOURCES[source].color }}>Import from {SOURCES[source].name}</h2>
        <ol>
          {STEPS[source].map((s) => (
            <li key={s}>{s}</li>
          ))}
        </ol>

        {source === "gradescope" ? (
          <>
            <input placeholder="Email (optional)" value={email} onChange={(e) => setEmail(e.target.value)} />
            <input
              type="password"
              placeholder="Password (optional)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </>
        ) : (
          <>
            <input placeholder="Feed URL (blank = use .env)" value={url} onChange={(e) => setUrl(e.target.value)} />
            <input type="file" accept=".ics,text/calendar" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </>
        )}

        {msg && <p className="err">{msg}</p>}
        <div className="actions">
          {connected && (
            <button className="btn ghost" disabled={busy} onClick={() => run(() => api.disconnect(source))}>
              Disconnect
            </button>
          )}
          <button className="btn ghost" disabled={busy} onClick={() => run(() => api.loadSample(source))}>
            Use sample data
          </button>
          <button className="btn ghost" onClick={onClose}>
            Cancel
          </button>
          <button className="btn" disabled={busy} onClick={submit}>
            {busy ? "Importing…" : "Import"}
          </button>
        </div>
      </div>
    </div>
  );
}
