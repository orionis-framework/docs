<p align="center">
  <a href="https://orionis-framework.com/">
    <img src="public/favicon.svg" alt="Orionis Framework logo" width="140" height="140" />
  </a>
</p>

<h1 align="center">Orionis Framework Documentation</h1>

<p align="center">
  Official guides, examples and reference for building with Orionis Framework.
</p>

<p align="center">
  <a href="https://github.com/orionis-framework/docs/actions/workflows/deploy.yml"><img src="https://github.com/orionis-framework/docs/actions/workflows/deploy.yml/badge.svg?branch=master" alt="Documentation deployment" /></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/license-MIT-16803d?style=flat-square" alt="MIT license" /></a>
</p>

<p align="center">
  <a href="https://docs.orionis-framework.com/en/getting-started">English documentation</a> &bull;
  <a href="https://docs.orionis-framework.com/es/getting-started">Spanish documentation</a> &bull;
  <a href="https://api.orionis-framework.com/">API reference</a> &bull;
  <a href="https://orionis-framework.com/">Website</a>
</p>

This repository maintains the **official documentation** for [Orionis Framework](https://github.com/orionis-framework/framework), an async-first, full-stack Python framework for web applications, APIs and real-time services.

Published at [docs.orionis-framework.com](https://docs.orionis-framework.com/) in English and Spanish, the manual covers installation, HTTP, realtime, MCP, the ORM, security, application services, testing and deployment. The site is built with **Astro** and **Starlight**.

The [API reference](https://api.orionis-framework.com/) is generated separately from the framework's Python docstrings.

## Local development

Use **Node.js 24 LTS** and **npm**, matching the deployment environment. Astro requires Node.js **22.23.4 or later**. Install dependencies from the committed lockfile:

```bash
git clone https://github.com/orionis-framework/docs.git
cd docs
npm ci
npm run dev
```

Open the local URL printed by Astro. Edit the Markdown guides in `src/content/docs/en/` and `src/content/docs/es/` to update the manual.

## Contributing

Corrections, clearer examples and translation improvements are welcome. Start with the [contribution guide](https://docs.orionis-framework.com/en/contribute/guide).

1. Keep the English and Spanish guides synchronized, including API signatures, examples and links.
2. When adding or moving a page, update the [page catalog](config/documentation-menu.json) and [navigation](config/documentation-navigation.json). Preserve existing page IDs and keep each page in a single navigation group.
3. Match frontmatter titles to the catalog, keep `editUrl: true`, and use absolute documentation paths with the appropriate language prefix, such as `/en/http/routing`.
4. Build the site and preview the affected pages in both languages on desktop and mobile before opening a pull request.
5. Write feature guides for an existing, configured Orionis application. Keep project creation in Installation; show where to add code and how to invoke it through the current application's routes, commands or native tests. Preserve its environment, dependency lock, bootstrap and business data. Do not create a second application or manage its event loop from a feature example. Temporary directories may isolate test resources without replacing the application's runtime.

## Checks and preview

| Command | Purpose |
| --- | --- |
| `npm ci` | Install the dependency versions recorded in the lockfile. |
| `npm audit --audit-level=low` | Check all installed dependencies for known vulnerabilities. |
| `npm run build` | Generate the static site in `dist/`, including the sitemap and search index. |
| `npx tsc --noEmit` | Check TypeScript after the build generates Astro's types. |
| `uv run --python 3.14 --script scripts/check_docs.py` | Check the guides against Orionis 1.21.0 and verify internal links in `dist/`. |
| `npm run preview` | Serve the generated site locally for review. |

Astro 7 uses the Unified Markdown processor explicitly to preserve Mermaid diagrams and responsive tables. The SVGO overrides select `css-what` 8 and `css-select` 7 with `domutils` 4.1.2 in the lockfile. Keep these overrides scoped to SVGO and review them when updating Astro.

[The documentation checker](scripts/check_docs.py) uses uv and the release pinned in the script metadata. It compares both locales with the menu, parses Python fences without executing them, checks Orionis imports and compares the native command and configuration tables with the installed package. Use `--guides-only` after the script name while editing. Run the full check after building to catch missing pages, broken fragments and duplicate IDs. When updating the release, update the pin, refresh the examples and verify both translations together.

## Repository layout

| Path | Contents |
| --- | --- |
| [src/content/docs/](src/content/docs/) | English and Spanish Markdown guides. |
| [src/pages/](src/pages/) | Custom Astro pages, including contributor listings. |
| [src/components/](src/components/), [src/plugins/](src/plugins/), [src/styles/](src/styles/), [src/utils/](src/utils/) | Shared components, Markdown processing, styles and site utilities. |
| [config/](config/) | Page catalog and navigation order. |
| [public/](public/) | Logo, images, local fonts, scripts and crawler configuration. |

## Deployment

After a push to `master`, the [GitHub Actions workflow](.github/workflows/deploy.yml) installs and audits dependencies, builds the static site, checks TypeScript, validates the generated guides against the pinned Orionis release and publishes `dist/` to **GitHub Pages**. A failed check blocks publication.

Generated output (`dist/`, `.astro/`), installed dependencies (`node_modules/`) and local environment files are excluded from version control through [.gitignore](.gitignore).

## License

Released under the [MIT license](LICENSE.txt). Bundled font licenses are available in [public/fonts/](public/fonts/).
