import type { Result } from "./result";

/** Gives `work` these parts, and stores all that it does with them or nothing: when it refuses or breaks, none of it has happened. */
export type Together<Parts> = <Answer extends Result<unknown, string>>(work: (parts: Parts) => Promise<Answer>) => Promise<Answer>;
