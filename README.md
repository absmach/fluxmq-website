# FluxMQ Website & Documentation

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="dist/assets/fluxmq-wordmark-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="dist/assets/fluxmq-wordmark.svg" />
    <img alt="FluxMQ" src="dist/assets/fluxmq-wordmark.svg" width="220" />
  </picture>
</p>

<p align="center">
  <strong>Product website and documentation portal for <a href="https://github.com/absmach/fluxmq">FluxMQ</a></strong> — the cloud-native, multi-protocol message broker written in Go by <a href="https://www.absmach.eu">Abstract Machines</a>.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-385fd0.svg" alt="License: Apache 2.0" /></a>
  <a href="https://github.com/absmach/fluxmq"><img src="https://img.shields.io/badge/broker-absmach%2Ffluxmq-0f172a.svg" alt="FluxMQ Repository" /></a>
</p>

---

## Overview

A zero-dependency static site built with semantic HTML, CSS, and vanilla JavaScript — no frontend bundler, no runtime CDN requests, and no external tracking. Every font (`Space Grotesk`, `Inter`, `JetBrains Mono`), protocol logo, console screenshot, and diagram renderer (`mermaid.min.js`) is hosted locally inside `dist/assets/`.

### Key Features

- **Multi-page product site**:
  - `/` — Overview, animated multi-protocol flow, single-binary architecture, interactive delivery-mode simulator (durable queues, event streams, ephemeral queues), live Svelte console showcase, and quick start.
  - `/capabilities/` — QoS 0/1/2, `$share/` shared subscriptions, 3-layer embedded storage engine (BadgerDB, append-only queue logs, embedded etcd + per-queue Raft), and Kubernetes StatefulSet clustering.
  - `/security/` — Defense-in-depth architecture, TLS/mTLS/DTLS trust boundaries, 7-row per-protocol security matrix, and [Atom](https://www.absmach.eu/products/atom) IAM & PKI integration.
  - `/about/` — Abstract Machines telecom & IoT pedigree and the [Magistrala](https://www.absmach.eu/products/magistrala) / [Atom](https://www.absmach.eu/products/atom) ecosystem.
- **Integrated Documentation Portal (`/docs/`)**:
  - 49 documentation pages compiled from Markdown/MDX sources and the FluxMQ OpenAPI specification (`docs-src/`).
  - Left navigation sidebar, right-hand scroll-spy table of contents, instant client-side search (`/` shortcut), copy buttons on every code block, and themed Mermaid diagrams.
- **Light & Dark Theme**:
  - Automatically follows OS `prefers-color-scheme` with a zero-flash pre-paint script, header toggle (`localStorage` persisted), dark brand wordmark, and live Mermaid diagram re-theming.

---

## Repository Structure

```text
.
├── dist/                       # Ready-to-deploy static site output
│   ├── index.html              # Overview landing page
│   ├── capabilities/           # Capabilities, storage & clustering page
│   ├── security/               # Security, zero-trust & Atom IAM page
│   ├── about/                  # About FluxMQ & Abstract Machines page
│   ├── docs/                   # Generated documentation portal (49 pages + search index)
│   ├── assets/                 # Local fonts, brand SVGs, protocol logos, screenshots, mermaid.min.js
│   ├── styles.css              # Design tokens, responsive layout, light & dark themes
│   ├── app.js                  # Navigation, theme switcher, delivery simulator, console & install tabs
│   └── docs-ui.js              # Docs search, sidebar drawer, copy buttons, TOC scroll-spy, Mermaid
├── docs-src/                   # Documentation source files
│   ├── content/                # Markdown/MDX docs and meta.json navigation trees
│   └── openapi.yaml            # FluxMQ Admin HTTP API OpenAPI specification
├── scripts/
│   └── build_docs.py           # Static documentation & OpenAPI page generator (Python 3)
├── package.json                # Convenience scripts (dev, build:docs, check)
└── LICENSE                     # Apache License 2.0
```

---

## Quick Start

### Prerequisites

- **Python 3** (for local preview server and docs generator; requires `pyyaml` and `markdown` when rebuilding docs)
- **Node.js** (optional, for `npm run check` syntax validation)

### Run Locally

```bash
npm run dev
```

Open [http://localhost:4185](http://localhost:4185) in your browser.

### Rebuild Documentation

Edit any Markdown/MDX file under `docs-src/content/` or update `docs-src/openapi.yaml`, then regenerate `dist/docs/`:

```bash
npm run build:docs
```

### Validate JavaScript

```bash
npm run check
```

---

## Deployment

`dist/` is a self-contained static directory with relative asset paths and can be deployed directly to any static host:

- **GitHub Pages** — publish `dist/`
- **Cloudflare Pages / Netlify / Vercel** — set publish directory to `dist` (no build command required, or `python3 scripts/build_docs.py` if rebuilding docs during CI)
- **Nginx / Caddy / S3** — serve `dist/` as static files

---

## License

Licensed under the [Apache License, Version 2.0](LICENSE).

Built with care by [Abstract Machines](https://www.absmach.eu).
