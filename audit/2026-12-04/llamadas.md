# Entrada observada en los ejemplos de documentación

La [sonda](sonda_llamadas.py) registra `sys.monitoring.events.PY_START` en el intérprete de cada escenario. [llamadas.tsv](llamadas.tsv) contiene los nombres canónicos de 753 funciones, métodos y propiedades y sus 1.828 asociaciones con escenarios. Una asociación significa que se entró en el cuerpo Python durante esa ejecución. Incluye arranque, preparación de datos y limpieza. La unidad es el escenario completo. Las aserciones de cada ejemplo permanecen en su comprobador.

| Escenario | Símbolos distintos | Subprocesos Python sin sonda |
| --- | ---: | ---: |
| platform | 239 | 12 |
| data-en | 324 | 1 |
| data-es | 324 | 1 |
| web-en | 284 | 1 |
| web-es | 284 | 1 |
| faker | 7 | 0 |
| configuracion | 78 | 0 |
| logging-en | 144 | 0 |
| logging-es | 144 | 0 |

Cada escenario se ejecuta con el intérprete del lock de 1.10.3 en un directorio temporal. Se compara el archivo fuente del objeto de código y su `co_qualname` con las declaraciones concretas en `elementos.tsv`. Los atributos de datos, el código de terceros, los métodos que sólo existen en stubs y el despacho dinámico de los 682 nombres de Faker no producen una fila por sí mismos. Los recuentos de hijos se obtienen con el evento de auditoría `subprocess.Popen`. Los dos escenarios web ejecutan sus pruebas Reactor en un hijo cada uno. Los de datos lanzan un hijo para pruebas de referencia y platform usa nuevos intérpretes para ejemplos aislados. Sus ejecuciones internas quedan fuera del mapa.

Desde el worktree de documentación, con el repositorio Git del framework en `../framework`:

```powershell
$py = Join-Path $env:TEMP 'orionis-release-67444ea-venv/Scripts/python.exe'
& $py -X utf8 -B audit/2026-12-04/sonda_llamadas.py ../framework
```

La ejecución que produjo la tabla utilizó CPython 3.14.6 y la etiqueta `67444ea556b98819d42b33dc518e9d6279882e70`. Una segunda ejecución con una copia fija del inventario reprodujo los nueve recuentos. El TSV usa UTF-8 y separa los identificadores de escenario por espacios.
