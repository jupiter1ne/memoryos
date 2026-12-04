# Jupiter Studio MCP setup

Start Jupiter Studio from the MemoryOS checkout. The MCP tools use
`http://127.0.0.1:7860` by default. Set `JUPITER_STUDIO_URL` in the MCP
process environment if Studio runs on a different port.

## Local subprocess (stdio)

Use the installed Python executable as the command and pass `-B` followed by
the absolute path to `src/memoryos/mcp_stdio.py` as arguments. Keep the command
and argument values separate. Example for Antigravity, Claude Desktop, and
Cursor in their respective MCP settings:

```json
{
  "mcpServers": {
    "jupiter_studio": {
      "command": "python",
      "args": ["-B", "C:/Dev/memoryos/src/memoryos/mcp_stdio.py"]
    }
  }
}
```

Use an absolute Python executable path if the client does not inherit your
terminal's PATH. VS Code uses the same command and arguments under the
top-level `servers` key with `"type": "stdio"`. Codex and Claude Code also
accept the executable and arguments through their respective `mcp add`
commands.

## Streamable HTTP

For clients that support Streamable HTTP with custom authentication headers,
start the loopback adapter in a separate terminal from the checkout:

```powershell
$env:JUPITER_MCP_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
python -B -m src.memoryos.mcp_http
```

Use `http://127.0.0.1:7862/mcp` and send
`Authorization: Bearer <the same JUPITER_MCP_TOKEN>` through the client's
private configuration. Save the token securely if closing the server
terminal. For example, VS Code supports a private prompt for the token:

```json
{
  "inputs": [
    {"type": "promptString", "id": "jupiter_token", "description": "Jupiter MCP token", "password": true}
  ],
  "servers": {
    "jupiter_studio": {
      "type": "http",
      "url": "http://127.0.0.1:7862/mcp",
      "headers": {"Authorization": "Bearer ${input:jupiter_token}"}
    }
  }
}
```

The adapter serves JSON tool responses and binds only to IPv4 loopback.
Legacy SSE-only clients need a different transport. Hosted clients need a
separate private connection or deployment appropriate to that client. Hosted
connections and client-specific authentication flows have not been tested.

## Glass Box demo

1. Start Studio and connect the MCP client.
2. Call `jupiter_chat` with prompt `Classify a release checklist task.`
   and target `studio:frank`. Show the model reply.
3. In an isolated demo instance, stop Studio while leaving the MCP server
   running. Repeat the same call. The tool result sets `isError: true`
   and includes the connection error.
4. Restart Studio, then repeat the call if filming recovery. MCP delivers
   the result of each call. A new call after restart is a manual retry.

Use the Frank target for a local proof. Default routing and consensus review
can call configured providers.
