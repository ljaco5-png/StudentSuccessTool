import { SOURCES, type Source } from "../types";

interface Props {
  counts: Record<Source, number>;
  onOpen: (s: Source) => void;
}

export default function ConnectTiles({ counts, onOpen }: Props) {
  return (
    <div className="tiles">
      {(Object.keys(SOURCES) as Source[]).map((s) => (
        <button key={s} className="tile" style={{ borderColor: SOURCES[s].color }} onClick={() => onOpen(s)}>
          <b style={{ color: SOURCES[s].color }}>{SOURCES[s].name}</b>
          <span>{counts[s] ? `${counts[s]} items · Re-sync` : "Import"}</span>
        </button>
      ))}
    </div>
  );
}
