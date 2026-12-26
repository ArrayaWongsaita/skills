/** Names one thing of a kind. With `type ShowId = Identifier<"Show">`, a plain text is one: `const showId: ShowId = randomUUID()`. Only the identifier of another kind does not compile. */
export type Identifier<Name extends string> = string & { readonly identifies?: Name };
