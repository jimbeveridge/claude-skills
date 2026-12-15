# Error text on spans

Part of `deciding-otel-attributes`.

`exception.message`, the span status description, DB driver messages and vendor
error text are free text. The default is scrubbed. On a span these rules apply
to the attributes of the `exception` span event (where `exception.*` lives on a
span; see `SKILL.md` § Exceptions and stack traces); on a log record, to the
record's own `exception.*` attributes. Relaxing it per environment
is legitimate, but decide with these questions, not with "it's only staging":

1. **What data does this environment really hold?** No customers is not no
   real data: team accounts, real mail allowlists, and imports of a real
   customer's export all put real people there. ⚖
2. **Secret or PII?** Secrets stay redacted in EVERY environment: a staging
   session or reset token is a live login. PII masking is what may relax.
3. **Can a scrubber recognise the secret?** Shape regexes ("32+ chars with a
   digit", `token=`) miss short or unlabelled tokens. Read the auth library's
   source for how it builds tokens and where it stores them (one stores reset
   tokens as `reset-password:<24 alphanumerics>` in a lookup column, which no
   length rule catches). Where values can't be recognised, **drop the
   container**, don't scrub it: never put DB bound params on a span, in any
   environment.
4. **Where does each kind of text enter?** Ordinary errors; DB errors (ORM
   wrapper message = SQL + params; the driver's code and message live on
   `cause`, so walk the cause chain or raw mode shows LESS than the rebuilt
   production form); vendor errors (response fields only, never request bodies).
5. **Which field?** `exception.message` holds the information; the status
   description only makes it visible in trace lists.
6. **How is it switched?** Derived from the deployment environment at boot,
   default scrubbed (so tests and unconfigured processes keep production
   behaviour), refused on production, one code path for every error sink.
   Bound the text before scrubbing (a bulk-insert failure can be megabytes).
7. **Write the premise down** next to the switch (the logging doc's recorded
   deviations): "raw off production because <environment> holds <...>". When
   that premise changes, e.g. real imports start, the decision is reopened.

Before reporting a switch's current state, read the infrastructure config that
sets it (Terraform, Helm values), not just the app code.

## Common mistakes

| Mistake | Correction |
|---|---|
| Raw `err.message` in the status description "but flagged the risk" | Follow the environment decision; production gets none |
| "Staging has no real data" accepted as given | Ask what it holds (imports, team accounts) |
| Secret scrubbing by shape over DB params | Drop params; scrub only text you can't drop |
| Raw DB mode shows the ORM wrapper only | Append the driver `cause` code, state and message |
