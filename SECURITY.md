# Security and privacy

DealLens is a single-user demonstration with fictional data. Use the standalone HTML for an offline walkthrough. Its content security policy allows the bundled application script by hash and disables browser network requests.

Keep FastAPI on localhost. Its host, origin, framing and size checks do not authenticate users. Do not expose the service, PostgreSQL or Redis to the internet or a shared network. Use a private machine and disposable test data. SQLite and PostgreSQL store imports until removed. Exported memos may contain imported information.

Offline extraction runs inside the browser. The API version sends the pasted summary to the local server and may queue it in Redis. The worker masks task arguments in its task representation, but Redis receives the original text. Task results expire after five minutes. Use synthetic records and check all fields before importing. Similar labels can have different accounting meanings.

The S3 test uses a local emulator, dummy credentials and blocked outbound sockets. The CloudFormation example is a reference only. No cloud credentials are required.

Keep keys outside version control. Use a synthetic reproducer and omit private documents or secrets when reporting a problem. If you discover exposed credentials, revoke them before sharing details.

## Model-assisted review

The offline demo reads bundled synthetic predictions without network access. Optional live inference accepts a local file path from the operator only. The loader checks the pinned SHA-256 before loading the GGUF file. Keep that file in a trusted, private directory. Do not accept uploads or point the runtime at a shared writable path.

The model receives a single normalized ASCII label of at most 80 characters. The parser limits each statement to five suggestions and validates the resulting category, units, duplicates and financial ranges. A valid category can still have the wrong accounting meaning. Check the original source before saving. Extraction never writes a deal. Approval is a UI safeguard. The local bulk import API accepts validated rows directly and has no user authentication or approval attestation.
