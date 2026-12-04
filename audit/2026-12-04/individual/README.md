# Verificación de las 4.504 entradas públicas pendientes

Se cotejaron las 3.088 entradas de aplicación y las 1.416 de extensión que seguían pendientes en el inventario de Orionis 1.10.3. El manifiesto conserva el símbolo, la clasificación y su declaración en el commit `67444ea556b98819d42b33dc518e9d6279882e70`. Su SHA-256 es `e1aee22743b11c47b340c5639baf0ca2f46129723d54b494ddd2efe8a52c729b`. [Manifiesto inicial](pendientes-iniciales.tsv)

El expediente de cada entrada contiene el hecho comprobado, su nivel, los dos destinos documentales y el nombre del lote que permite reproducirlo. Una referencia como `es/database/query-filters:120` indica una línea del Markdown bajo `src/content/docs`. Una referencia sin número identifica el capítulo de uso o extensión. La columna `ubicación_documental` indica esa precisión por idioma. [Expedientes individuales](verificaciones.tsv) · [Inventario completo](../elementos.tsv)

## Resultados por módulo

Las cuatro columnas de evidencia cuentan la comprobación principal de cada entrada. **Firma o estructura** abarca firmas, relaciones de implementación, declaraciones de campos, valores de clase y reexportaciones. **Prueba local** recoge un valor leído al construir un objeto, una aserción de la guía, una respuesta o un efecto ejercitado en la fixture indicada. **Suite del tag** remite a un caso aprobado y al punto donde se observó la llamada, el tipo o la aserción. **Fachada** cubre la resolución del servicio o el despacho de un miembro tipado, con el alcance de cada fila. El desglose conserva 325 comprobaciones adicionales en 292 símbolos con más de un testigo. [Recuento por nivel exacto](modulos.tsv)

| Módulo o registro | Entradas | Firma o estructura | Prueba local | Suite del tag | Fachada |
| --- | ---: | ---: | ---: | ---: | ---: |
| aio | 3 | 0 | 3 | 0 | 0 |
| auth | 200 | 136 | 24 | 40 | 0 |
| background | 6 | 0 | 6 | 0 | 0 |
| cache | 94 | 91 | 3 | 0 | 0 |
| console | 326 | 198 | 7 | 121 | 0 |
| container | 30 | 0 | 30 | 0 | 0 |
| database | 115 | 106 | 9 | 0 | 0 |
| encrypter | 6 | 5 | 1 | 0 | 0 |
| env | 233 | 0 | 233 | 0 | 0 |
| environment | 21 | 0 | 21 | 0 | 0 |
| failure | 47 | 6 | 8 | 33 | 0 |
| foundation | 590 | 0 | 590 | 0 | 0 |
| hashing | 31 | 29 | 0 | 2 | 0 |
| http | 380 | 207 | 141 | 32 | 0 |
| introspection | 305 | 0 | 305 | 0 | 0 |
| Jinja | 32 | 0 | 32 | 0 | 0 |
| localization | 51 | 44 | 3 | 4 | 0 |
| logging | 38 | 18 | 3 | 17 | 0 |
| mail | 110 | 91 | 19 | 0 | 0 |
| mcp | 143 | 14 | 127 | 2 | 0 |
| orm | 435 | 359 | 76 | 0 | 0 |
| queues | 94 | 86 | 8 | 0 | 0 |
| reactor | 32 | 0 | 32 | 0 | 0 |
| realtime | 63 | 24 | 25 | 14 | 0 |
| schemas | 91 | 6 | 84 | 1 | 0 |
| session | 28 | 28 | 0 | 0 | 0 |
| storage | 300 | 296 | 4 | 0 | 0 |
| support | 653 | 80 | 221 | 18 | 334 |
| test | 36 | 1 | 0 | 35 | 0 |
| view | 11 | 11 | 0 | 0 | 0 |
| **Total** | **4.504** | **1.836** | **2.015** | **319** | **334** |

`env` corresponde a las claves consultadas en las plantillas. `reactor` comprende argumentos posicionales registrados y `Jinja` comprende nombres del entorno de plantillas. Las clases y los contratos de esos servicios tienen sus propias entradas Python en los paquetes correspondientes.

## Evidencia y correcciones

De los 4.504 expedientes principales, 4.161 indican una línea en las dos guías, 333 remiten al capítulo en ambas y diez indican la línea en inglés y el capítulo en español. Se modificaron nueve páginas lógicas en esta pasada. Ocho recibieron cambios en las dos traducciones. En la novena se corrigió la representación de `MISSING` en español. El [comprobador de la edición generada](comprobar_html.py) busca estas correcciones en los 17 archivos HTML afectados tras construir Astro.

- **Plataforma**. Se ejecutaron las aserciones de introspección en las dos traducciones para 288 símbolos. Las plantillas consultaron 233 claves de entorno. Se construyeron 74 entidades y se comprobaron 375 campos, incluidos 117 defaults comparados con valores literales publicados en los dos idiomas. Otras sondas verificaron 27 enumeraciones y 191 comportamientos de los componentes. [Método y reproducción](plataforma/README.md) · [Filas](plataforma.tsv)
- **Datos**. El constructor de consultas añadió dos nombres de columna al plan de `whereColumn` y `orWhereColumn` con sus combinaciones AND y OR. Se corrigió el tipo de `first` en inglés y español. Se localizó la declaración de `Recipients` en `orionis.mail.entities.address` y se comprobó por identidad su reexportación desde `orionis.mail.types`. Las guías de colas documentan la llamada posicional que comparten el contrato y la implementación de `find` y `forget`, cuyas palabras clave difieren. [Correcciones y reproducción](../data/README.md) · [Filas](datos.tsv)
- **HTTP, MCP y tiempo real**. Se identificaron los contratos de extensión de petición y respuesta y el tipo de registro que admite `Request`. Se verificaron la exportación de `MCP_PROTOCOL_VERSION` y la serialización de las dimensiones y el tema de `Icon`. Los casos de tiempo real cubren, entre otros, el intercambio de frames y la correlación de respuestas RPC en una conexión local. [Filas web](web.tsv) · [Filas adicionales de autenticación](auth.tsv)
- **Fachadas y utilidades**. Se verificaron las resoluciones y el paso de argumentos por el proxy. Los servicios con ámbito de petición se enlazaron a una instancia de prueba controlada. Un doble del receptor acredita el despacho. Nueve entradas adicionales del mismo lote llegaron al transporte de prueba del cliente HTTP y comprobaron el verbo, la URL absoluta y el estado 204. `QUERY` rechazó la omisión del cuerpo y aceptó el filtro JSON. Ambas guías documentan ese requisito. La guía española de utilidades también reproduce la representación exacta `<MISSING>`, ya correcta en inglés. [Fachadas](fachadas.tsv) · [Resultados y errores observados](limites-operacion.tsv)
- **Consola, excepciones, logging y pruebas**. Los 32 argumentos posicionales se pasaron a los parsers registrados, con valor y con omisión. Otras pruebas generaron un archivo desde una plantilla, leyeron un registro escrito en disco, conservaron el traceback de una excepción y comprobaron la limpieza de la suscripción del cliente MCP. [Argumentos posicionales](posicionales.tsv) · [Contratos](contratos-operacion.tsv) · [Aserciones del núcleo](aserciones-operacion.tsv) · [Aserciones de ejemplos](valores.tsv)

El rastreo utilizó el runner Reactor de la etiqueta en 28 paquetes. Registró 23.770 asociaciones entre 2.324 símbolos y 7.196 identificadores de caso aprobado. Una llamada directa en el test puede corresponder a su preparación. Para usarla como comprobación de un resultado se contrastó además la aserción o el efecto concreto. La suite general, las pruebas de infraestructura disponibles y las integraciones externas tienen sus propios denominadores. [Rastreo por caso](casos-del-tag.tsv) · [Resultados globales y entornos pendientes](../resultados.md)

## Reproducción

Desde la raíz del worktree documental, usa el intérprete del entorno aislado instalado desde la exportación del tag con sus dependencias bloqueadas. El directorio para las trazas debe estar vacío al empezar una reproducción completa. La ruta `../framework` señala al repositorio Git que contiene la etiqueta.

```powershell
$py = Join-Path $env:TEMP 'orionis-release-67444ea-venv/Scripts/python.exe'
$dir = 'audit/2026-12-04/individual'
$trazas = Join-Path $env:TEMP ('orionis-casos-' + [guid]::NewGuid())
& $py -X utf8 -B "$dir/casos.py" --core-repo ../framework --output $trazas
foreach ($sonda in 'valores','fachadas','posicionales','contratos_operacion','aserciones_operacion','limites_operacion') {
    & $py -X utf8 -B "$dir/$sonda.py" ../framework
    if ($LASTEXITCODE -ne 0) { throw "Falló $sonda" }
}
& $py -X utf8 -B "$dir/comprobar_datos.py" ../framework
& $py -X utf8 -B "$dir/plataforma/reproducir.py" ../framework
& $py -X utf8 -B "$dir/reconstruir_web.py" ../framework --output "$dir/web.tsv"
```

La [receta web](README-web.md) explica cómo contrastar el resultado de las 991 filas en un archivo temporal. El comprobador de autenticación toma las 45 claves complementarias. Para ensamblar la evidencia guardada basta ejecutar los dos últimos comandos. El consolidado rechaza símbolos ajenos al manifiesto, duplicados dentro de un lote, referencias sin destino o líneas del frontmatter, y exige las 4.504 claves antes de escribir el resultado.

```powershell
& $py -X utf8 -B "$dir/comprobar_auth.py" ../framework
& $py -X utf8 -B "$dir/consolidar.py"
& $py -X utf8 -B audit/2026-12-04/inventario.py ../framework
```

Al cerrar este lote quedaban 36 entradas de superficie ambigua. El [corte posterior](../ambiguas/README.md) registra las decisiones sobre las 36 y las cuatro entradas de consumo del formateador. Los recorridos que requieren motores remotos, servicios de nube o despliegues distribuidos conservan sus condiciones en el [informe global](../resultados.md).

