"use client";

import { createContext } from "react";

/** What happens around a form when it has saved: a FormDialog closes itself with it. */
export const AfterSaving = createContext<() => void>(() => undefined);
