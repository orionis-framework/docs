---
title: "Testing MCP tools in process"
description: "Test MCP servers with the real dispatcher, assert results and errors, close subscriptions, and check browser HTTP integration."
editUrl: true
lastUpdated: false
---

This chapter provides optional verification of the MCP components already integrated into your application. To test their real behavior, import the server class it publishes. The complete module below is an isolated greeting fixture you may add at `tests/integration/test_greeting_mcp.py` when that path is free; it does not replace application declarations or require an HTTP route or separate server.

The MCP client sends encoded JSON-RPC through the real dispatcher and opens a new scope for each call. It integrates the protocol and container without sockets. It does not replace testing an HTTP proxy, allowed origin, or stdio transport. The following server declaration belongs in the test module and runs through the Orionis runner.

## Examples

### Exercise a real MCP tool

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Verify greeting tools through the native MCP dispatcher."""

from orionis.mcp import McpResponse, Server, Tool
from orionis.schemas import Schema
from orionis.test import TestCase


class GreetingInput(Schema):
    """Declare the greeting input."""

    name: str


class HelloTool(Tool[GreetingInput]):
    """Return greeting content for a validated name."""

    name = "hello"

    def handle(self, payload: GreetingInput) -> McpResponse:
        """
        Build a greeting for the supplied name.

        Parameters
        ----------
        payload : GreetingInput
            Validated greeting input.

        Returns
        -------
        McpResponse
            Greeting text content.
        """
        return McpResponse.text(f"Hello, {payload.name}")


class GreetingServer(Server):
    """Publish the greeting tool and list-change capability."""

    name = "greetings"
    tools = (HelloTool,)
    list_changed = True


class TestGreetingServer(TestCase):
    """Verify the greeting server's serialized protocol results."""

    async def testHello(self) -> None:
        """
        Require a successful greeting result.

        Returns
        -------
        None
            Verify the result and its text content.
        """
        client = await self.mcp(GreetingServer)
        response = await client.tool("hello", {"name": "Ada"})
        response.assertOk()
        response.assertTextContains("Hello, Ada")
        self.assertEqual(response.notifications, ())

    async def testInvalidInput(self) -> None:
        """
        Reject an input missing the required name.

        Returns
        -------
        None
            Verify the tool error and success assertion.
        """
        client = await self.mcp(GreetingServer)
        response = await client.tool("hello", {})
        self.assertTrue(response.message["result"]["isError"])
        with self.assertRaises(AssertionError):
            response.assertOk()

    async def testUnsupportedVersion(self) -> None:
        """
        Reject an unsupported protocol revision.

        Returns
        -------
        None
            Verify the error and the supplied correlation ID.
        """
        client = await self.mcp(GreetingServer)
        response = await client.request(
            "server/discover",
            meta={"io.modelcontextprotocol/protocolVersion": "unsupported"},
            request_id="unsupported-version",
        )
        self.assertEqual(response.message["id"], "unsupported-version")
        self.assertEqual(response.message["error"]["code"], -32022)
```

## Run and interpret the test

```shell
uv run orionis tests --start-dir tests/integration --file-pattern "test_greeting_mcp.py"
```

The initial module contains three tests and should exit with code 0. Adding the subscription test below runs four. If your application defines its own command named `tests`, use `uv run orionis test` to select the built-in runner. `assertOk()` rejects JSON-RPC errors and tool results marked `isError=True`; `assertTextContains()` checks the returned text content. The example returns `McpResponse.text(...)`. For several content items or a continuation requiring client input, see [MCP responses](/en/mcp/responses-and-content) and [advanced workflows](/en/mcp/advanced-workflows). To test an existing application tool, import its real server class instead of declaring the example server and call the tool with representative input.

### Client, configuration, and assertions

Import `McpTestClient`, `McpTestResponse`, and `TestCase` from `orionis.test`. `await self.mcp(ServerClass, config=None, *, app=None)` uses the current application unless you supply another container through `app`. You can also construct `McpTestClient(container, ServerClass, config=None)` directly without a listener. It also accepts a `CompiledMcpServer` and reuses its contracts.

Omitting `config` creates `McpConfig()` with its environment defaults. It does not copy the running endpoint's configuration. Supply the same explicit configuration to verify its budgets. The client executes real application services and side effects. A call scope does not imply database rollback or singleton isolation between tests.

| Operation | Result |
| --- | --- |
| `await client.tool(name, arguments=None)` | Executes `tools/call`; omitted arguments become `{}`. |
| `await client.request(method, params=None, *, meta=None, request_id=1)` | Collects a finite exchange into `McpTestResponse`. |
| `client.stream(method, params=None, *, meta=None, request_id=1)` | Returns an async iterator. Consume it with `async for` or `anext`, without `await client.stream(...)`. |

The client adds the revision and empty capabilities in `_meta`. Use `meta` to override them for negotiation or error tests. `request_id` accepts an integer or string. Protocol failures can be returned in `response.message` rather than raised as Python exceptions.

`assertOk()` requires an object result and rejects missing results, JSON-RPC errors, and `isError=True`. `assertTextContains()` only inspects `type="text"` blocks inside a tool's `result.content`; it does not traverse resource `contents` or prompt `messages`, and does not establish success. For those operations, call `assertOk()` and assert their corresponding fields in `response.message["result"]`. Call the helpers separately: both return `None` and cannot be chained.

Read `response.message` for the last non-notification object, or `{}` if none arrived. `response.notifications` is a tuple of messages with a `method`, in wire order.

### Close a subscription in the test

Add the class below to the same module, placing its three imports at the top of the file alongside the existing imports. The server above enables `list_changed` to advertise the required capability. The test receives the initial identifier. It does not assert that the catalog changed. The deadline prevents an unbounded wait, and `aclosing` releases the producer and its scope on early exit.

```python
import asyncio
from contextlib import aclosing

from orionis.mcp.protocol.constants import SUBSCRIPTION_ID


class TestGreetingSubscription(TestCase):
    """Verify bounded subscription consumption and cleanup."""

    async def testSubscriptionId(self) -> None:
        """
        Close a subscription after receiving its identifier.

        Returns
        -------
        None
            Verify the identifier and close the owned iterator.
        """
        client = await self.mcp(GreetingServer)
        async with asyncio.timeout(5), aclosing(
            client.stream(
                "subscriptions/listen",
                {"notifications": {"toolsListChanged": True}},
                request_id="watch-tools",
            ),
        ) as messages:
            first = await anext(messages)
            self.assertEqual(first["params"]["_meta"][SUBSCRIPTION_ID], "watch-tools")
```

Reuse the same client for operations that need its in-memory event bus. Two `McpTestClient` instances do not share subscriptions. Do not use `request()` for a listen operation that stays open: it would collect the exchange until completion.

<a id="mcp-private-server-tests"></a>

## Check private-server access without HTTP

After saving the two [private report modules](/en/mcp/http-and-clients#mcp-authentication), add this complete case to your existing tests. It deliberately uses the native client's guest context; metadata claiming a user or role must not authenticate it:

```python title="tests/mcp_docs/test_private_reports_access.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify that the private MCP server rejects unauthenticated test calls."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.test import TestCase


class TestPrivateReportsAccess(TestCase):
    """Check guest rejection without pretending to authenticate over HTTP."""

    async def testGuestCatalog(self) -> None:
        """Hide protected components from an unauthenticated listing.

        Returns
        -------
        None
            Assert that the real dispatcher exposes no tool to the guest.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.request("tools/list")
        result.assertOk()
        self.assertEqual(result.message["result"]["tools"], [])

    async def testGuestCall(self) -> None:
        """Reject a direct call even when its tool name is known.

        Returns
        -------
        None
            Assert the protocol authorization error rather than a tool error.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.tool("report-preview", {"label": "Daily report"})
        self.assertEqual(result.message["error"]["code"], -32602)
        self.assertEqual(result.message["error"]["message"], "Access denied")

    async def testMetadataDoesNotAuthenticate(self) -> None:
        """Ignore client-declared identity and roles as authentication proof.

        Returns
        -------
        None
            Assert rejection even when the client claims an administrative role.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.request(
            "tools/call",
            {"name": "report-preview", "arguments": {"label": "Daily report"}},
            meta={"identity": "administrator", "roles": ["report-reviewer"]},
        )
        self.assertEqual(result.message["error"]["code"], -32602)
```

Run it from the application's root with its current environment:

```shell
uv run orionis tests --start-dir tests/mcp_docs/test_private_reports_access.py --no-panel
```

Expect three passing cases. The error assertions check JSON-RPC, not an HTTP status: `self.mcp()` opens an independent call scope and directly uses the dispatcher. It accepts no HTTP Bearer headers, cookies or browser origin and does not run route authentication middleware. To verify valid/invalid/expired PAT or JWT credentials, use the [HTTP matrix](/en/mcp/http-and-clients#mcp-authentication-results) against the actual endpoint. Positive permission/role unit tests may use explicitly trusted test fixtures, but client `_meta` is never such a fixture.

## Inspect an HTTP server in the browser

Use [Orionis MCP Inspector](https://inspector.orionis-framework.com/) to check a deployed HTTP endpoint alongside your in-process tests. The inspector runs entirely in your browser and sends requests directly to the endpoint you choose, without an intermediary proxy. It supports stateless MCP `2026-07-28`; it does not launch STDIO processes.

1. Publish your server using the [HTTP transport](/en/mcp/http-and-clients).
2. Configure MCP's `allowed_origins` to include `https://inspector.orionis-framework.com`. Core `McpConfig` defaults to an empty list. Set the environment variable shown below or configure the field in your application.
3. Configure [HTTP CORS](/en/http/middleware#http-cors) to allow the same origin, `POST`, and the headers required by your requests, including MCP headers and authentication when used. The browser handles the `OPTIONS` preflight; the server must answer it without requiring the POST's credentials.
4. Open the inspector, enter your endpoint, configure authentication if needed, and connect to discover the server's capabilities.
5. Run **Run All Safe Tests** to collect protocol and schema diagnostics, coverage, and observed request latency. This action does not automatically call tools. Execute a tool manually only after reviewing its arguments and possible effects.
6. Inspect request and response details, then export a JSON, HTML, or PDF report generated locally in the browser.

To select the inspector explicitly through the shared environment variable:

```dotenv
CORS_ALLOW_ORIGINS=["https://inspector.orionis-framework.com"]
```

This replaces the default list; include any other trusted browser origins you need. Use only the origin, without a trailing slash or `/es/` path, regardless of the inspector's language. HTTP CORS accepts `"*"`, but MCP rejects that wildcard as invalid configuration. An explicit `[]` rejects every MCP request carrying `Origin`; requests without that header remain allowed by the origin check. See [MCP configuration](/en/mcp/stdio-and-configuration) for defaults and validation.

A browser network error can indicate CORS, DNS, TLS, or another connectivity problem; it does not establish that the MCP server is invalid. A successful cURL request also does not verify CORS. Review the coverage and production readiness status: **Not Verified** means there is insufficient evidence, even if some checks passed. Browser latency includes the network and client, not only server processing.

### Check the Slim MCP starter

Run `uv run orionis mcp:list` from the application root and use the HTTP URL for your server, including its prefix. In the standard Slim MCP project, start it with `uv run orionis serve` and enter `http://127.0.0.1:8000/mcp` if that matches the address printed by the server. A browser tab sends GET and can show `405`. Connect in the Inspector and check the `server/discover` POST instead.

Select `echo`, enter `{"message":"  Hello, Orionis!  "}` in the JSON arguments, review the destination and confirm the call. In **Request Inspector**, find `tools/call` and verify that both spaces on each side survive. Open the `guide` resource at `docs://example/guide`. Try the `greeting` prompt with `{"name":"Ada"}` and expect `Greet Ada in a friendly way.`

Share a prefilled endpoint with `https://inspector.orionis-framework.com/?mcp=` followed by the URL encoded once with `encodeURIComponent`. The recipient must still connect manually. Keep credentials out of links and review exported reports for private data.

## Reference and next steps

[mcp.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/test/clients/mcp.py) · [case.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/test/cases/case.py)

[Return to the MCP index](/en/mcp) · [General testing guide](/en/testing).
