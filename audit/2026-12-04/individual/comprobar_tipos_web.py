"""Verify the runtime type aliases of the release against their documented data shapes."""

from collections.abc import Awaitable, Callable, Mapping, Sequence, Set
from importlib import import_module
from pathlib import Path
import sys
from typing import Literal, TypeAliasType

from comprobar_valores_web import Results
from orionis.http import BaseMiddleware, Response, WebSocketMiddleware
from orionis.http.client.testing.fake import FakeResponse, Outcome
from orionis.http.client.exceptions import HttpClientException
from orionis.localization.types import TranslationMap
from orionis.mcp.protocol.content import (
    TextContent,
    ImageContent,
    AudioContent,
    EmbeddedResource,
    ResourceLink,
)
from orionis.realtime.protocol import Invoke, Completion, Cancel, Ping, Pong


def main(output):
    record = Results()

    def alias(module, name, value, slug, reason):
        actual = getattr(import_module("orionis." + module), name)
        underlying = actual.__value__ if isinstance(actual, TypeAliasType) else actual
        assert underlying == value, (module, name, underlying, value)
        record.add("orionis." + module + "." + name, [""], slug, reason)

    pairs = Mapping[str, str] | Sequence[tuple[str, str]]
    alias(
        "http.client.request",
        "Pairs",
        pairs,
        "http-client/request-data",
        "Se compararon ambas ramas del alias: mapping texto-texto o secuencia ordenada de pares texto-texto que admite nombres repetidos.",
    )
    alias(
        "http.client.request",
        "Timeouts",
        tuple[float, float, float, float],
        "http-client/runtime",
        "La expansión del alias exige cuatro floats posicionales. La guía distingue conexión, lectura, escritura y espera del pool.",
    )
    alias(
        "http.client.request",
        "Headers",
        tuple[tuple[str, str], ...],
        "http-client/testing",
        "La expansión nativa es una tupla de pares inmutables de texto que conserva orden y repeticiones.",
    )
    alias(
        "http.client.testing.fake",
        "HeaderInput",
        pairs,
        "http-client/testing",
        "El constructor de respuestas fake acepta cabeceras como mapping o secuencia de pares de cadenas según el alias.",
    )
    alias(
        "http.client.testing.fake",
        "Outcome",
        FakeResponse | HttpClientException,
        "http-client/testing",
        "La unión contiene una FakeResponse o una excepción tipada del cliente.",
    )
    alias(
        "http.client.testing.fake",
        "Fixtures",
        Mapping[tuple[str, str], Outcome | Sequence[Outcome]],
        "http-client/testing",
        "La clave anotada es (método, URL). El valor admite un solo Outcome o una secuencia.",
    )
    alias(
        "http.types",
        "HttpResponse",
        Response,
        "http/responses",
        "El valor subyacente de HttpResponse es exactamente la clase Response que emplean las acciones.",
    )
    alias(
        "http.routes.types",
        "RouteAction",
        Callable | type | list[type | str] | tuple[type, str],
        "http/routing",
        "Se compararon las cuatro variantes de RouteAction con Callable, clase, lista o tupla de controlador y método.",
    )
    middleware = type[BaseMiddleware | WebSocketMiddleware]
    alias(
        "http.routes.types",
        "MiddlewareInput",
        middleware | Sequence[middleware] | Set[middleware],
        "http/routing",
        "La anotación admite una clase de middleware HTTP/WebSocket, una secuencia o un conjunto de esas clases.",
    )
    alias(
        "http.middleware",
        "NextCallable",
        Callable[[], Awaitable["Response"]],
        "http/middleware",
        "El callable de continuación no recibe argumentos y devuelve un awaitable de Response.",
    )
    alias(
        "http.websocket_middleware",
        "WebSocketNext",
        Callable[[], Awaitable[None]],
        "realtime/routing-and-lifecycle",
        "La continuación WebSocket se invoca sin argumentos y su awaitable completa con None.",
    )
    alias(
        "localization.types",
        "TranslationMap",
        dict[str, str],
        "localization/messages-and-locales",
        "La expansión del alias para el catálogo aplanado exige claves y valores str.",
    )
    alias(
        "localization.types",
        "LocaleCache",
        dict[str, TranslationMap],
        "localization/messages-and-locales",
        "El caché mapea cada nombre de locale a un TranslationMap.",
    )
    alias(
        "localization.types",
        "MissingKeyHandler",
        Callable[[str, str], str | None],
        "localization/translating-content",
        "La función de clave ausente se anota con dos str y devuelve str o None.",
    )
    alias(
        "mcp.protocol.content",
        "ContentBlock",
        TextContent | ImageContent | AudioContent | EmbeddedResource | ResourceLink,
        "mcp/responses-and-content",
        "Se cotejaron las cinco clases concretas admitidas como bloque: texto, imagen, audio, recurso y enlace.",
    )
    alias(
        "mcp.protocol.requests",
        "RequestId",
        str | int,
        "mcp/http-and-clients",
        "La unión nativa acepta identificador de texto o entero.",
    )
    alias(
        "mcp.protocol.requests",
        "Metadata",
        dict[str, object],
        "mcp/http-and-clients",
        "El mapa de metadatos del protocolo usa claves de texto y valores de objeto.",
    )
    alias(
        "mcp.protocol.requests",
        "LoggingLevel",
        Literal[
            "debug",
            "info",
            "notice",
            "warning",
            "error",
            "critical",
            "alert",
            "emergency",
        ],
        "mcp/advanced-workflows",
        "Se contrastaron los ocho literales de nivel del protocolo, incluidos notice, alert y emergency.",
    )
    alias(
        "mcp.subscriptions.event_bus",
        "Change",
        tuple[str, str | None],
        "mcp/advanced-workflows",
        "La notificación del bus tiene dos posiciones, un método y un URI opcional.",
    )
    alias(
        "realtime.protocol",
        "ClientMessage",
        Invoke | Completion | Cancel | Ping | Pong,
        "realtime/protocol-and-streaming",
        "La unión decodificada para mensajes del cliente comprende Invoke, Completion, Cancel, Ping y Pong.",
    )
    # Type alias checks establish accepted annotations. They do not imply runtime rejection.
    record.write(output)
    print(len(record.rows), "aliases de la etiqueta comprobados")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
