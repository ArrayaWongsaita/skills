"use client";

import { useLayoutEffect, useState } from "react";

/** Whether something is open that lies over the page. When the page is left, it closes: Next.js keeps the page, and whoever comes back would find it open. */
export function useOpen() {
  const [isOpen, setIsOpen] = useState(false);
  useLayoutEffect(() => () => setIsOpen(false), []);
  return [isOpen, setIsOpen] as const;
}
