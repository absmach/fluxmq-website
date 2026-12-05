(() => {
  const docsRoot = document.body.dataset.docsRoot || "./";

  // 1. Mobile docs sidebar drawer
  const sidebarToggle = document.querySelector("#doc-sidebar-toggle");
  const sidebar = document.querySelector("#doc-sidebar");
  if (sidebarToggle && sidebar) {
    const closeSidebar = () => {
      sidebar.classList.remove("is-open");
      sidebarToggle.setAttribute("aria-expanded", "false");
    };
    sidebarToggle.addEventListener("click", () => {
      const open = sidebarToggle.getAttribute("aria-expanded") !== "true";
      sidebar.classList.toggle("is-open", open);
      sidebarToggle.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && sidebar.classList.contains("is-open")) {
        closeSidebar();
        sidebarToggle.focus();
      }
    });
  }

  // 2. Copy buttons on every docs code block
  document.querySelectorAll(".doc-copy-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const code = btn.closest(".doc-code")?.querySelector("code");
      if (!code) return;
      try {
        await navigator.clipboard.writeText(code.textContent || "");
        btn.textContent = "Copied!";
      } catch {
        btn.textContent = "Copy failed";
      }
      clearTimeout(btn._timer);
      btn._timer = setTimeout(() => {
        btn.textContent = "Copy";
      }, 2000);
    });
  });

  // 3. Client-side instant docs search
  const searchInput = document.querySelector("#doc-search-input");
  const searchResults = document.querySelector("#doc-search-results");
  let indexPromise;

  function loadIndex() {
    if (!indexPromise) {
      indexPromise = fetch(`${docsRoot}search-index.json`)
        .then((res) => (res.ok ? res.json() : []))
        .catch(() => []);
    }
    return indexPromise;
  }

  function renderResults(items, query) {
    if (!searchResults) return;
    if (!query) {
      searchResults.hidden = true;
      searchResults.replaceChildren();
      return;
    }
    const q = query.toLowerCase().trim();
    const terms = q.split(/\s+/).filter(Boolean);
    const scored = items
      .map((item) => {
        const title = item.title.toLowerCase();
        const desc = (item.description || "").toLowerCase();
        const body = (item.text || "").toLowerCase();
        let score = 0;
        for (const t of terms) {
          if (title.includes(t)) score += 10;
          else if (desc.includes(t)) score += 5;
          else if (body.includes(t)) score += 2;
          else return null;
        }
        return { item, score };
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .slice(0, 8);

    searchResults.replaceChildren();
    if (scored.length === 0) {
      const empty = document.createElement("div");
      empty.className = "doc-search-empty";
      empty.textContent = `No docs matching “${query}”`;
      searchResults.appendChild(empty);
    } else {
      for (const { item } of scored) {
        const a = document.createElement("a");
        a.className = "doc-search-item";
        a.href = `${docsRoot}${item.slug}`;
        const sec = document.createElement("span");
        sec.className = "mono doc-search-sec";
        sec.textContent = item.section;
        const strong = document.createElement("strong");
        strong.textContent = item.title;
        a.append(sec, strong);
        if (item.description) {
          const p = document.createElement("span");
          p.className = "doc-search-desc";
          p.textContent = item.description;
          a.appendChild(p);
        }
        searchResults.appendChild(a);
      }
    }
    searchResults.hidden = false;
  }

  if (searchInput && searchResults) {
    searchInput.addEventListener("focus", () => loadIndex());
    searchInput.addEventListener("input", async () => {
      const q = searchInput.value.trim();
      if (!q) {
        renderResults([], "");
        return;
      }
      const items = await loadIndex();
      renderResults(items, q);
    });
    document.addEventListener("keydown", (event) => {
      if (
        event.key === "/" &&
        !["INPUT", "TEXTAREA", "SELECT"].includes(
          document.activeElement?.tagName,
        )
      ) {
        event.preventDefault();
        searchInput.focus();
      } else if (event.key === "Escape" && !searchResults.hidden) {
        searchResults.hidden = true;
        searchInput.blur();
      }
    });
    document.addEventListener("click", (event) => {
      if (!event.target.closest(".doc-search-wrap")) {
        searchResults.hidden = true;
      }
    });
  }

  // 4. Right-hand TOC scroll-spy
  const tocLinks = [...document.querySelectorAll(".doc-toc-link")];
  if (tocLinks.length > 0 && "IntersectionObserver" in window) {
    const headings = tocLinks
      .map((link) => {
        const id = decodeURIComponent(link.getAttribute("href").slice(1));
        const el = document.getElementById(id);
        return el ? { el, link } : null;
      })
      .filter(Boolean);

    const setActive = (id) => {
      tocLinks.forEach((l) =>
        l.classList.toggle("is-active", l.getAttribute("href") === `#${id}`),
      );
    };
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries.find((e) => e.isIntersecting);
        if (visible) setActive(visible.target.id);
      },
      { rootMargin: "-96px 0px -70% 0px", threshold: 0 },
    );
    headings.forEach(({ el }) => observer.observe(el));
  }

  // 5. Initialize Mermaid diagrams with FluxMQ light/dark palette and re-theme live
  const mermaidNodes = [...document.querySelectorAll(".mermaid")];
  if (mermaidNodes.length > 0) {
    mermaidNodes.forEach((node) => {
      if (!node.dataset.mermaidSrc) {
        node.dataset.mermaidSrc = node.textContent || "";
      }
    });

    const renderMermaid = () => {
      if (!window.mermaid) return false;
      const isDark = document.documentElement.dataset.theme === "dark";
      const themeVariables = isDark
        ? {
            fontFamily: "Inter, system-ui, sans-serif",
            fontSize: "14px",
            darkMode: true,
            background: "#0d1527",
            primaryColor: "#17274a",
            primaryTextColor: "#eef2fb",
            primaryBorderColor: "#5c84ff",
            lineColor: "#7ea3ff",
            secondaryColor: "#121e38",
            tertiaryColor: "#0e172b",
            textColor: "#dbe6ff",
            edgeLabelBackground: "#111b30",
            clusterBkg: "#101a30",
            clusterBorder: "#2d4373",
            nodeTextColor: "#eef2fb",
            actorBkg: "#17274a",
            actorBorder: "#5c84ff",
            actorTextColor: "#eef2fb",
            signalColor: "#9bb8ff",
            signalTextColor: "#eef2fb",
          }
        : {
            fontFamily: "Inter, system-ui, sans-serif",
            fontSize: "14px",
            primaryColor: "#eef3fe",
            primaryTextColor: "#0f131f",
            primaryBorderColor: "#385fd0",
            lineColor: "#5e74a8",
            secondaryColor: "#f6f9fe",
            tertiaryColor: "#ffffff",
            edgeLabelBackground: "#ffffff",
            clusterBkg: "#f6f9fe",
            clusterBorder: "#c4d1ec",
          };

      mermaidNodes.forEach((node) => {
        node.removeAttribute("data-processed");
        node.textContent = node.dataset.mermaidSrc || "";
      });
      window.mermaid.initialize({
        startOnLoad: false,
        theme: "base",
        themeVariables,
      });
      window.mermaid.run({ querySelector: ".mermaid" });
      return true;
    };

    if (!renderMermaid()) {
      window.addEventListener("load", renderMermaid, { once: true });
    }
    window.addEventListener("fluxmq:themechange", () => {
      renderMermaid();
    });
  }
})();
