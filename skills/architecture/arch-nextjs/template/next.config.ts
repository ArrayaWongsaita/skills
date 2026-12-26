import type { NextConfig } from "next";

const config: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  reactCompiler: true,
  typedRoutes: true,
  typescript: { tsconfigPath: "tsconfig.nextjs.json" },
};

export default config;
