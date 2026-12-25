export function isMissing<Value>(value: Value | null | undefined): value is null | undefined {
  return value === null || value === undefined;
}

export function isPresent<Value>(value: Value | null | undefined): value is Value {
  return value !== null && value !== undefined;
}

export function isBlank(text: string): boolean {
  return text.trim().length === 0;
}

export function isEmpty(list: readonly unknown[]): boolean {
  return list.length === 0;
}

export function not(condition: boolean): boolean {
  return !condition;
}
