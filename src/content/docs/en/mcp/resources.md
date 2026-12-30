---
title: "Resources and URI templates"
description: "Create fixed or parameterized MCP resources, return text, JSON or bytes, and control reads, completions and subscriptions."
editUrl: true
lastUpdated: false
---

An MCP resource exposes readable content identified by a URI: documentation, a data representation or a file explicitly provided by the application. Unlike a tool, its main operation is `resources/read`. Declaring a URI does not automatically grant disk access or open an external URL.

## Generate a resource

Add the resource to a server already registered by the application. If its component module does not yet exist, this generator is optional:

```bash
uv run orionis make:mcp-resource guide
```

The `name` argument is required. The default file is `app/mcp/resources/guide_resource.py`, containing `GuideResource`. `-h`/`--help` displays help; there are no additional generation flags. The generated module has this structure:

```python
from orionis.mcp import McpResponse, Resource


class GuideResource(Resource):
    """Serve a resource chosen explicitly by the application."""

    uri = "docs://example/resource"
    description = "Application documentation."
    mime_type = "text/plain"

    async def handle(self) -> McpResponse:
        """
        Read authorized application data without deriving filesystem paths.

        Returns
        -------
        McpResponse
            Resource content with its URI and MIME type.
        """
        return McpResponse.resource(self.uri, "Resource content.", self.mime_type)
```

The initial URI is an explicit placeholder to replace. `Resource` does not interpret it as a filesystem path. The generator shares the [naming, nested-directory and existing-file rules](/en/mcp/servers-and-routes#generate-a-server-declaration).

## A fixed-URI resource

For a new, unused example module, the following class implements a fixed-URI resource. In an existing resource module, integrate its handler or choose a distinct class and URI, preserving the application's other resources and updating the selected `Server.resources` tuple.

```python
from orionis.mcp import McpResponse, Resource


class GuideResource(Resource):
    """Read application guidance from a fixed URI."""

    name = "guide"
    uri = "demo://guide"
    title = "Greeting service guide"
    description = "How to use the greeting components."
    mime_type = "text/plain"

    async def handle(self) -> McpResponse:
        """
        Read the application guidance.

        Returns
        -------
        McpResponse
            Text resource containing application guidance.
        """
        return McpResponse.resource(
            self.uri,
            "Use greet with a name; read demo://greetings/{name} for a greeting.",
            self.mime_type,
        )
```

Clients discover `demo://guide` through `resources/list` and request that complete URI with `resources/read`. `name="guide"` is the catalog identifier; reading uses the **URI**, not the name. The handler receives no URI variables because this declaration has none.

## URI templates and parameters

A template describes a resource family without listing every member. In `app/mcp/resources/greeting_resource.py`:

```python
from orionis.mcp import Completion, McpRequest, McpResponse, Resource


class GreetingResource(Resource):
    """Read a greeting from a declared URI template."""

    name = "greeting"
    uri_template = "demo://greetings/{name}"
    description = "A greeting for the name contained in the URI."
    mime_type = "text/plain"

    async def handle(self, name: str) -> McpResponse:
        """
        Read a greeting for the requested name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.

        Returns
        -------
        McpResponse
            Text resource for the requested URI.
        """
        return McpResponse.text(f"Hello, {name}!")

    def complete(self, request: McpRequest) -> Completion:
        """
        Suggest values matching the requested prefix.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        Completion
            Matching argument suggestions.
        """
        argument = request.params["argument"]
        prefix = argument["value"].casefold()
        names = ("Ada", "Alan", "Grace")
        matches = tuple(name for name in names if name.casefold().startswith(prefix))
        return Completion(values=matches)
```

`demo://greetings/Ada` produces `Hello, Ada!`. Simple variables are decoded as strings and supplied by name to `handle()`; use `name: str` in this example. Encode values when constructing a URI: `demo://greetings/caf%C3%A9` supplies `name="café"`. The decoded variable remains client input; do not use it directly as a file path or as proof of authorization.

Templates are not HTTP converters such as `{id:int}`. An `int` annotation alone does not coerce a string segment to an integer: validate and convert explicitly when your domain requires it.

`McpResponse.text()` is normalized into resource content using the requested URI and declared MIME type. You can also inject `McpRequest` for `uri`, `uri_variables` and identity context. Constructor and method services work as shown by the [component injection example](/en/mcp/tools#services-in-the-constructor-and-method).

Declare exactly **one** of `uri` or `uri_template`. A fixed URI must be absolute with a valid scheme; compilation rejects controls, invalid escapes and other forbidden characters. A resource cannot declare both a URI and a template.

### Complete a variable

The example's `complete()` responds to `completion/complete` with `{"type": "ref/resource", "uri": "demo://greetings/{name}"}` as its reference. It does not automatically receive an incomplete `name` parameter: read `request.params["argument"]`, containing the argument name and entered fragment. The example filters names by that fragment.

Return `Completion(values=(...))` or a list/tuple of strings, with at most 100 suggestions. `Completion` also accepts `total` and `hasMore`. Optional context for other arguments is at `request.params["context"]["arguments"]` when supplied by the client. References must use the literal template and an existing argument; authorization is checked before suggestions are computed. Orionis does not automatically filter by prefix or turn suggestions into a read constraint: the hook and resource policy define those rules. The [HTTP guide](/en/mcp/http-and-clients) shows the full envelope.

### Templates with RFC 6570 operators

Orionis supports RFC 6570 level 4 template expansion. Unambiguous simple expressions such as `{name}` have an automatic inverse. Operator expressions or ambiguous forms require an explicit `match(uri)` method reconstructing variables:

```python
from urllib.parse import parse_qsl, urlsplit

from orionis.mcp import McpResponse, Resource


class SearchResource(Resource):
    """Resolve a query through an explicit URI matcher."""

    uri_template = "demo://search{?q}"
    mime_type = "text/plain"

    @staticmethod
    def match(uri: str) -> dict[str, object] | None:
        """
        Extract one query argument from a search URI.

        Parameters
        ----------
        uri : str
            Complete resource URI to match.

        Returns
        -------
        dict[str, object] | None
            Declared query variable, or None when the URI does not match.
        """
        parts = urlsplit(uri)
        if (
            parts.scheme != "demo"
            or parts.netloc != "search"
            or parts.path
            or parts.fragment
        ):
            return None
        try:
            pairs = parse_qsl(parts.query, keep_blank_values=True, strict_parsing=True)
        except ValueError:
            return None
        if len(pairs) != 1 or pairs[0][0] != "q":
            return None
        return {"q": pairs[0][1]}

    async def handle(self, q: str) -> McpResponse:
        """
        Read the resource for the matched search term.

        Parameters
        ----------
        q : str
            Search term extracted from the URI.

        Returns
        -------
        McpResponse
            Text containing the requested search term.
        """
        return McpResponse.text(f"Search term: {q}")
```

`demo://search?q=routing` resolves with `q="routing"`. The matcher must be a synchronous `@staticmethod` or `@classmethod`, accept only the URI and return a mapping of declared variables or `None`. It does not use service injection. Orionis then expands the template again and requires it to match the supplied URI; a partial match is insufficient. Prefix modifiers accept only scalar values.

## Text, JSON and binary content

For JSON, declare the MIME type and return an explicit serializable resource. For example, in `app/mcp/resources/greeting_json_resource.py`:

```python
from orionis.mcp import McpRequest, McpResponse, Resource


class GreetingJsonResource(Resource):
    """Read a greeting as a JSON resource."""

    name = "greeting-json"
    uri_template = "demo://greetings-json/{name}"
    mime_type = "application/json"

    async def handle(self, name: str, request: McpRequest) -> McpResponse:
        """
        Read a greeting using the requested resource URI.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        McpResponse
            JSON resource containing the name and greeting.
        """
        assert request.uri is not None
        return McpResponse.resource(
            request.uri,
            {"name": name, "greeting": f"Hello, {name}!"},
            self.mime_type,
        )
```

The `resources/read` result uses `contents`, containing `uri`, `mimeType` and `text` with serialized JSON. This differs from a tool's `structuredContent`. `application/*+json` also selects the native JSON encoder.

Bytes are carried as Base64-encoded `blob` content:

```python
from orionis.mcp import McpResponse, Resource


class BinaryResource(Resource):
    """Read a small binary resource."""

    uri = "demo://samples/binary"
    mime_type = "application/octet-stream"

    async def handle(self) -> McpResponse:
        """
        Read the binary sample.

        Returns
        -------
        McpResponse
            Binary resource encoded as Base64 on the wire.
        """
        return McpResponse.resource(self.uri, bytes([0, 1, 2]), self.mime_type)
```

`McpResponse.resource()` accepts strings, bytes or structured values according to the MIME type. JSON produces text; MessagePack with its corresponding MIME type produces binary content. A resource must return text or binary content; tool image/audio blocks do not automatically become readable resource results. See [responses and content](/en/mcp/responses-and-content) for the variants.

## Register and query resources

For the preceding `guide_resource.py` and `greeting_resource.py` files, create `app/mcp/servers/directory_server.py`:

```python
from app.mcp.resources.greeting_resource import GreetingResource
from app.mcp.resources.guide_resource import GuideResource
from orionis.mcp import Server


class DirectoryServer(Server):
    """Publish fixed and parameterized greeting resources."""

    name = "Directory"
    resources = (GuideResource, GreetingResource)
```

In `routes/ai.py`, register that server:

```python
from app.mcp.servers.directory_server import DirectoryServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/directory", DirectoryServer)
```

You can instead add the classes to `DemoServer.resources` to retain one endpoint. Register `routes/ai.py` through `app.withRouting(ai=...)`, as explained in [servers and routes](/en/mcp/servers-and-routes). `Mcp.web()` publishes a protocol POST route; it does not create a GET route for every resource URI.

| Operation | Result |
| --- | --- |
| `resources/list` | Fixed-URI resource catalog; does not read content. |
| `resources/templates/list` | Template catalog; does not enumerate every URI that could expand. |
| `resources/read` | Content for the requested fixed or expanded URI. Exact URIs are checked before templates. |
| `completion/complete` | Variable suggestions when a template implements `complete()`. |

Listings are ordered and paginated with opaque cursors. Follow `nextCursor` until absent; a cursor belongs to its method and is not reused across catalogs. Complete JSON-RPC examples are in [HTTP and clients](/en/mcp/http-and-clients).

Merge this into the corresponding steps of your existing bootstrap, keeping the other settings and a single application creation call.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(ai="routes/ai.py")
```

## Access, errors and metadata

`shouldRegister()` and `authorize()` follow the same [tool access rules](/en/mcp/tools#visibility-and-authorization), accepting injected context and services. For example:

```python
from orionis.mcp import McpRequest, McpResponse, Resource


class PrivateGuideResource(Resource):
    """Restrict application guidance to authenticated callers."""

    uri = "demo://private-guide"
    mime_type = "text/plain"

    def authorize(self, request: McpRequest) -> bool:
        """
        Require an authenticated identity for access.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        bool
            Whether the current caller may access the primitive.
        """
        return request.identity is not None

    async def handle(self) -> McpResponse:
        """
        Read guidance after authorization succeeds.

        Returns
        -------
        McpResponse
            Text containing authenticated application guidance.
        """
        return McpResponse.text("Authenticated application guidance.")
```

Reading a URI requires authorization for the specific content; knowing its identifier does not grant access. During listing there is no concrete expanded URI, so do not assume `request.uri_variables` already contains read parameters.

An unknown or malformed URI produces a protocol error. Unexpected handler failures are reported and return a sanitized internal error. Tool `isError` results are not the resource-read contract.

Besides `uri` or `uri_template`, you can declare `name`, `title`, `description`, `icons`, `meta`, `cache`, `mime_type`, `size` and `annotations`. `size` must be a nonnegative integer; it is metadata, not an automatic read limit. `ContentAnnotations` accepts `audience`, `priority` between 0 and 1, and `last_modified`. Exact URIs and templates share unique names within a server; templates with detectably identical inverse patterns are also rejected during compilation.

For effective permissions rather than identity alone, use the [shared MCP access policy](/en/mcp/http-and-clients#mcp-component-authorization) from the resource's `authorize()` hook. It protects listings and direct access; completion also checks access before computing suggestions. A collection/template listing has no selected record, so keep per-record checks in the validated read flow. Knowing a URI or setting `uri_variables` in a client request does not grant access. Keep identity-dependent results private in cache hints.

## Changes and subscriptions

To advertise changes, explicitly configure the server:

```python

class DirectoryServer(Server):
    """Publish fixed and parameterized greeting resources."""

    name = "Directory"
    resources = (GuideResource, GreetingResource)
    list_changed = True
    resource_subscriptions = True
```

This fragment replaces the earlier class while retaining its imports. After committing a data change, your application operation can publish the updated URI:

```python
from urllib.parse import quote

from app.mcp.servers.directory_server import DirectoryServer
from orionis.support.facades import Mcp


async def publish_greeting_change(name: str) -> None:
    """
    Notify listeners after a greeting changes.

    Parameters
    ----------
    name : str
        Name supplied by the client or extracted from the resource URI.

    Returns
    -------
    None
        Publish the notification without changing the resource.
    """
    uri = f"demo://greetings/{quote(name, safe='')}"
    await Mcp.resourceUpdated(DirectoryServer, uri)
```

`Mcp.resourceUpdated()` notifies; it neither changes the resource nor sends its new content. Use `await Mcp.resourcesChanged(DirectoryServer)` for catalog changes. The server must already be registered. There is no automatic filesystem or database observation.

Clients use `subscriptions/listen` with `notifications.resourceSubscriptions` and appropriate capabilities, not the historical `resources/subscribe` or `resources/unsubscribe` methods. The listener connection carries notifications and closing it ends that listener; in-memory events belong to the current worker. See [advanced workflows](/en/mcp/advanced-workflows) for filters, cancellation and limits.

```python
from app.mcp.servers.directory_server import DirectoryServer
from orionis.support.facades import Mcp


async def notify_catalog():
    await Mcp.resourcesChanged(DirectoryServer)
```

## Build a reusable prompt

Prompts have a separate [generation, arguments, messages and completions guide](/en/mcp/prompts). They are registered in `Server.prompts` and requested through `prompts/get`; they are not URI resources.
