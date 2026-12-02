import { createContext } from 'react';
import type { PartMeta } from './types';

export type NextPart = { part: number; title: string } | null;

// Set by App: the Part that follows the one being read, or null when there is none built.
export const NextPartContext = createContext<NextPart>(null);

/** The built Part after `current`, by order, not by number: Parts 1 and 3 built means 3 follows 1. */
export function nextPartOf(parts: PartMeta[], current: number): NextPart {
  const sorted = [...parts].sort((a, b) => a.part - b.part);
  const index = sorted.findIndex((part) => part.part === current);
  const next = index >= 0 ? sorted[index + 1] : undefined;
  return next ? { part: next.part, title: next.title } : null;
}
