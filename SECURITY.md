# Security and privacy

DealLens is a single-user demonstration with fictional data. Use the standalone HTML for an offline walkthrough. Its content security policy allows the bundled application script by hash and disables browser network requests.

Keep FastAPI on localhost. Its host, origin, framing and size checks do not authenticate users. Do not expose the service, PostgreSQL or Redis to the internet or a shared network. Use a private machine and disposable test data. SQLite and PostgreSQL store imports until removed. Exported memos may contain imported information.

Optional extraction sends the selected text to Anthropic. In queued mode Redis also handles that text. The worker masks the task arguments in its task representation, but Redis still receives the original text. Inspect every field against the source before accepting a company. A matching quotation does not validate a numerical claim.

Keep keys outside version control. Use a synthetic reproducer and omit private documents or secrets when reporting a problem. If you discover exposed credentials, revoke them before sharing details.
