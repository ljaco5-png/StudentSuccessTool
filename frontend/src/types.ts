// Mirrors backend/app/models.py
export type Source = "canvas" | "gradescope" | "outlook";
export type Kind = "due" | "exam" | "event";

export interface Event {
  id: string;
  source: Source;
  title: string;
  course: string;
  location: string;
  description: string;
  kind: Kind;
  start: string; // ISO datetime
  end: string | null;
  all_day: boolean;
  url: string;
  done: boolean;
}

export interface SearchHit {
  event: Event;
  score: number;
}

export const SOURCES: Record<Source, { name: string; color: string }> = {
  canvas: { name: "Canvas", color: "#e2402c" },
  gradescope: { name: "Gradescope", color: "#0e8f86" },
  outlook: { name: "Outlook", color: "#1f6fd1" },
};
