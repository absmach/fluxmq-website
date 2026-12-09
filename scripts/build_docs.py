#!/usr/bin/env python3
"""Static documentation builder for the FluxMQ website.

Compiles docs-src/content/ (*.md, *.mdx, meta.json) and docs-src/openapi.yaml
into static HTML under dist/docs/ plus dist/docs/search-index.json using the
exact FluxMQ website look and feel.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

import markdown
import yaml

SITE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = SITE_DIR / "docs-src" / "content"
OPENAPI_PATH = SITE_DIR / "docs-src" / "openapi.yaml"
OUT_DIR = SITE_DIR / "dist" / "docs"


def slugify(text: str) -> str:
    s = re.sub(r"<[^>]+>", "", text)
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"[\s-]+", "-", s)
    return s.strip("-") or "section"


def parse_frontmatter(raw: str) -> tuple[dict[str, Any], str]:
    if raw.startswith("---\n") or raw.startswith("---\r\n"):
        parts = re.split(r"^---\r?\n", raw, maxsplit=2, flags=re.MULTILINE)
        if len(parts) >= 3:
            fm = yaml.safe_load(parts[1]) or {}
            return fm, parts[2]
    return {}, raw


def find_doc_file(rel_slug: str) -> Path | None:
    base = SRC_DIR / rel_slug
    for ext in (".mdx", ".md"):
        p = Path(str(base) + ext)
        if p.is_file():
            return p
    return None


def collect_all_slugs() -> dict[str, Path]:
    slugs: dict[str, Path] = {}
    for p in sorted(SRC_DIR.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".mdx"):
            rel = p.relative_to(SRC_DIR).with_suffix("").as_posix()
            slugs[rel] = p
    return slugs


def build_nav_tree(dir_path: Path, rel_prefix: str, all_slugs: dict[str, Path]) -> list[dict[str, Any]]:
    meta_file = dir_path / "meta.json"
    entries: list[str] = []
    if meta_file.is_file():
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        entries = meta.get("pages", [])
    items: list[dict[str, Any]] = []
    for entry in entries:
        child_rel = f"{rel_prefix}/{entry}" if rel_prefix else entry
        child_dir = SRC_DIR / child_rel
        if child_dir.is_dir():
            child_meta_file = child_dir / "meta.json"
            title = entry.replace("-", " ").title()
            if child_meta_file.is_file():
                cm = json.loads(child_meta_file.read_text(encoding="utf-8"))
                title = cm.get("title", title)
            children = build_nav_tree(child_dir, child_rel, all_slugs)
            items.append({"type": "group", "title": title, "slug": child_rel, "children": children})
        elif child_rel in all_slugs:
            fm, _ = parse_frontmatter(all_slugs[child_rel].read_text(encoding="utf-8"))
            title = fm.get("title") or entry.replace("-", " ").title()
            if child_rel == "index":
                title = "Introduction"
            items.append({"type": "page", "title": title, "slug": child_rel})
    return items


def flatten_nav(items: list[dict[str, Any]], section: str = "Documentation") -> list[dict[str, str]]:
    flat: list[dict[str, str]] = []
    for item in items:
        if item["type"] == "page":
            flat.append({"slug": item["slug"], "title": item["title"], "section": section})
        else:
            flat.extend(flatten_nav(item["children"], item["title"]))
    return flat


def doc_url(slug: str, docs_root: str) -> str:
    if slug == "index" or slug == "":
        return docs_root
    return f"{docs_root}{slug}/"


def resolve_ref(spec: dict[str, Any], schema: Any, depth: int = 0) -> Any:
    if not isinstance(schema, dict) or depth > 6:
        return schema
    if "$ref" in schema:
        ref_path = schema["$ref"].lstrip("#/").split("/")
        cur: Any = spec
        for part in ref_path:
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return schema
        return resolve_ref(spec, cur, depth + 1)
    return schema


def sample_from_schema(spec: dict[str, Any], schema: Any, depth: int = 0) -> Any:
    schema = resolve_ref(spec, schema, depth)
    if not isinstance(schema, dict) or depth > 4:
        return {}
    if "example" in schema:
        return schema["example"]
    t = schema.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), t[0])
    if t == "object" or "properties" in schema:
        props = schema.get("properties", {})
        if props:
            return {k: sample_from_schema(spec, v, depth + 1) for k, v in list(props.items())[:14]}
        add = schema.get("additionalProperties")
        if isinstance(add, dict):
            return {"key": sample_from_schema(spec, add, depth + 1)}
        return {}
    if t == "array":
        return [sample_from_schema(spec, schema.get("items", {}), depth + 1)]
    if t == "integer":
        return 0
    if t == "number":
        return 0.0
    if t == "boolean":
        return True
    if "enum" in schema and schema["enum"]:
        return schema["enum"][0]
    return schema.get("format", "string")


def render_openapi_operations(spec: dict[str, Any], ops: list[dict[str, str]], docs_root: str, all_slugs: dict[str, Path]) -> tuple[str, list[dict[str, Any]]]:
    html_parts: list[str] = []
    toc_entries: list[dict[str, Any]] = []
    paths = spec.get("paths", {})
    for op in ops:
        path = op["path"]
        method = op["method"].lower()
        op_spec = paths.get(path, {}).get(method)
        if not op_spec:
            continue
        summary = op_spec.get("summary") or f"{method.upper()} {path}"
        hid = slugify(summary)
        toc_entries.append({"id": hid, "name": summary, "level": 2, "children": []})
        desc_md = op_spec.get("description", "")
        desc_html = render_plain_markdown(desc_md, docs_root, all_slugs)[0] if desc_md else ""

        params = op_spec.get("parameters", [])
        params_html = ""
        if params:
            rows = []
            for p in params:
                p = resolve_ref(spec, p)
                pname = html.escape(str(p.get("name", "")))
                pin = html.escape(str(p.get("in", "")))
                req = "required" if p.get("required") else "optional"
                pschema = resolve_ref(spec, p.get("schema", {}))
                ptype = html.escape(str(pschema.get("type", "string")))
                pdesc = html.escape(str(p.get("description", "")))
                rows.append(
                    f"<tr><td><code>{pname}</code></td><td class='mono'>{pin}</td>"
                    f"<td class='mono'>{ptype} · {req}</td><td>{pdesc}</td></tr>"
                )
            params_html = (
                "<h4 class='api-subhead mono'>PARAMETERS</h4>"
                "<div class='doc-table-wrap'><table><thead><tr>"
                "<th>Name</th><th>In</th><th>Type</th><th>Description</th>"
                "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
            )

        responses = op_spec.get("responses", {})
        resp_blocks = []
        for code, rspec in responses.items():
            rspec = resolve_ref(spec, rspec)
            rdesc = html.escape(str(rspec.get("description", "")))
            sample_html = ""
            content = rspec.get("content", {})
            app_json = content.get("application/json", {})
            if app_json and "schema" in app_json and str(code).startswith("2"):
                sample = sample_from_schema(spec, app_json["schema"])
                pretty = html.escape(json.dumps(sample, indent=2))
                sample_html = (
                    "<div class='doc-code'><div class='doc-code-bar mono'><span>json · 200 response schema</span>"
                    "<button type='button' class='doc-copy-btn'>Copy</button></div>"
                    f"<pre><code class='language-json'>{pretty}</code></pre></div>"
                )
            badge_cls = "is-ok" if str(code).startswith("2") else "is-err"
            resp_blocks.append(
                f"<div class='api-resp'><span class='api-status mono {badge_cls}'>{html.escape(str(code))}</span>"
                f"<span>{rdesc}</span></div>{sample_html}"
            )

        server_url = ""
        if op_spec.get("servers"):
            server_url = op_spec["servers"][0].get("url", "")
        curl_example = f"curl -s {server_url}{path}" if server_url else f"curl -s http://localhost:8082{path}"

        html_parts.append(
            f"<section class='api-endpoint' aria-labelledby='{hid}'>"
            f"<div class='api-head'><span class='api-method mono'>{method.upper()}</span>"
            f"<code class='api-path'>{html.escape(path)}</code></div>"
            f"<h2 id='{hid}'>{html.escape(summary)}</h2>"
            f"{desc_html}"
            f"<div class='doc-code'><div class='doc-code-bar mono'><span>bash</span>"
            f"<button type='button' class='doc-copy-btn'>Copy</button></div>"
            f"<pre><code class='language-bash'>{html.escape(curl_example)}</code></pre></div>"
            f"{params_html}"
            f"<h4 class='api-subhead mono'>RESPONSES</h4>"
            f"{''.join(resp_blocks)}"
            f"</section>"
        )
    return "\n".join(html_parts), toc_entries


def rewrite_href(href: str, docs_root: str, all_slugs: dict[str, Path]) -> str:
    if not href or href.startswith(("http://", "https://", "mailto:", "#")):
        return href
    path_part, _, frag = href.partition("#")
    norm = path_part.strip("/")
    if norm.startswith("docs/"):
        norm = norm[5:]
    if norm == "" and path_part.startswith("/"):
        return docs_root + (f"#{frag}" if frag else "")
    if norm in all_slugs:
        target = doc_url(norm, docs_root)
        return f"{target}#{frag}" if frag else target
    return href


def render_plain_markdown(md_text: str, docs_root: str, all_slugs: dict[str, Path]) -> tuple[str, list[dict[str, Any]], bool]:
    has_mermaid = False
    placeholders: dict[str, str] = {}

    def stash(html_snippet: str) -> str:
        key = f"FLUXMQPLACEHOLDER{len(placeholders)}END"
        placeholders[key] = html_snippet
        return f"\n\n{key}\n\n"

    # Strip JSX comments {/* ... */}
    md_text = re.sub(r"\{\s*/\*.*?\*/\s*\}", "", md_text, flags=re.DOTALL)

    # Extract <Mermaid chart="..." /> or chart={`...`}
    def repl_mermaid(m: re.Match[str]) -> str:
        nonlocal has_mermaid
        has_mermaid = True
        chart = (m.group(1) or m.group(2) or "").strip()
        return stash(f"<div class='doc-mermaid'><pre class='mermaid'>{html.escape(chart)}</pre></div>")

    md_text = re.sub(
        r'<Mermaid\s+chart=(?:"([\s\S]*?)"|\{`([\s\S]*?)`\})\s*/>',
        repl_mermaid,
        md_text,
    )

    # Extract <Callout type="...">...</Callout>
    def repl_callout(m: re.Match[str]) -> str:
        ctype = (m.group(1) or "info").lower()
        body_md = m.group(2).strip()
        inner_html, _, inner_m = render_plain_markdown(body_md, docs_root, all_slugs)
        nonlocal has_mermaid
        has_mermaid = has_mermaid or inner_m
        label = "WARNING" if ctype == "warn" else ctype.upper()
        cls = "is-warn" if ctype == "warn" else "is-info"
        return stash(
            f"<aside class='doc-callout {cls}'><span class='doc-callout-label mono'>{label}</span>"
            f"<div class='doc-callout-body'>{inner_html}</div></aside>"
        )

    md_text = re.sub(
        r'<Callout(?:\s+type="([^"]+)")?\s*>([\s\S]*?)</Callout>',
        repl_callout,
        md_text,
    )

    # Extract <Cards>...</Cards>
    def repl_cards(m: re.Match[str]) -> str:
        inner = m.group(1)
        cards_html = []
        for cm in re.finditer(r"<Card([\s\S]*?)/>", inner):
            attrs = cm.group(1)
            t = re.search(r'title="([^"]*)"', attrs)
            h = re.search(r'href="([^"]*)"', attrs)
            d = re.search(r'description="([^"]*)"', attrs)
            title = html.escape(t.group(1) if t else "")
            href = rewrite_href(h.group(1) if h else "#", docs_root, all_slugs)
            desc = html.escape(d.group(1) if d else "")
            cards_html.append(
                f"<a class='doc-card' href='{html.escape(href)}'>"
                f"<strong>{title}</strong><span>{desc}</span><i aria-hidden='true'>→</i></a>"
            )
        return stash(f"<div class='doc-cards'>{''.join(cards_html)}</div>")

    md_text = re.sub(r"<Cards>([\s\S]*?)</Cards>", repl_cards, md_text)

    md = markdown.Markdown(
        extensions=["fenced_code", "tables", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": lambda v, sep: slugify(v)}},
    )
    rendered = md.convert(md_text)

    # Restore placeholders
    for key, val in placeholders.items():
        rendered = rendered.replace(f"<p>{key}</p>", val).replace(key, val)

    # Wrap <pre><code ...> blocks with copy toolbar (skip already-wrapped .doc-mermaid / .doc-code)
    def wrap_pre(m: re.Match[str]) -> str:
        full = m.group(0)
        lang_m = re.search(r'class="language-([a-zA-Z0-9_+-]+)"', full)
        lang = lang_m.group(1) if lang_m else "text"
        if 'class="mermaid"' in full:
            return full
        return (
            f"<div class='doc-code'><div class='doc-code-bar mono'><span>{html.escape(lang)}</span>"
            f"<button type='button' class='doc-copy-btn'>Copy</button></div>{full}</div>"
        )

    rendered = re.sub(r"<pre><code[\s\S]*?</code></pre>", wrap_pre, rendered)

    # Wrap tables for responsive horizontal scroll
    rendered = re.sub(
        r"<table>([\s\S]*?)</table>",
        r"<div class='doc-table-wrap'><table>\1</table></div>",
        rendered,
    )

    # Rewrite internal doc links in href="..."
    def repl_href_attr(m: re.Match[str]) -> str:
        orig = m.group(1)
        new = rewrite_href(orig, docs_root, all_slugs)
        return f'href="{html.escape(new)}"'

    rendered = re.sub(r'href="([^"]+)"', repl_href_attr, rendered)

    # Strip leading duplicate H1 if it matches page title (we render the doc header H1)
    rendered = re.sub(r"^\s*<h1[^>]*>[\s\S]*?</h1>\s*", "", rendered, count=1)

    return rendered, getattr(md, "toc_tokens", []), has_mermaid


def render_sidebar(items: list[dict[str, Any]], active_slug: str, docs_root: str) -> str:
    parts: list[str] = []
    for item in items:
        if item["type"] == "page":
            href = doc_url(item["slug"], docs_root)
            cur = ' aria-current="page"' if item["slug"] == active_slug else ""
            parts.append(f"<a class='doc-nav-link' href='{href}'{cur}>{html.escape(item['title'])}</a>")
        else:
            children_html = render_sidebar(item["children"], active_slug, docs_root)
            parts.append(
                f"<div class='doc-nav-group'>"
                f"<div class='doc-nav-heading mono'>{html.escape(item['title'])}</div>"
                f"<div class='doc-nav-children'>{children_html}</div></div>"
            )
    return "\n".join(parts)


def flatten_toc(tokens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for tok in tokens:
        lvl = tok.get("level", 2)
        if lvl in (2, 3):
            clean_name = html.unescape(re.sub(r"<[^>]+>", "", tok["name"]))
            out.append({"id": tok["id"], "name": clean_name, "level": lvl})
        if tok.get("children"):
            out.extend(flatten_toc(tok["children"]))
    return out


def plain_text_excerpt(html_str: str) -> str:
    text = re.sub(r"<div class='doc-mermaid'>[\s\S]*?</div>", " ", html_str)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:2400]


def render_page_html(
    *,
    slug: str,
    title: str,
    description: str,
    section: str,
    body_html: str,
    sidebar_html: str,
    toc_items: list[dict[str, Any]],
    prev_page: dict[str, str] | None,
    next_page: dict[str, str] | None,
    site_root: str,
    docs_root: str,
    has_mermaid: bool,
) -> str:
    toc_html = ""
    if toc_items:
        links = "".join(
            f"<a class='doc-toc-link{' is-sub' if t['level'] == 3 else ''}' href='#{html.escape(t['id'])}'>{html.escape(t['name'])}</a>"
            for t in toc_items
        )
        toc_html = (
            "<aside class='doc-toc' aria-label='On this page'>"
            "<div class='doc-toc-title mono'>ON THIS PAGE</div>"
            f"<nav>{links}</nav></aside>"
        )

    pager_html = ""
    if prev_page or next_page:
        prev_block = (
            f"<a class='doc-pager-link' href='{doc_url(prev_page['slug'], docs_root)}'>"
            f"<span class='mono'>← PREVIOUS</span><strong>{html.escape(prev_page['title'])}</strong></a>"
            if prev_page
            else "<span></span>"
        )
        next_block = (
            f"<a class='doc-pager-link is-next' href='{doc_url(next_page['slug'], docs_root)}'>"
            f"<span class='mono'>NEXT →</span><strong>{html.escape(next_page['title'])}</strong></a>"
            if next_page
            else "<span></span>"
        )
        pager_html = f"<nav class='doc-pager' aria-label='Documentation pagination'>{prev_block}{next_block}</nav>"

    mermaid_script = (
        f'<script src="{site_root}assets/mermaid.min.js" defer></script>'
        if has_mermaid
        else ""
    )

    page_title = "FluxMQ Documentation" if slug == "index" else f"{title} — FluxMQ Docs"
    desc_attr = html.escape(description or f"{title} — FluxMQ documentation.")

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="theme-color" content="#385fd0" />
    <title>{html.escape(page_title)}</title>
    <meta name="description" content="{desc_attr}" />
    <meta property="og:title" content="{html.escape(page_title)}" />
    <meta property="og:description" content="{desc_attr}" />
    <meta property="og:type" content="article" />
    <meta property="og:site_name" content="FluxMQ" />
    <meta property="og:image" content="https://fluxmq.absmach.eu/assets/og-image.png" />
    <meta property="og:image:width" content="1200" />
    <meta property="og:image:height" content="630" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:image" content="https://fluxmq.absmach.eu/assets/og-image.png" />
    <link rel="icon" type="image/svg+xml" href="{site_root}assets/fluxmq-favicon.svg" />
    <link rel="preload" href="{site_root}assets/space-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin />
    <link rel="preload" href="{site_root}assets/inter-latin.woff2" as="font" type="font/woff2" crossorigin />
    <link rel="preload" href="{site_root}assets/jetbrains-mono-latin.woff2" as="font" type="font/woff2" crossorigin />
    <link rel="stylesheet" href="{site_root}styles.css" />
    <script>(function(){{try{{if(localStorage.getItem("fluxmq-theme")==="dark")document.documentElement.dataset.theme="dark";}}catch(e){{}}}})();</script>
    <script src="{site_root}app.js" defer></script>
    <script src="{site_root}docs-ui.js" defer></script>
    {mermaid_script}
  </head>
  <body class="docs-body" data-docs-root="{docs_root}">
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="header">
      <div class="container nav">
        <a class="brand" href="{site_root}" aria-label="FluxMQ home"
          ><img
            class="logo-light"
            src="{site_root}assets/fluxmq-wordmark.svg"
            alt="FluxMQ"
            width="158"
            height="39"
          /><img
            class="logo-dark"
            src="{site_root}assets/fluxmq-wordmark-dark.svg"
            alt="FluxMQ"
            width="158"
            height="39"
        /></a>
        <button
          class="menu-toggle"
          aria-expanded="false"
          aria-controls="navigation"
          aria-label="Open navigation"
        >
          <span></span><span></span>
        </button>
        <nav id="navigation" aria-label="Main navigation">
          <a href="{site_root}">Overview</a
          ><a href="{site_root}capabilities/">Capabilities</a
          ><a href="{site_root}security/">Security</a
          ><a href="{site_root}about/">About</a
          ><a href="{docs_root}" aria-current="page">Docs</a>
          <a class="github-link" href="https://github.com/absmach/fluxmq"
            ><svg viewBox="0 0 24 24" aria-hidden="true">
              <path
                fill="currentColor"
                d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.86c-2.78.61-3.37-1.18-3.37-1.18-.45-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.61.07-.61 1 .07 1.53 1.03 1.53 1.03.89 1.52 2.34 1.08 2.91.82.09-.65.35-1.08.64-1.33-2.22-.25-4.56-1.11-4.56-4.94 0-1.09.39-1.99 1.03-2.69-.1-.25-.45-1.27.1-2.65 0 0 .84-.27 2.75 1.03a9.58 9.58 0 0 1 5 0c1.91-1.3 2.75-1.03 2.75-1.03.55 1.38.2 2.4.1 2.65.64.7 1.03 1.6 1.03 2.69 0 3.84-2.34 4.68-4.57 4.93.36.31.68.92.68 1.85v2.76c0 .27.18.58.69.48A10 10 0 0 0 12 2Z"
              /></svg
            ><span>GitHub</span></a
          >
          <button
            type="button"
            class="theme-toggle"
            id="theme-toggle"
            aria-label="Switch to dark theme"
            aria-pressed="false"
            title="Switch to dark theme"
          >
            <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />
            </svg>
            <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41m11.32-11.32 1.41-1.41" />
            </svg>
          </button>
          <a class="button button-small" href="{site_root}#start">Get started</a>
        </nav>
      </div>
    </header>

    <div class="doc-mobile-bar">
      <div class="container doc-mobile-inner">
        <button type="button" class="doc-sidebar-toggle" id="doc-sidebar-toggle" aria-expanded="false" aria-controls="doc-sidebar">
          <span>☰</span> Docs menu
        </button>
        <span class="mono doc-mobile-crumb">{html.escape(section)}</span>
      </div>
    </div>

    <div class="container doc-shell">
      <aside class="doc-sidebar" id="doc-sidebar" aria-label="Documentation navigation">
        <div class="doc-search-wrap">
          <label class="sr-only" for="doc-search-input">Search documentation</label>
          <input
            type="search"
            id="doc-search-input"
            class="doc-search-input"
            placeholder="Search docs…  (/)"
            autocomplete="off"
          />
          <div id="doc-search-results" class="doc-search-results" hidden></div>
        </div>
        <nav class="doc-nav">{sidebar_html}</nav>
      </aside>

      <main id="main" class="doc-main">
        <header class="doc-header">
          <div class="eyebrow">{html.escape(section.upper())}</div>
          <h1>{html.escape(title)}</h1>
          {f'<p class="doc-lead">{html.escape(description)}</p>' if description else ''}
        </header>
        <article class="doc-prose">
          {body_html}
        </article>
        {pager_html}
      </main>

      {toc_html}
    </div>

    <footer class="footer">
      <div class="container footer-top">
        <a class="brand" href="{site_root}" aria-label="FluxMQ home"
          ><img
            class="logo-light"
            src="{site_root}assets/fluxmq-wordmark.svg"
            alt="FluxMQ"
            width="158"
            height="39"
          /><img
            class="logo-dark"
            src="{site_root}assets/fluxmq-wordmark-dark.svg"
            alt="FluxMQ"
            width="158"
            height="39" /></a
        ><span>Keep everything in motion.</span
        ><a href="https://www.absmach.eu">By Abstract Machines</a>
      </div>
      <div class="container footer-bottom">
        <span>Open source under Apache 2.0.</span>
        <div>
          <a href="{site_root}">Overview</a
          ><a href="{site_root}capabilities/">Capabilities</a
          ><a href="{site_root}security/">Security</a
          ><a href="{site_root}about/">About</a
          ><a href="{docs_root}" aria-current="page">Docs</a
          ><a href="https://github.com/absmach/fluxmq/blob/main/LICENSE">License</a
          ><a href="https://github.com/absmach/fluxmq">GitHub</a>
        </div>
        <a href="#">Back to top</a>
      </div>
    </footer>
  </body>
</html>
"""


def main() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    openapi_spec = yaml.safe_load(OPENAPI_PATH.read_text(encoding="utf-8"))
    all_slugs = collect_all_slugs()
    nav_tree = build_nav_tree(SRC_DIR, "", all_slugs)
    ordered_pages = flatten_nav(nav_tree)
    ordered_slug_set = {p["slug"] for p in ordered_pages}

    # Include any extra markdown files (e.g. webhooks.md, competition.md) so links never 404
    extra_pages: list[dict[str, str]] = []
    for slug, path in all_slugs.items():
        if slug not in ordered_slug_set:
            fm, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
            extra_pages.append({"slug": slug, "title": fm.get("title") or slug.split("/")[-1].replace("-", " ").title(), "section": "Documentation"})

    search_index: list[dict[str, str]] = []
    all_pages = ordered_pages + extra_pages

    for idx, pinfo in enumerate(all_pages):
        slug = pinfo["slug"]
        src_file = all_slugs[slug]
        raw = src_file.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(raw)
        title = fm.get("title") or pinfo["title"]
        description = fm.get("description") or ""
        section = pinfo["section"]

        if slug == "index":
            out_file = OUT_DIR / "index.html"
            depth = 1  # dist/docs/index.html
        else:
            out_file = OUT_DIR / slug / "index.html"
            depth = 1 + len(slug.split("/"))  # dist/docs/<a>/<b>/index.html
        out_file.parent.mkdir(parents=True, exist_ok=True)

        site_root = "../" * depth
        docs_root = "./" if depth == 1 else "../" * (depth - 1)

        # Check for OpenAPI generated MDX layout
        op_match = re.search(r"operations=\{(\[[\s\S]*?\])\}", body)
        if op_match:
            ops = json.loads(op_match.group(1))
            body_html, toc_tokens = render_openapi_operations(openapi_spec, ops, docs_root, all_slugs)
            has_mermaid = False
        else:
            body_html, toc_tokens, has_mermaid = render_plain_markdown(body, docs_root, all_slugs)

        toc_items = flatten_toc(toc_tokens)
        sidebar_html = render_sidebar(nav_tree, slug, docs_root)

        prev_page = ordered_pages[idx - 1] if idx > 0 and idx < len(ordered_pages) else None
        next_page = ordered_pages[idx + 1] if idx + 1 < len(ordered_pages) else None

        page_html = render_page_html(
            slug=slug,
            title=title,
            description=description,
            section=section,
            body_html=body_html,
            sidebar_html=sidebar_html,
            toc_items=toc_items,
            prev_page=prev_page,
            next_page=next_page,
            site_root=site_root,
            docs_root=docs_root,
            has_mermaid=has_mermaid,
        )
        out_file.write_text(page_html, encoding="utf-8")

        if slug in ordered_slug_set:
            search_index.append(
                {
                    "title": title,
                    "description": description,
                    "section": section,
                    "slug": "" if slug == "index" else f"{slug}/",
                    "text": plain_text_excerpt(body_html),
                }
            )

    (OUT_DIR / "search-index.json").write_text(
        json.dumps(search_index, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Built {len(all_pages)} documentation pages ({len(search_index)} indexed) into {OUT_DIR}")


if __name__ == "__main__":
    main()
