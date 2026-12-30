<p align="center">
  <a href="https://docs.orionis-framework.com/">
    <img src="https://raw.githubusercontent.com/orionis-framework/.github/main/profile/assets/orionis.jpg" width="100%" alt="Orionis Framework — Cosmo reaches for a shooting star" />
  </a>
</p>

<p align="center">
  <strong>The official Orionis Framework documentation</strong><br />
  Build Python APIs, full-stack web apps and real-time services with guides in English and Spanish.
</p>

<p align="center">
  <a href="https://docs.orionis-framework.com/en/getting-started/"><strong>English guides</strong></a> &nbsp;&nbsp;
  <a href="https://docs.orionis-framework.com/es/getting-started/"><strong>Guías en español</strong></a> &nbsp;&nbsp;
  <a href="https://api.orionis-framework.com/"><strong>API reference</strong></a> &nbsp;&nbsp;
  <a href="#local-development"><strong>Run locally</strong></a> &nbsp;&nbsp;
  <a href="#contributing"><strong>Contributing</strong></a> &nbsp;&nbsp;
  <a href="https://orionis-framework.com/"><strong>Website</strong></a>
</p>

<p align="center">
  <a href="package.json"><img src="https://img.shields.io/badge/Node.js-24-007b91?style=flat-square&amp;labelColor=152746&amp;logo=nodedotjs&amp;logoColor=white" alt="Node.js 24 for local development and deployment" /></a>
  <a href="astro.config.mjs"><img src="https://img.shields.io/badge/Astro-7-26659a?style=flat-square&amp;labelColor=152746&amp;logo=astro&amp;logoColor=white" alt="Astro 7 with Starlight" /></a>
  <a href="https://github.com/orionis-framework/docs/actions/workflows/deploy.yml"><img src="https://img.shields.io/github/actions/workflow/status/orionis-framework/docs/deploy.yml?branch=master&amp;label=Pages&amp;style=flat-square&amp;labelColor=152746" alt="Documentation checks and GitHub Pages deployment on master" /></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/License-MIT-ffce54?style=flat-square&amp;labelColor=152746" alt="MIT license" /></a>
</p>

## Learning Orionis

Start with [Installation](https://docs.orionis-framework.com/en/getting-started/installation/) or [Instalación](https://docs.orionis-framework.com/es/getting-started/installation/) to create an application. If you already have a project, open a guide below and follow the examples in your application directory.

| Build with Orionis | Guides |
| :--- | :--- |
| **HTTP routing** · Pass a typed URL parameter to a controller. | [English](https://docs.orionis-framework.com/en/http/routing/ "Routes, parameters and groups") · [Español](https://docs.orionis-framework.com/es/http/routing/ "Rutas, parámetros y grupos") |
| **OpenAPI** · Try a request in Swagger UI and compare the `200` and `422` responses. | [English](https://docs.orionis-framework.com/en/openapi/ "OpenAPI and Swagger UI") · [Español](https://docs.orionis-framework.com/es/openapi/ "OpenAPI y Swagger UI") |
| **Inertia** · Follow a Vue page from its first HTML response to JSON navigation. | [English](https://docs.orionis-framework.com/en/inertia/ "Your first Inertia.js page") · [Español](https://docs.orionis-framework.com/es/inertia/ "Primera página con Inertia.js") |
| **Reactor** · Find a command, inspect its arguments and preview a run. | [English](https://docs.orionis-framework.com/en/console/reactor/ "Reactor command explorer") · [Español](https://docs.orionis-framework.com/es/console/reactor/ "Explorador de comandos Reactor") |
| **ORM** · Query an application model from a service or controller. | [English](https://docs.orionis-framework.com/en/orm/ "Introduction to the ORM") · [Español](https://docs.orionis-framework.com/es/orm/ "Introducción al ORM") |
| **Queues** · Prevent two requests from queuing the same report. | [English](https://docs.orionis-framework.com/en/queues/jobs-and-dispatch/ "Write and dispatch jobs") · [Español](https://docs.orionis-framework.com/es/queues/jobs-and-dispatch/ "Escribir y enviar jobs") |
| **Realtime** · Choose between hubs, WebSockets and server-sent events. | [English](https://docs.orionis-framework.com/en/realtime/ "Realtime, WebSocket and SSE") · [Español](https://docs.orionis-framework.com/es/realtime/ "Realtime, WebSocket y SSE") |
| **MCP** · Expose tools, resources and prompts over HTTP or stdio. | [English](https://docs.orionis-framework.com/en/mcp/ "Introduction to MCP") · [Español](https://docs.orionis-framework.com/es/mcp/ "Introducción a MCP") |
| **Testing** · Inject services into an async test case. | [English](https://docs.orionis-framework.com/en/testing/ "Testing") · [Español](https://docs.orionis-framework.com/es/testing/ "Pruebas") |
| **Deployment** · Serve an Orionis application with Docker Compose and Caddy. | [English](https://docs.orionis-framework.com/en/deployment/docker/ "Deploy with Docker") · [Español](https://docs.orionis-framework.com/es/deployment/docker/ "Desplegar con Docker") |

For class signatures, parameters and return values, see the [API reference](https://api.orionis-framework.com/). It is generated separately from the Python docstrings in [orionis-framework/framework](https://github.com/orionis-framework/framework).

## Search the installed manual

How do you keep two requests from queuing the same report twice? From your **Python application directory**, search for `unique_id` in the manual bundled with your version of Orionis.

```bash
uv run --no-sync python -I -B -m orionis.guidelines --find unique_id --module queues
uv run --no-sync python -I -B -m orionis.guidelines --find unique_id --module queues --lang es
```

Each match includes a file path and line number. In `jobs-and-dispatch.md`, look for the example where a second dispatch returns the original job's UUID while the key is held. To read a passage in the terminal, replace the search arguments with the document path and `--lines FIRST:LAST`.

[Unique jobs](https://docs.orionis-framework.com/en/queues/jobs-and-dispatch/#unique-jobs) · [Jobs únicos](https://docs.orionis-framework.com/es/queues/jobs-and-dispatch/#jobs-unicos)

## Local development

The documentation site runs on [Astro and Starlight](astro.config.mjs). Install [Node.js](https://nodejs.org/en/download) 24 and npm to match the Pages build. The [package manifest](package.json) requires Node.js 22.23.4 or newer.

```bash
git clone https://github.com/orionis-framework/docs.git
cd docs
npm ci
npm run dev
```

Open the URL Astro prints in the terminal. By default, the introductions are available in [English](http://localhost:4321/en/getting-started) and [Spanish](http://localhost:4321/es/getting-started).

## Your first edit

Find `unique_id` in the [English introduction](src/content/docs/en/getting-started.md) and the [Spanish introduction](src/content/docs/es/getting-started.md). Try using the report example in the opening sentence of the **Queues** and **Colas** paragraphs. The page path is the same in both languages, but the language prefix and section ID change.

**English**

```md
Use [unique jobs](/en/queues/jobs-and-dispatch#unique-jobs)
to avoid queuing the same report twice.
```

**Español**

```md
Usa [jobs únicos](/es/queues/jobs-and-dispatch#jobs-unicos)
para evitar que el mismo informe entre dos veces en la cola.
```

Follow both links on the local site. Each should open the section about duplicate dispatches in the language you started with.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) for the Python checks. In a second terminal, run the guide checks from the **docs repository** while you edit.

```bash
uv run --python 3.14 --script scripts/check_docs.py --guides-only
```

The [checker](scripts/check_docs.py) compares both translations with the page catalog and checks that each pair has the same number of code blocks per language. It parses Python examples, resolves Orionis imports and checks the command and configuration tables against the pinned release without running the examples.

## Checks and preview

Before opening a pull request, build the site so Astro generates the types and HTML needed by the remaining checks.

```bash
npm audit --audit-level=low
npm run format:check
npm test
npm run build
npm run typecheck
npm run check:docs
npm run browser:install
npm run test:chromium
npm run preview
```

The full check also catches missing pages, broken internal links and duplicate HTML IDs. Preview both translations on desktop and mobile. Check the language switcher, code examples and links to specific sections.

The [Pages workflow](.github/workflows/deploy.yml) validates pull requests and pushes to `master`. Only a push or manual run on `master` publishes `dist/` with the sitemap and search index after all checks pass.

<details>
<summary><strong>Site layout and maintenance</strong></summary>

- **Guides** · [English Markdown](src/content/docs/en/) and [Spanish Markdown](src/content/docs/es/) share the same relative file paths. [Custom Astro pages](src/pages/) include the contributor listings.
- **Presentation** · [Components](src/components/), [styles](src/styles/) and [utilities](src/utils/) control the site layout. [Public assets](public/) include the logo, fonts, scripts and crawler configuration.
- **Markdown** · Astro 7 uses the Unified processor for [Mermaid diagrams](src/plugins/remark-mermaid.mjs) and [responsive tables](src/plugins/rehype-responsive-tables.mjs). Keep the overrides for `css-what` 8 and `css-select` 7 scoped to SVGO. When upgrading Astro, review those overrides and the `domutils` version in [package-lock.json](package-lock.json).
- **Orionis releases** · The checker pins the framework in its script metadata. When updating that pin, check both translations against the current API and keep release history out of guides. Use `@latest` in public npm install examples.
- **Generated files** · Keep `dist/`, `.astro/`, `node_modules/` and local environment files out of commits. See [.gitignore](.gitignore).

</details>

## Repositories

- **Core and starters** · [Framework](https://github.com/orionis-framework/framework) · [Installer](https://github.com/orionis-framework/installer) · [Application templates](https://github.com/orionis-framework/skeleton)
- **Client tools** · [Vite plugin](https://github.com/orionis-framework/plugin-vite) · [Realtime client](https://github.com/orionis-framework/realtime-client) · [MCP Inspector](https://github.com/orionis-framework/mcp-inspector)
- **Documentation and web** · [Guides](https://github.com/orionis-framework/docs) · [Website](https://github.com/orionis-framework/web)

## Contributing

For site changes, fork this repository and open a pull request against `master`. Only the owner and authorized maintainers can push directly or merge. Force pushes and deletion are blocked. Target `1.x` (or the active development line) for [framework changes](https://github.com/orionis-framework/framework/blob/1.x/.github/CONTRIBUTING.md). Include the English and Spanish page links so reviewers can compare the change.

- **Editing a guide** · Keep API signatures, examples and links in sync. Match each frontmatter title to the [page catalog](config/documentation-menu.json), keep `editUrl: true` and use site-relative links beginning with `/en/` or `/es/`.
- **Adding or moving a page** · Update the catalog and [navigation](config/documentation-navigation.json) together. Preserve existing page IDs and list each page in one navigation section. Where a section has groups, place the page in exactly one group.
- **Writing examples** · Use an existing, configured application. Show where the code belongs and how to run it through a route, command or native test. Keep project creation in the installation guide. Preserve the application's environment, lockfile, bootstrap, event loop and data. Use temporary directories for isolated test resources.
- **Public API coverage** · Show a concrete call, decorator or implemented hook for every documented method in both languages. Put the example in the method's own section when it has a heading or a signature block. For methods described in tables or inline code, include the example on the same page. The guide checker compares operation names per page against the installed Orionis package and the client reference. It checks example presence and Python syntax without executing the published snippets. Run the relevant examples separately in an isolated application before publishing.

<a href="https://orionis-framework.com/en/cosmo/"><img align="right" width="78" src="https://raw.githubusercontent.com/orionis-framework/.github/main/profile/assets/cosmo-wave.webp" alt="Meet Cosmo, the Orionis mascot" /></a>

Share an idea in [Discussions](https://github.com/orgs/orionis-framework/discussions) or [report a documentation issue](https://github.com/orionis-framework/docs/issues) with the page URL, language and the passage that needs attention.

[Contribution guide](https://docs.orionis-framework.com/en/contribute/guide/) · [Guía de contribución](https://docs.orionis-framework.com/es/contribute/guide/) · [Sponsor Orionis](https://github.com/sponsors/rmunate)

---

<p align="center">
  Created and maintained by <a href="https://github.com/rmunate">Raúl Mauricio Uñate Castro</a><br />
  Released under the <a href="LICENSE.txt">MIT license</a> · <a href="public/fonts/">Font licenses</a>
</p>
