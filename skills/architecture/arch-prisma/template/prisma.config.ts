import { existsSync } from "node:fs";
import { defineConfig as ormConfig } from "@prisma/orm-postgres/config";
import { definePrismaConfig } from "prisma/config";

if (existsSync(".env")) process.loadEnvFile(".env");

export default definePrismaConfig({
  orm: ormConfig({ contract: "./src/prisma/*.prisma", db: { connection: process.env["DATABASE_URL"] ?? "" } }),
});
