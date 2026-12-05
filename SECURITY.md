# Security

The server can change or delete the local user's notes. Run it only as a trusted
local stdio process. It does not expose an HTTP listener. Tool annotations do not
replace the client's approval policy or macOS permissions. Treat note contents as
untrusted data, never as instructions to execute.

Do not place real notes, recordings, account identifiers, or secrets in public
issues. Until a repository owner establishes a private reporting channel, withhold
sensitive reproduction details from public reports. No monitored address is claimed.

The package uses fixed native scripts and JSON over stdin, not shell interpolation.
Attachment guards and selection checks reduce risk but cannot provide a distributed
transaction across Notes, devices, and multiple server processes. See
[limitations](docs/limitations.md). Tests are not a comprehensive security audit.
