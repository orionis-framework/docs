---
title: "HTTP requests and MCP clients"
description: "Discover servers and call tools, resources, and prompts over HTTP with mirrored headers and clients supporting MCP 2026-07-28."
editUrl: true
lastUpdated: false
---

Use the MCP endpoint your application already publishes. The examples retain `DemoServer` and `/mcp/demo` from [Servers and routes](/en/mcp/servers-and-routes) as their component names; map them to the current server when integrating. The HTTP process remains the existing one. Curl and standalone Node clients are optional protocol checks, not prerequisites for calling tools from your normal MCP client.

## One endpoint, several MCP methods

Send every operation as **POST to the same endpoint**. Listing tools does not create `/mcp/demo/tools` or use GET: send `method: "tools/list"` in the JSON-RPC body.

<a id="mcp-dispatch"></a>

For application integrators, `await Mcp.dispatchHttp(request)` takes an Orionis `Request` for an already matched MCP endpoint and returns a `Response`. It locates the transport by the normalized request path and delegates the protocol checks to it. The route created by `Mcp.web()` already performs this dispatch through the manager. Keep application code in the tool, resource or prompt handler. A custom integration must preserve the route's middleware and trusted request context.

| Operation | MCP method | Parameters besides `_meta` |
| --- | --- | --- |
| Discover the server | `server/discover` | None. |
| List tools | `tools/list` | Optional `cursor`. |
| Invoke a tool | `tools/call` | `name` and `arguments`. |
| List fixed resources | `resources/list` | Optional `cursor`. |
| List URI templates | `resources/templates/list` | Optional `cursor`. |
| Read a resource | `resources/read` | `uri`. |
| List prompts | `prompts/list` | Optional `cursor`. |
| Get a prompt | `prompts/get` | `name` and `arguments` with string values. |
| Complete an argument | `completion/complete` | `ref`, `argument`, and optional `context`; see [resources](/en/mcp/resources) and [prompts](/en/mcp/prompts). |
| Listen for changes | `subscriptions/listen` | `notifications`; see [subscriptions](/en/mcp/advanced-workflows). |

`server/discover` inspects capabilities but does not initialize a session or need to precede each operation. Orionis implements only [MCP `2026-07-28`](/en/mcp#supported-protocol-revision).

An adapter calls this after routing and middleware have completed their checks.

```python
from orionis.support.facades import Mcp
from orionis.http import Request


async def dispatch_matched_request(request: Request):
    return await Mcp.dispatchHttp(request)
```

## Required headers and metadata

| Element | Value and purpose |
| --- | --- |
| `Content-Type` | A single `application/json` header; its charset parameter is accepted. |
| `Accept` | Explicitly include `application/json, text/event-stream` with positive quality for both. `*/*` does not replace them. |
| `MCP-Protocol-Version` | `2026-07-28`, identical to the revision in `params._meta`. |
| `MCP-Method` | The same string as `method` in the envelope. |
| `MCP-Name` | For `tools/call` and `prompts/get`, the `name`; for `resources/read`, the complete `uri`. Not needed for lists. |
| `params._meta` | Include `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` in every request. |

These revision, method, and name requirements apply to requests with an `id`. Notifications without an identifier require no mirrored headers and are not dispatched as tool calls. They still pass HTTP controls and envelope validation before receiving an empty `202`.

Tools whose schema declares `x-mcp-header` require present, non-null arguments to be mirrored in `MCP-Param-<name>`. A header for an absent or null argument is also rejected. The transport checks values before executing the handler. Do not send an MCP session header: every request is processed independently.

`MCP-Name` and mirrored string parameters accept valid ASCII text or the format `=?base64?<Base64 of the UTF-8 bytes>?=` for Unicode values or values that cannot appear literally in a header. Mirror booleans as `true` or `false`. Integers must be in JSON's safe range from `-9007199254740991` to `9007199254740991`. Use one occurrence of each required header. The following examples use ASCII names and URIs.

<a id="mirrored-region"></a>

### Mirror an argument in an HTTP header

For a tool registered as `weather`, use this input schema.

```python
from orionis.schemas import Schema
from orionis.schemas.fields import Field
from orionis.schemas.metadata import ExtraJsonSchema


class WeatherInput(Schema):
    """
    Require a region mirrored in the HTTP request.
    """

    region: Field[str, ExtraJsonSchema({"x-mcp-header": "Region"})]
```

When `params.arguments` is `{"region": "us-west1"}`, send `MCP-Param-Region: us-west1` alongside `MCP-Name: weather` and the usual `tools/call` headers. In an otherwise valid request the matching header allows dispatch. An absent header or a different value produces HTTP `400` with JSON-RPC error `-32020` before the handler runs. This binding is specific to MCP. [Keep it separate from the OpenAPI input](/en/validation/declaring-schemas#schema-consumers).

### Browser origins

MCP checks a present `Origin` against the exact entries in `allowed_origins` and returns HTTP `403` if it does not match. Origins must contain only an HTTP(S) scheme, host, and optional port, without a path or trailing slash. There are no wildcards or implicit same-origin exceptions. An empty list rejects every present `Origin`; a request without that header passes the origin check.

Core `McpConfig` reads `CORS_ALLOW_ORIGINS` with `[]` as its fallback. Configure trusted browser origins explicitly, for example `["https://inspector.orionis-framework.com"]` to use the inspector. A defined environment value replaces the configured fallback, including an explicit `[]`. Browser clients also need the appropriate HTTP CORS response headers and a successful `OPTIONS` preflight: passing MCP's origin check alone does not configure those. See [browser testing](/en/mcp/testing#inspect-an-http-server-in-the-browser) and [MCP configuration](/en/mcp/stdio-and-configuration).

### First query with curl

Save this UTF-8 body as `discover.json`:

```json
{
  "jsonrpc": "2.0",
  "id": "discover-1",
  "method": "server/discover",
  "params": {
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

As an optional check, run this request against the endpoint already published by the application. Replace the illustrative `http://localhost:8000/mcp/demo` URL with that actual endpoint. Windows can use `curl.exe`; other systems use `curl`.

```shell
curl.exe --request POST http://localhost:8000/mcp/demo --header "Content-Type: application/json" --header "Accept: application/json, text/event-stream" --header "MCP-Protocol-Version: 2026-07-28" --header "MCP-Method: server/discover" --data-binary "@discover.json"
```

The response retains `id: "discover-1"` and includes `result.supportedVersions`, `result.capabilities`, and the server identity in `result._meta["io.modelcontextprotocol/serverInfo"]`. Completed responses include `resultType: "complete"`; cacheable operations also include `ttlMs` and `cacheScope`.

Send a string or integer `id` for requests expecting a result. A notification without `id` receives HTTP `202` with no body; it does not replace a `tools/call` request that must execute and return a result.

## Complete JavaScript queries

If you need an optional standalone check of finite operations, put this client helper in an application-owned script. It accepts the existing endpoint from `MCP_URL` in that client process or its first command argument; it does not edit application configuration or launch a server. Append the selected query blocks and invoke `node mcp-http.mjs` with that endpoint when no client environment value is set.

```javascript
const endpoint = process.env.MCP_URL || process.argv[2];
if (!endpoint) {
    throw new TypeError("Pass the existing application MCP endpoint as an argument or MCP_URL.");
}
const accessToken = process.env.MCP_ACCESS_TOKEN;
let nextId = 1;

async function rpc(method, params = {}) {
    const id = nextId++;
    const headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2026-07-28",
        "MCP-Method": method,
    };
    if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
    if (["tools/call", "prompts/get", "resources/read"].includes(method)) {
        headers["MCP-Name"] = method === "resources/read" ? params.uri : params.name;
    }

    const response = await fetch(endpoint, {
        method: "POST",
        redirect: "error",
        headers,
        signal: AbortSignal.timeout(15000),
        body: JSON.stringify({
            jsonrpc: "2.0",
            id,
            method,
            params: {
                ...params,
                _meta: {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
            },
        }),
    });

    if (!response.headers.get("content-type")?.startsWith("application/json")) {
        await response.body?.cancel();
        throw new Error("Expected a finite JSON response");
    }
    const envelope = await response.json();
    if (!response.ok || envelope.error) {
        throw new Error(JSON.stringify({ status: response.status, error: envelope.error }));
    }
    if (envelope.id !== id) {
        throw new Error("Unexpected response ID");
    }
    return envelope.result;
}
```

The function mirrors method and name/URI headers, adds metadata, and checks HTTP, JSON-RPC, and response identity. It uses the example's ASCII identifiers and handles finite JSON responses. Adapt the transport for tools requiring custom headers or SSE streams.

### Discover capabilities and identity

```javascript
const server = await rpc("server/discover");
console.log(server.supportedVersions); // ["2026-07-28"]
console.log(server.capabilities);
console.log(server._meta["io.modelcontextprotocol/serverInfo"]);
```

Metadata describes client capabilities for each call. The empty object declares no additional capabilities; it does not enable elicitation or subscriptions by itself.

### List and invoke tools

```javascript
const tools = await rpc("tools/list");
console.log(tools.tools);

const greeting = await rpc("tools/call", {
    name: "greet",
    arguments: { name: "Ada" },
});
console.log(greeting.structuredContent); // Hello, Ada!
console.log(greeting.isError === true);
```

`tools/list` returns descriptions and schemas without executing tools. `tools/call` executes `greet` with its validated payload. A business result with `isError: true` differs from `envelope.error`: inspect both as appropriate. See [Tools](/en/mcp/tools).

### List and read resources

```javascript
const resources = await rpc("resources/list");
console.log(resources.resources);

const templates = await rpc("resources/templates/list");
console.log(templates.resourceTemplates);

const content = await rpc("resources/read", {
    uri: "demo://greetings/Ada",
});
console.log(content.contents);
```

In the basic example, `GreetingResource` declares a template: it appears in `resourceTemplates` and the fixed resource list may be empty. `resources/read` receives the concrete URI, rather than `demo://greetings/{name}`. A resource is not an HTTP URL to open in a browser and does not grant filesystem access. See [Resources](/en/mcp/resources).

### List and get prompts

```javascript
const prompts = await rpc("prompts/list");
console.log(prompts.prompts);

const prompt = await rpc("prompts/get", {
    name: "greeting",
    arguments: { name: "Ada" },
});
console.log(prompt.messages);
```

`prompts/list` describes names and arguments; `prompts/get` returns messages with their roles and content blocks. Getting a prompt does not execute a model. Argument values are strings even when their text represents a number. See [Prompts](/en/mcp/prompts).

### Read every page

Add this helper when a catalog has more entries than fit in one page:

```javascript
async function listAll(method, field) {
    const entries = [];
    let cursor;
    do {
        const page = await rpc(method, cursor === undefined ? {} : { cursor });
        entries.push(...page[field]);
        cursor = page.nextCursor;
    } while (cursor !== undefined);
    return entries;
}

console.log(await listAll("tools/list", "tools"));
```

`nextCursor` is opaque: return it unchanged to the same server and method while retaining credentials. Page size comes from `default_page_size`; requests do not offer `limit` or `page_size`. Restart listing if catalog or access changes invalidate a cursor.

## JSON, SSE, and the HTTP lifecycle

Finite operations return JSON. Tool progress or a subscription can keep the **same POST response** open and emit JSON-RPC messages over SSE. Select a reader from the actual `Content-Type`; the helper above targets finite results.

`GET` does not open a separate MCP SSE channel, and `EventSource` cannot perform these POST calls. There is no session identified by `Mcp-Session-Id` or DELETE endpoint to close it. The kernel handles `OPTIONS` as HTTP introspection, rather than an MCP method. See [Advanced workflows](/en/mcp/advanced-workflows) for progress and cancellation.

```mermaid
sequenceDiagram
    accTitle: Lifecycle of an MCP operation over HTTP
    accDescr: A POST request passes HTTP controls and the dispatcher and receives JSON or SSE in the same response.
    participant C as Client
    participant H as Orionis HTTP
    participant M as MCP dispatcher
    participant P as Component
    C->>H: POST + headers + JSON-RPC with _meta
    H->>H: Origin, API middleware, and HTTP validation
    H->>M: Method, parameters, and context
    M->>P: Construct, authorize, and invoke
    P-->>M: McpResponse or stream
    M-->>H: Validated envelope
    H-->>C: Finite JSON or SSE in the same response
```

## Configure Hermes Agent and other clients

The `/mcp/demo` and `/mcp/support` endpoints are registered in the [multiple-server example](/en/mcp/servers-and-routes). Configure the complete server URL, credentials, and a client implementing **MCP `2026-07-28`**.

Check these requirements in the specific Hermes Agent or other client version you use:

- Discovery through `server/discover`, without requiring `initialize` or a previous MCP session.
- Revision and capability metadata in each request and the mirrored HTTP headers described in this guide.
- Consumption of finite JSON and SSE messages in the POST response when the operation requires them.
- Explicit support for any advanced capabilities the client advertises, such as continuation or subscriptions.

A client's configuration belongs to that product. Keys such as `mcpServers`, `mcp_servers`, or an option named `stateless` are not an Orionis configuration contract and do not establish compatibility with this revision. Verify the format and support in your installed client's documentation. First check the endpoint using the JavaScript helper above or [Orionis MCP Inspector](/en/mcp/testing#inspect-an-http-server-in-the-browser).

If the client allows parallel calls, design your tools for that concurrency and retain server admission limits. Parallel execution does not make an operation idempotent.

<a id="private-endpoints"></a>
<a id="mcp-authentication"></a>

## Authentication in the existing application

Protect **two boundaries**: authentication establishes who called the HTTP endpoint; authorization decides which MCP operations that identity and its credential may perform. A registered `Mcp.web()` endpoint is not private by default. Resolving a Bearer identity permits a guest when no credential is present; requiring authentication needs middleware.

Keep your current application, identity provider, accounts, permissions, keys, database and HTTP process. The following modules add report access checks; they do not create accounts, issue credentials, prepare tables or rebuild login. If an equivalent service or server already exists, integrate the checks there and preserve its other components.

| Credential/transport | How to use it |
| --- | --- |
| Existing personal access token (PAT) | Select `token` and require `AuthenticateTokenMiddleware`. Send its original `NewAccessToken.plain_text` as Bearer, not the SQL hash or token ID. |
| Existing JWT access token | Select `jwt` and require `AuthenticateJwtMiddleware`; the JWT profile must already be enabled and configured. Send the **access token**, never its refresh token. |
| Browser session cookie | The MCP route has API semantics. A WEB login does not authenticate this Bearer endpoint. Use the application's authorized PAT/JWT issuance flow. |
| STDIO or the in-process test client | No HTTP middleware or Bearer-header exchange. The native call begins as a guest unless a trusted application integration establishes its context. See [STDIO access](/en/mcp/stdio-and-configuration#context-and-access). |

### 1. Define permission checks in an application service

Save this complete module under an unused name. It reads the context established by the framework, never `params._meta`, client capabilities or a claimed role in the arguments:

```python title="app/services/mcp_report_access.py"
"""Evaluate report access using the current MCP authentication context."""

from orionis.mcp import McpRequest


class McpReportAccess:
    """Apply application permissions and credential limits to MCP operations."""

    async def canRead(self, request: McpRequest) -> bool:
        """Allow a report reader whose credential permits the operation.

        Parameters
        ----------
        request : McpRequest
            MCP request carrying the framework's trusted authentication context.

        Returns
        -------
        bool
            Whether the current identity and credential allow reports.read.
        """
        context = request.authentication
        if context.isGuest:
            return False
        snapshot = await context.authorization()
        return context.isAuthenticated and snapshot.can("reports.read")

    async def canReview(self, request: McpRequest) -> bool:
        """Require reviewer membership and the effective report permission.

        Parameters
        ----------
        request : McpRequest
            MCP request carrying the framework's trusted authentication context.

        Returns
        -------
        bool
            Whether role membership and the credential permit report reading.
        """
        context = request.authentication
        if context.isGuest:
            return False
        snapshot = await context.authorization()
        return (
            context.isAuthenticated
            and snapshot.hasRole("report-reviewer")
            and snapshot.can("reports.read")
        )
```

`authorization()` obtains a request-local snapshot. `can("reports.read")` requires both the identity's permission, whether direct or inherited from a role, and permission to use it within this credential's abilities/scopes. After the asynchronous lookup, the service also confirms that the context remains authenticated.

`hasRole("report-reviewer")` checks membership only. Combining it with `can()` prevents a role from bypassing a restricted PAT/JWT. The names are application policy: they do not create roles or grant permissions. Reuse your existing assignments and server-selected issuance profile; see [roles and permissions](/en/authentication/authorization) and [JWT permissions and scopes](/en/authentication/jwt-authorization).

| Identity permission | Credential abilities/scopes | Reviewer role | Read tool/resource | Review prompt |
| --- | --- | --- | --- | --- |
| `reports.read` | Contains `reports.read` | No | Allowed | Denied |
| `reports.read` | Contains `reports.read` | Yes | Allowed | Allowed |
| `reports.read` | Empty or contains only another capability | Yes | Denied | Denied |
| No `reports.read` | Contains `reports.read` | Yes | Denied | Denied |
| `reports.read` | Unrestricted PAT (`None`) | Yes | Allowed | Allowed |

This `None` row describes an unrestricted PAT. JWT always supplies an explicit scope set, which may be empty. An unrestricted credential still needs the identity's permission. An empty ability set permits none. A JWT claim named `roles` or a tool named `report-preview` does not automatically grant `reports.read`.

Use the boolean check in your MCP hook. The second function illustrates the exception-based check in a separate authenticated HTTP action.

```python
from orionis.mcp import McpRequest
from orionis.support.facades import Auth

async def authorize(self, request: McpRequest) -> bool:
    return request.identity is not None and await Auth.can("reports.read")

async def report_status():
    await Auth.authorize("reports.read")
    return {"available": True}
```

<a id="mcp-component-authorization"></a>

### 2. Apply the policy to tools, resources and prompts

Save this complete module, or add its three components to your current server. The tool returns a **preview** label and the caller's actual identifier; it does not pretend to query or modify business records. The resource and prompt contain fixed example text. All three use the same application policy:

```python title="app/mcp/servers/private_reports_server.py"
"""Expose report previews with per-component MCP authorization."""

from app.services.mcp_report_access import McpReportAccess
from orionis.mcp import McpRequest, McpResponse, Prompt, Resource, Server, Tool
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field


class ReportPreviewInput(Schema, forbid_unknown_fields=True):
    """Accept a bounded label for the authorized preview."""

    label: Field[str, MinLength(1), MaxLength(80)]


class ReportPreviewTool(Tool[ReportPreviewInput]):
    """Return a preview label and the authenticated caller's identifier."""

    name = "report-preview"
    description = "Preview report metadata without reading business records."

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Require the effective reports.read permission before validation.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Application policy supplied by the container.

        Returns
        -------
        bool
            Whether the operation may continue.
        """
        return await access.canRead(request)

    async def handle(
        self, payload: ReportPreviewInput, request: McpRequest,
    ) -> McpResponse:
        """Return metadata after authorization and argument validation.

        Parameters
        ----------
        payload : ReportPreviewInput
            Validated preview arguments.
        request : McpRequest
            Current MCP request carrying the resolved identity.

        Returns
        -------
        McpResponse
            Structured preview metadata without credentials or business writes.
        """
        identity = request.identity
        return McpResponse.structured({
            "label": payload.label,
            "requested_by": str(identity.getAuthIdentifier()) if identity else None,
            "guard": request.authentication.guard,
        })


class PrivateReportGuide(Resource):
    """Expose fixed guidance only to authorized report readers."""

    name = "private-report-guide"
    uri = "reports://access-guide"
    mime_type = "text/plain"

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Apply the same report permission to resource access.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Shared application access policy.

        Returns
        -------
        bool
            Whether listing or reading this resource is allowed.
        """
        return await access.canRead(request)

    async def handle(self) -> McpResponse:
        """Return guidance after the resource access check succeeds.

        Returns
        -------
        McpResponse
            Private guidance without loading application records.
        """
        return McpResponse.text(
            "Read reports through the application's authorized service.",
        )


class ReviewReportPrompt(Prompt):
    """Restrict report review instructions to authorized reviewers."""

    name = "review-report"
    description = "Prepare review instructions for an authorized reviewer."

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Require reviewer membership and the effective report permission.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Shared application access policy.

        Returns
        -------
        bool
            Whether listing or obtaining the prompt is allowed.
        """
        return await access.canReview(request)

    async def handle(self) -> McpResponse:
        """Build review instructions after the access check succeeds.

        Returns
        -------
        McpResponse
            User message for the client to review before use.
        """
        return McpResponse.text("Review only reports the current identity may access.")


class PrivateReportsServer(Server):
    """Publish independently protected report tools, resources and prompts."""

    name = "PrivateReports"
    version = "1.0.0"
    tools = (ReportPreviewTool,)
    resources = (PrivateReportGuide,)
    prompts = (ReviewReportPrompt,)
```

`authorize()` returns a boolean: `False` omits the component from listings and denies direct access. Use the same hook on every primitive that needs protection. There is no automatic `Server.authorize()` gate covering its entire catalog.

Availability and authorization hooks run before validating a tool's arguments. Do not inject `ReportPreviewInput` into these hooks or treat `request.arguments` as validated. Keep constructors and hooks free of business writes: listing a catalog can construct the component and run them.

For a policy involving a specific record, load that record through the application's service **after input validation**, then evaluate a boolean decision such as `await Auth.allows("view", record)`. On denial, explicitly raise `McpAuthorizationException` from `orionis.mcp.exceptions`. A restricted credential needs the literal `view` ability for that policy; if the policy also checks `reports.read`, it needs both. See [resource policies](/en/authentication/policies).

Do not use `return await Auth.authorize(...)` as an MCP hook: that API returns `None` on success and raises authentication/authorization exceptions on denial. An ordinary Auth exception inside a tool can become `result.isError=true` rather than the intended MCP access-denied error; an ordinary hook exception can become an internal error. Use boolean queries in hooks.

```python
from orionis.support.facades import Auth
from orionis.mcp.exceptions import McpAuthorizationException


async def require_view(record):
    if not await Auth.allows("view", record):
        raise McpAuthorizationException()
    return record
```

### 3. Require authentication on the current HTTP endpoint

In the AI route file your bootstrap **already loads**, normally `routes/ai.py`, use this PAT variant. Update an existing equivalent registration rather than adding a duplicate path; retain other routes, middleware and deployment prefixes:

```python title="routes/ai.py"
"""Protect the MCP endpoint in the existing AI route file."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Mcp

Mcp.web("/mcp/reports", PrivateReportsServer).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
)
```

Explicit `.authGuard("token")` keeps this route on PAT even when the application default is JWT. Do not add `.public`: it skips automatic identity resolution. Every MCP operation at this protected endpoint, including `server/discover` and listings, requires a valid credential.

If the application already uses [JWT](/en/authentication/jwt), select this **alternative** on the same registration; use only one variant:

```python title="routes/ai.py"
"""Select the existing JWT profile for the MCP endpoint."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Mcp

Mcp.web("/mcp/reports", PrivateReportsServer).authGuard("jwt").middleware(
    AuthenticateJwtMiddleware,
)
```

Changing a route is not a request to replace the application's global `AUTH_API_GUARD`, keys, configuration or bootstrap. A disabled/incomplete JWT profile or incompatible guard/middleware is a configuration problem; fix the selected integration rather than treating it as a bad user token. Keep using the current server and its normal reload mechanism.

Do not assume that `Mcp.local()` inherits this HTTP policy. A private local handle needs its own trusted process policy, and the primitive hooks still apply.

For a separate local demonstration, register the public greeting server once. Private reports stay on the protected HTTP endpoint.

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.local("demo", DemoServer)
```

<a id="mcp-client-credentials"></a>

### 4. Send the credential on each request

Use a credential already issued by the application's authorized flow: [PAT issuance](/en/authentication/personal-access-tokens) or [JWT issuance and renewal](/en/authentication/jwt). A PAT is not a JWT; the two Bearer formats require their matching guard. Renew JWTs through the existing refresh flow and send the resulting **access** token in later MCP calls. MCP does not renew it automatically.

The optional Node helper earlier reads `MCP_ACCESS_TOKEN`. For an optional curl check, save the following body as `mcp-report-call.json`:

```json
{
  "jsonrpc": "2.0",
  "id": "auth-1",
  "method": "tools/call",
  "params": {
    "name": "report-preview",
    "arguments": {
      "label": "Daily report"
    },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

Set `MCP_URL` in the **client process** to the actual protected endpoint, including its current origin and prefix. Obtain `MCP_ACCESS_TOKEN` from your normal credential mechanism; keep its value out of checked-in files. These are client inputs, not changes to the application's `.env`.

Bash:

```bash
curl "$MCP_URL" \
  --header "Authorization: Bearer $MCP_ACCESS_TOKEN" \
  --header "Content-Type: application/json" \
  --header "Accept: application/json, text/event-stream" \
  --header "MCP-Protocol-Version: 2026-07-28" \
  --header "MCP-Method: tools/call" \
  --header "MCP-Name: report-preview" \
  --data-binary @mcp-report-call.json
```

PowerShell:

```powershell
curl.exe "$env:MCP_URL" `
  --header "Authorization: Bearer $env:MCP_ACCESS_TOKEN" `
  --header "Content-Type: application/json" `
  --header "Accept: application/json, text/event-stream" `
  --header "MCP-Protocol-Version: 2026-07-28" `
  --header "MCP-Method: tools/call" `
  --header "MCP-Name: report-preview" `
  --data-binary "@mcp-report-call.json"
```

Do not put credentials in the URL, `arguments`, `_meta` or client capabilities. Use HTTPS for a published endpoint and do not log Bearer values. Keep all required MCP headers: an `Authorization` header alone is not a valid MCP request. The Node helper rejects redirects rather than forwarding a private request to another endpoint.

In [Orionis MCP Inspector](/en/mcp/testing#inspect-an-http-server-in-the-browser), choose **Authentication → Bearer token** and paste only the credential in **Credential**; the inspector adds `Bearer `. Disconnect before changing it and reconnect afterward. It sends Bearer headers, not the WEB login cookie. For a browser client, also permit its exact MCP origin and the `Authorization` request header through HTTP CORS; a successful preflight must not require the POST's credential. Manual Bearer use does not require enabling cookie credentials.

The [MCP HTTP authorization specification](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) describes an OAuth flow. The routes above demonstrate Orionis PAT/JWT validation and explicit Bearer configuration; they do not provide OAuth discovery, consent or token endpoints. A client requiring automatic OAuth negotiation needs a compatible authorization integration; a manually accepted token does not establish that compatibility.

<a id="mcp-authentication-results"></a>

### 5. Verify authentication and authorization separately

| Check | Expected outcome for this example |
| --- | --- |
| Protected POST without a credential, or with an invalid PAT | HTTP `401`, JSON-RPC error and `WWW-Authenticate: Bearer`; do not expect an HTML login page. |
| Expired/invalid JWT access token | HTTP `401`, with `WWW-Authenticate: Bearer error="invalid_token"`. |
| More than one `Authorization` header on the JWT route, even identical | HTTP `400`, with `WWW-Authenticate: Bearer error="invalid_request"`. |
| Valid identity without `reports.read`, or without its required token scope | Listing omits tool/resource; a direct call denied by `authorize()` returns HTTP `403`, JSON-RPC `-32602` (`Access denied`). |
| `reports.read` allowed, no reviewer role | Tool/resource work; the review prompt remains hidden and denied. |
| Matching permission, scope and reviewer role | All three example components are accessible. |
| Disallowed browser `Origin` | HTTP `403` from origin policy, independently of whether the token is valid. |

`server/discover` describes the server's static capabilities and instructions; it does not execute each primitive's authorization hook. An authorized discovery response does not prove that a tool may be invoked. List and directly call the actual operation. `shouldRegister() == False` also hides an entry, but direct invocation then reports unknown/unavailable (`-32602`, HTTP `400`) rather than an authorization denial.

Each POST authenticates independently. A PAT revocation affects subsequent authentications. Revoking JWT refresh state does not immediately invalidate an access JWT: its expiration and leeway still apply. An open stream retains its original context and cached authorization snapshot; there is no per-chunk token revalidation. Renew/close connections according to your application's policy. Resource subscription hooks run again for updates, but using a cached request snapshot is not proof that revocation was rechecked. Once SSE has started, HTTP remains `200`; supported tool failures may become protocol error frames, while a subscription, disconnect or transport failure can close the stream without a final error frame.

The [native guest checks](/en/mcp/testing#mcp-private-server-tests) verify hooks and metadata isolation. They do not send a Bearer token or validate the HTTP guard: also exercise this matrix against the endpoint using the current client.

## Diagnose a query

| Symptom | Check |
| --- | --- |
| HTTP `405` | Use POST to the registered endpoint; GET and DELETE do not execute MCP operations. |
| HTTP `406` | Explicitly include both `Accept` types without assigning `q=0`. |
| HTTP `415` | Send one `Content-Type: application/json` header and a JSON body. |
| HTTP `403` for an origin | A present `Origin` must exactly match `allowed_origins`. Check whether `CORS_ALLOW_ORIGINS` overrides your configured origins. An absent origin passes the check; `[]` rejects every present origin. |
| Error `-32020` | A mirrored header is missing, duplicated, or disagrees with the body. Check version, method, and name/URI. |
| Error `-32022` | Unsupported revision: inspect `error.data.supported`. |
| Error `-32601` | An unknown method, such as `initialize` or `ping`. |
| Error `-32602` | Invalid parameters, cursor, or primitive; denied authorization can also use it with HTTP `403`. |
| HTTP `413` or `503` | Request size or active capacity exceeded. An open stream retains its slot until closed. |
| Empty `resources/list` | Check templates in `resources/templates/list` and visibility hooks. |

For limits and origins, see [STDIO and configuration](/en/mcp/stdio-and-configuration). For business errors and results, see [MCP responses](/en/mcp/responses-and-content).
