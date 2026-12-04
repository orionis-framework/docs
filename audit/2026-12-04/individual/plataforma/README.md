# Verificación individual de plataforma

La entrada [reproducir.py](reproducir.py) genera [plataforma.tsv](../plataforma.tsv) para las 1.188 entradas de plataforma identificadas en [pendientes-iniciales.tsv](../pendientes-iniciales.tsv). Consulta el inventario [elementos.tsv](../../elementos.tsv) para resolver las declaraciones del núcleo y las páginas disponibles.

## Reproducción

Desde la raíz de documentación, usa Python 3.14 con las dependencias de Orionis 1.10.3 y una copia íntegra de la etiqueta que incluya `orionis/`, `config/` y los metadatos de instalación de la distribución. El argumento posicional es un repositorio Git del framework en el que se pueda leer el commit `67444ea556b98819d42b33dc518e9d6279882e70`. En PowerShell, sustituye las rutas de ejemplo por las de tu entorno.

```powershell
$env:PYTHONPATH = 'D:\temporal\fuente-orionis-v1.10.3'
& 'D:\temporal\venv-1.10.3\Scripts\python.exe' -X utf8 -B audit/2026-12-04/individual/plataforma/reproducir.py D:\repos\framework --output "$env:TEMP\plataforma.tsv"
```

La sonda coteja el paquete importado y sus plantillas con los objetos Git de la etiqueta. Lanza cada comprobación en un proceso nuevo, con archivos temporales y ejemplos locales. La opción `--output` permite comparar una copia. Si se omite, actualiza el TSV del repositorio. Una inserción de texto en una guía puede desplazar sus números de línea y requerir que se vuelva a ejecutar el comando.

## Alcance de los resultados

| Filas | Comprobación |
| ---: | --- |
| 288 | [introspeccion.py](introspeccion.py) ejecuta los ejemplos de ocho capítulos en sus dos idiomas. Cada edición contiene 268 bloques con aserciones. Se asocia un símbolo cuando se ejecuta el objeto de Python en un bloque que pasa, el bloque contiene su nombre y se obtiene un testigo en ambos idiomas. Una entrada puede referirse a un bloque con varias operaciones. |
| 233 | [configuracion.py](configuracion.py) construye las plantillas reales y observa las llamadas a `Env.get`. Para cada clave se comprueban por separado cuatro valores tipados. Su aceptación por una entidad concreta depende de los validadores propios de esa entidad. |
| 375 | Se construyen los campos, se leen de la instancia y se cotejan con su representación serializada. El nivel específico de default bilingüe se asigna cuando una columna de valor predeterminado contiene un literal coincidente en ambas guías. La evidencia indica cómo se tratan campos normalizados y valores de prueba. |
| 74 | Se comprueba que cada entidad es una dataclass congelada y que su representación contiene todos los campos declarados. |
| 27 | Para cada enumeración se reconstruyen los miembros por valor y se contrasta el resultado. |
| 191 | [aplicacion.py](aplicacion.py) y [componentes.py](componentes.py) ejercitan configuración de arranque, proveedores y ámbitos, utilidades de reflexión, entorno, validadores, el bucle de eventos y tareas de fondo. La columna de evidencia explica la operación y el resultado. |

[ensamblar.py](ensamblar.py) une las observaciones y coteja el conjunto de símbolos con los pendientes seleccionados. Las dos referencias de cada fila tienen el mismo capítulo y apuntan a una línea del cuerpo de la página. Algunas líneas dan el contexto del contrato. La columna `evidencia` identifica el comportamiento concreto que se probó.

