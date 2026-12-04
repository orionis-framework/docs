# Ejemplos web que usan formatos distintos de Python

La selección comprende 377 bloques por idioma. En ambos idiomas se ejecutaron 367 y se verificaron 10 declaraciones. El programa obtiene cada literal y su hash del archivo Markdown vigente, crea un proyecto de consumo y arranca el servidor HTTP del tag 1.10.3 en un puerto libre de loopback. El cliente de tiempo real proviene del tag v1.0.1 del repositorio hermano `realtime-client`.

```powershell
& $pythonDelEntornoDelTag -X utf8 -B audit/2026-12-04/otros/web.py ../framework
```

El ejecutable requiere las dependencias bloqueadas del framework, Git, curl, uv, Node 22, npm, TypeScript instalado en la documentación y Chromium de Playwright. Los registros y el proyecto de consumo residen en un directorio temporal. El programa resuelve las credenciales de ejemplo en la base SQLite de ese proyecto. Para repetir un grupo se puede pasar `--groups json,templates,client` o `--groups shell` y asignar su propia ruta con `--output`. `--retry ARCHIVO` restringe una repetición a los estados parcial y bloqueado de un TSV con las mismas seis columnas.

| Grupo | Qué comprueba |
| --- | --- |
| JSON | La estructura del bloque y, según el propósito, el resultado de validar la solicitud en el controlador, traducir el catálogo, decodificar el frame o intercambiar mensajes MCP. Los archivos de configuración de clientes externos se contrastan como declaraciones. |
| HTML y Jinja | La plantilla literal se guarda en el proyecto y se solicita por HTTP. Las comprobaciones usan el contenido renderizado, el contexto y las ramas descritas en la fila. Chromium además interactúa con el chat y la barra de progreso SSE. |
| JavaScript y TypeScript | Los módulos de MCP se ejecutan en Node. Los ejemplos del cliente realtime se cargan como módulos ES en Chromium o Node y se conectan al controlador local. TypeScript usa las declaraciones del paquete. Los prerrequisitos de los fragmentos se insertan antes del literal y las observaciones después. |
| Comandos | curl conserva sus argumentos y usa un destino de loopback con el mismo encabezado Host. El runner comprueba códigos, cuerpos, archivos y cabeceras según el caso. Los generadores y migraciones usan proyectos y bases temporales. Las integraciones del catálogo consultan una respuesta de `Http.fake` con el origen HTTPS configurado. npm instala el paquete desde un registro local con los bytes del tag. |

Los datos, efectos secundarios y recursos usados como prerrequisitos son específicos de cada prueba. La columna de condición identifica los pasos pendientes cuando la observación cubre solo una parte del ejemplo.

Las pasadas por grupo se pueden reunir con `web_combinar.py ARCHIVO_1 ARCHIVO_2 --require-complete`. La herramienta contrasta los hashes actuales, exige todos los ordinales web y conserva la observación de la última repetición para cada bloque.

## Despliegue Windows

`windows.py DIRECTORIO_DE_CACHE --blank RUTA_BLANK_1_10_3` reproduce las filas complementarias de `windows.tsv`. Para el bloque 3, copia el manifiesto y el lock de la edición Blank y ejecuta el PowerShell con un `uv.exe` local. El intérprete administrado, su enlace, el entorno virtual y la caché residen en directorios temporales. `UV_PYTHON_NO_REGISTRY=1` y `UV_PYTHON_INSTALL_REGISTRY=false` aíslan el registro. [Variables de entorno de uv](https://docs.astral.sh/uv/reference/environment/#uv_python_install_registry)

El programa descarga el binario NET461 de WinSW 2.12.0 con el comando de cada idioma. Comprueba el ZIP de Caddy 2.10.2 contra el SHA-512 de su publicación y ejecuta un proxy privado para observar el efecto de una recarga. Las DACL se construyen en memoria y el caso `stopwait` utiliza un identificador de servicio efímero sin registrar. [WinSW 2.12.0](https://github.com/winsw/winsw/releases/tag/v2.12.0) · [Caddy 2.10.2](https://github.com/caddyserver/caddy/releases/tag/v2.10.2)
