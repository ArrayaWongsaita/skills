import { signedInPersonId } from "#hosts/nextjs-lending.host";

export async function WhoIsHere() {
  return <span className="text-muted-foreground">{await signedInPersonId()}</span>;
}
