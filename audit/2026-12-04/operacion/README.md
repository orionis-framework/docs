# Operación y recuento de pruebas

Las trece suites de esta tabla se ejecutaron con el intérprete y el lock de `v1.10.3` en una exportación temporal del núcleo. La orden base fue `python -X utf8 -B reactor test --start-dir tests/<carpeta> --no-panel --verbosity 1`. La columna de aprobadas incluye las 14 de colas repetidas después con Redis. Se cotejaron los denominadores con `TestingEngine.setStartDir(...).discover().countTestCases()`. En consola, nueve resultados del componente de barras de progreso se imprimieron al final de la línea de la barra. También se contaron.

| Carpeta de tests | Casos distintos | Aprobadas | Omitidas |
| --- | ---: | ---: | ---: |
| aio | 76 | 74 | 2 |
| background | 83 | 83 | 0 |
| console | 1.528 | 1.528 | 0 |
| container | 264 | 264 | 0 |
| environment | 223 | 223 | 0 |
| failure | 191 | 191 | 0 |
| foundation | 255 | 255 | 0 |
| introspection | 792 | 792 | 0 |
| logging | 196 | 196 | 0 |
| metadata | 37 | 37 | 0 |
| queues | 170 | 170 | 0 |
| support | 1.014 | 1.014 | 0 |
| test | 199 | 199 | 0 |
| **Total** | **5.028** | **5.026** | **2** |

Las dos omisiones corresponden a `uvloop` en Windows. Las otras quince carpetas del núcleo aportaron 3.165 casos aprobados de construcción, incluido el grupo de limitación HTTP con Redis, y 1.584 de servicios de datos. En conjunto hubo **9.775 aprobadas de 9.777**, sin duplicar los reintentos. [Construcción](../build/README.md) · [Datos](../data/README.md) · [Redis](../automation/README.md)

## Pruebas complementarias del repositorio del framework

La exportación contiene cuatro archivos de pruebas en la raíz de `tests/` y tres en `tests/docs/`. En la primera comprobación con `python -m unittest`, dos pruebas de ejemplo que necesitan inyección no encontraron una aplicación arrancada y se omitieron 22 casos opcionales. Se instalaron en el entorno temporal los grupos fijados del mismo lock mediante `uv sync --frozen --all-extras --all-groups`. Se volvieron a ejecutar las cinco selecciones a través de la entrada nativa `reactor test --start-dir tests/<selección> --no-panel --verbosity 1`.

| Selección | Aprobadas | Omitidas |
| --- | ---: | ---: |
| docs | 18 | 0 |
| test_backend_lazy_imports.py | 9 | 0 |
| test_example.py | 2 | 0 |
| test_http_compare.py | 50 | 0 |
| test_naming_conventions.py | 5 | 0 |

Estas 84 pruebas incluyen la generación de referencia con Pydoctor y el material para comparar servidores. El directorio `tests/typing` contiene una fixture de tipos y el descubridor devolvió cero casos allí. Los ejemplos de typing no se contaron como pruebas unitarias. La suma de suites y pruebas complementarias es **9.859 aprobadas de 9.861**.

## Configuración y ciclo de vida

- **Entorno.** Se probaron seis valores de `PYTHON_DOTENV_DISABLED` con una ruta temporal, una variable existente, una entrada sin valor y otra con valor vacío. Se contrastaron `Env.get`, `Env.all`, `Env.reload` y el entorno del proceso. La guía distingue la lectura del archivo de la actualización de las variables.
- **Cliente HTTP.** Se extrajeron las dos tablas del manual. Los 14 nombres y valores se compararon tanto con `HttpClientConfig` como con el `BootstrapHttpClient` de la plantilla, y se probó el override de timeout.
- **Rutas y entidades.** En ambas traducciones coincidieron los 46 métodos de `Directory` con sus claves de `app.path`, los 17 grupos de `Configuration` con la clase predeterminada y los diez metadatos con sus valores y tipos exportados. [Sonda de configuración](../configuracion.py)
- **Logging.** Se extrajeron los dos bloques Python y el `.env` de cada portada de logging. En una aplicación temporal con ciclo ASGI completo, el GET devolvió `{"status":"ready"}` y el archivo diario incluyó `event=report-status-read` con nivel INFO. Se esperó la confirmación de apagado antes de retirar el archivo en Windows. En el tag, `Application.aclose` libera el uso headless adquirido con `boot`; la última vida activa cierra el logger registrado. [Sonda de logging](../logging_example.py)
- **Salud y estado.** La guía de salud nombra el método del contrato `IDefaultResponses.health(request)` usado por el kernel para la respuesta de disponibilidad. Se verificó que el estado `started` de una sesión nueva permanece falso al leer una clave ausente, pasa a verdadero con `put` y es verdadero cuando se inicializa como restaurada. [Pruebas de salud](../deployment/README.md)

[Clasificaciones de plataforma complementarias](superficie.tsv) · [Inventario consolidado](../elementos.tsv)

