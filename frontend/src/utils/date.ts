export function lastFullYear(now: Date = new Date()): number {
  // Default to the last *complete* year (avoid partial current-year data).
  return now.getFullYear() - 1;
}

