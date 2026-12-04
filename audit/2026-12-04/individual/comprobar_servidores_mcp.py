"""Compile the published MCP servers and check metadata, events and extension inputs."""

import argparse
from pathlib import Path
import re
import sys
import types

import msgspec
from comprobar_valores_web import PAGES, Results
from orionis.mcp import (
    CacheHint,
    ContentAnnotations,
    Icon,
    McpExtension,
    MCP_PROTOCOL_VERSION,
    Prompt,
    Resource,
    Server,
    Tool,
    ToolCatalog,
)
from orionis.mcp.server.compiler import compile_server


def example(locale, slug, marker):
    path = PAGES / locale / (slug + ".md")
    data = path.read_text("utf-8")
    blocks = re.findall(r"^```python\n(.*?)^```", data, re.M | re.S)
    (code,) = (b for b in blocks if marker in b)
    module = types.ModuleType("documentation_" + locale + "_" + marker.split()[-1])
    sys.modules[module.__name__] = module
    exec(compile(code, str(path), "exec"), module.__dict__)
    return module


def main(output):
    r = Results()
    for locale in ("en", "es"):
        page = "mcp/servers-and-routes"
        named = example(locale, page, "class GreetInput")
        demo = compile_server(named.DemoServer)
        assert (
            set(demo.tools) == {"greet"}
            and set(demo.prompts) == {"greeting"}
            and len(demo.templates) == 1
        )
        prompt = demo.prompts["greeting"]
        assert prompt.definition is named.GreetingPrompt
        assert (
            named.GreetingPrompt.arguments[0].name == "name"
            and named.GreetingPrompt.arguments[0].required
        )
        assert (
            demo.tools["greet"].input_type is named.GreetInput
            and demo.tools["greet"].output_type is str
        )
        assert (
            named.GreetingResource.uri_template == "demo://greetings/{name}"
            and named.GreetingResource.mime_type == "text/plain"
        )
        assert (
            demo.definition is named.DemoServer
            and demo.instructions == named.DemoServer.instructions
        )
        r.add(
            Server,
            ["", "tools", "resources", "prompts", "instructions"],
            page,
            "Se compilaron las clases publicadas del servidor de saludo en EN/ES. Se recuperaron la tool greet, el prompt greeting y una plantilla de recursos; las instrucciones coincidieron con la declaración.",
        )
        r.add(
            Prompt,
            ["", "arguments"],
            "mcp/prompts",
            "El prompt del ejemplo EN/ES llegó al catálogo compilado y conservó el argumento obligatorio name.",
        )
        r.add(
            Resource,
            ["", "uri_template", "mime_type"],
            "mcp/resources",
            "El recurso bilingüe declara demo://greetings/{name} y text/plain; el compilador registró una plantilla.",
        )

        class Presentation(named.DemoServer):
            name = "sample-server"
            version = "3.1.4"
            title = "Sample title"
            description = "Probe"
            website_url = "https://example.test/"
            icons = (
                Icon(
                    src="https://example.test/logo.png", sizes=("32x32",), theme="dark"
                ),
            )
            cache = CacheHint(ttl_ms=200, scope="private")
            list_changed = True
            resource_subscriptions = True

        pub = compile_server(Presentation)
        info = msgspec.to_builtins(pub.info)
        assert (
            info["name"] == "sample-server"
            and info["version"] == "3.1.4"
            and info["title"] == "Sample title"
            and info["description"] == "Probe"
            and info["websiteUrl"] == "https://example.test/"
        )
        assert (
            tuple(info["icons"][0]["sizes"]) == ("32x32",)
            and info["icons"][0]["theme"] == "dark"
        )
        assert pub.cache.ttl_ms == 200 and pub.cache.scope == "private"
        caps = pub.capabilities
        assert (
            caps["tools"]["listChanged"]
            and caps["resources"]["subscribe"]
            and caps["resources"]["listChanged"]
        )
        r.add(
            Server,
            ["name", "version", "title", "description", "website_url", "icons"],
            page,
            "La compilación conservó nombre, versión 3.1.4, título, descripción, websiteUrl e icono oscuro de 32x32 en los metadatos de presentación.",
        )
        r.add(
            Server,
            ["cache", "list_changed", "resource_subscriptions"],
            page,
            "El catálogo compilado conservó CacheHint de 200 ms privado y anunció tools.listChanged y resources.subscribe/listChanged.",
        )

        class Annotated(named.GreetingResource):
            name = "annotated"
            uri_template = ""
            uri = "report://one"
            size = 15
            annotations = ContentAnnotations(priority=0.5)

            async def handle(self):
                return None

        class MetadataServer(Server):
            name = "metadata-server"
            resources = (Annotated,)

        annotated = msgspec.json.decode(
            bytes(compile_server(MetadataServer).resources["report://one"].metadata)
        )
        assert annotated["size"] == 15 and annotated["annotations"]["priority"] == 0.5
        r.add(
            Resource,
            ["size", "annotations"],
            "mcp/resources",
            "El recurso de URI fijo se compiló con tamaño 15 y prioridad 0.5 en sus metadatos.",
        )

        class Explicit(Tool):
            name = "explicit"
            input = named.GreetInput
            output = str

            async def handle(self, payload):
                return "yes"

        class ExplicitServer(Server):
            name = "explicit-server"
            tools = (Explicit,)

        record = compile_server(ExplicitServer).tools["explicit"]
        assert record.input_type is named.GreetInput and record.output_type is str
        r.add(
            Tool,
            ["input", "output"],
            "mcp/tools",
            "Una herramienta con atributos input y output explícitos se compiló con la clase GreetInput de la guía y str.",
        )
        catalog = example(locale, "mcp/advanced-workflows", "class CatalogServer")
        (entry,) = catalog.CatalogServer.tools
        assert isinstance(entry, ToolCatalog) and entry.tools == (
            catalog.SearchProductsTool,
        )
        assert (
            entry.search_name == "search_tools"
            and entry.execute_name == "execute_tools"
        )
        compiled_catalog = compile_server(catalog.CatalogServer)
        assert {entry.search_name, entry.execute_name}.issubset(compiled_catalog.tools)
        r.add(
            ToolCatalog,
            ["", "tools", "execute_name", "search_name"],
            "mcp/advanced-workflows",
            "Al compilar el ejemplo EN/ES, el catálogo retuvo SearchProductsTool y generó search_tools y execute_tools.",
        )
        ex = example(locale, "mcp/advanced-workflows", "class ExtendedServer")
        (ext,) = ex.ExtendedServer.extensions
        assert (
            isinstance(ext, McpExtension)
            and ext.identifier == "example.org/echo"
            and ext.capabilities == {"echo": {}}
        )
        assert (
            ext.methods[ext.identifier] is ex.echo
            and isinstance(ext.decoders[ext.identifier], msgspec.json.Decoder)
            and ext.schema_hook is None
        )
        compiled = compile_server(ex.ExtendedServer)
        assert ext in compiled.extensions
        r.add(
            McpExtension,
            ["", "identifier", "methods", "capabilities", "decoders", "schema_hook"],
            "mcp/advanced-workflows",
            "El ejemplo bilingüe compiló la extensión example.org/echo con capacidad echo, callable y Decoder correspondientes; el hook opcional fue None.",
        )
        r.add(
            Server,
            ["extensions"],
            page,
            "La extensión declarada en el ejemplo EN/ES figura con su identificador en el servidor compilado.",
        )
        assert MCP_PROTOCOL_VERSION == "2026-07-28"
        r.add(
            "orionis.mcp.protocol.constants.MCP_PROTOCOL_VERSION",
            [""],
            "mcp/http-and-clients",
            "El valor exportado por orionis.mcp es literalmente 2026-07-28 y coincide con la revisión indicada al cliente.",
        )
    r.write(output)
    print(len(r.rows), "símbolos de servidores y metadatos MCP comprobados")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
