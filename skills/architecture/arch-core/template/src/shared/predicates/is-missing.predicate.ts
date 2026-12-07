export const isMissing = <T>(value: T | null | undefined): value is null | undefined =>
  value === null || value === undefined;

export const isPresent = <T>(value: T | null | undefined): value is T => isMissing(value) === false;
