# Antigravity handoff

## 3 December 2026 — Jupiter Studio MCP compatibility and Glass Box proof

Active checkout is `C:\Dev\memoryos`, base commit `a830ea6`. Codex is already
registered locally under `jupiter_studio`, using the stdio entry point.

- `src/memoryos/mcp_stdio.py` now shares request dispatch across transports.
  It negotiates the classic handshake and exposes July 2026 discovery.
  A Jupiter reply with an error now sets the MCP tool error flag.
- `src/memoryos/mcp_http.py` adds a bearer-authenticated loopback Streamable
  HTTP endpoint at `/mcp`.
- `tests/test_mcp_compatibility.py` covers both lifecycles, authentication,
  header mismatch, and successful versus failed tool responses.
- [Setup and demo](specs/JUPITER_MCP_COMPATIBILITY.md) has the client examples
  and the recorded proof sequence.

Six focused tests passed in an isolated export with the new MCP files
overlaid. A separate end-to-end run used the real Jupiter Studio build in a
temporary workspace. Both transports returned a local Frank reply with
Studio running and an explicit tool error with Studio stopped. No cloud
provider was used for this proof.

The first existing-test run in the working checkout returned HTTP 500 from
the gateway status endpoint. The same test passed in the isolated export
with the MCP changes applied. The entire repository suite and individual
third-party client UIs remain unverified.

Next video shot: repeat the same Frank call with Jupiter Studio running and
stopped in the isolated demo workspace. Keep the tool error visible.

## 4 December 2026 — Release review and Windows candidate

Codex built the current working copy with the PyInstaller spec and smoke-tested
the executable from a fresh folder using a temporary database. The UI HTML
served Frank and the re-entry cards. Built-in Frank replied, the session
reopened by API, and a manually pinned next-step note was stored and returned.
The packaging smoke test reached all assertions; its Windows teardown timed
out, so shutdown was not verified.

The README now follows the agreed £24 one-off offer, including updates, and
notes separate optional cloud usage charges. The Windows candidate bundles the
exe, extension, and Python MCP kit. ZIP integrity, the extension manifest, and
tool discovery from the extracted MCP kit were checked. It has not been
uploaded or published.

Follow-up before marketing the workflow as project-specific: the current
resume UI selects the latest conversation and latest breadcrumb independently.
Also distinguish automatic conversation history from manually pinned notes
in the assistant's app guidance. Keep the live cloud-route and Windows
shutdown claims out of release copy until checked.

## 4 December 2026 — Gumroad listing

Gumroad is the selected storefront. The Jupiter Studio product editor is
`https://gumroad.com/products/fipgoj/edit`. The local product page now leads
with resuming work and describes the £24 Windows download. The Gumroad
editor displayed the updated title and £24 before it moved to payout setup;
those values still need saved-state verification. Gumroad reported no
customer download and blocked publication until a payout method is connected.
Use the verified Windows ZIP and updated copy from the Codex outputs. Wire
the public Buy link only after confirming the published listing.
