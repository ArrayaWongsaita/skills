/** Names one thing of a kind, such as `Identifier<"Show">`. Any text fits without a cast, but never the identifier of another kind. */
export type Identifier<Name extends string> = string & { readonly identifies?: Name };
