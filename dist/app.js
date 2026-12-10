const menuButton = document.querySelector(".menu-toggle");
const navigation = document.querySelector("#navigation");

// Theme switcher (light by default, persisted in localStorage)
(() => {
  const STORAGE_KEY = "fluxmq-theme";
  const root = document.documentElement;
  const toggleBtn = document.querySelector("#theme-toggle");

  const applyTheme = (theme, persist = false) => {
    const isDark = theme === "dark";
    if (isDark) root.dataset.theme = "dark";
    else delete root.dataset.theme;

    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute("content", isDark ? "#090e1a" : "#385fd0");

    if (toggleBtn) {
      toggleBtn.setAttribute("aria-pressed", String(isDark));
      toggleBtn.setAttribute(
        "aria-label",
        isDark ? "Switch to light theme" : "Switch to dark theme",
      );
      toggleBtn.setAttribute(
        "title",
        isDark ? "Switch to light theme" : "Switch to dark theme",
      );
    }
    if (persist) {
      try {
        localStorage.setItem(STORAGE_KEY, theme);
      } catch {}
    }
    window.dispatchEvent(
      new CustomEvent("fluxmq:themechange", { detail: { theme } }),
    );
  };

  let saved = null;
  try {
    saved = localStorage.getItem(STORAGE_KEY);
  } catch {}
  applyTheme(saved === "dark" ? "dark" : "light", false);

  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next, true);
    });
  }
})();
if (menuButton && navigation) {
  function closeMenu() {
    navigation.classList.remove("is-open");
    menuButton.setAttribute("aria-expanded", "false");
    menuButton.setAttribute("aria-label", "Open navigation");
  }
  menuButton.addEventListener("click", () => {
    const open = menuButton.getAttribute("aria-expanded") !== "true";
    navigation.classList.toggle("is-open", open);
    menuButton.setAttribute("aria-expanded", String(open));
    menuButton.setAttribute(
      "aria-label",
      open ? "Close navigation" : "Open navigation",
    );
  });
  navigation
    .querySelectorAll("a")
    .forEach((link) => link.addEventListener("click", closeMenu));
  document.addEventListener("keydown", (event) => {
    if (
      event.key === "Escape" &&
      menuButton.getAttribute("aria-expanded") === "true"
    ) {
      closeMenu();
      menuButton.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".header")) closeMenu();
  });
}

const motionButton = document.querySelector("#motion-toggle");
const flowVisual = document.querySelector(".flow-visual");
if (motionButton && flowVisual) {
  motionButton.addEventListener("click", () => {
    const paused = flowVisual.classList.toggle("motion-paused");
    const scene = flowVisual.querySelector(".motion-svg");
    if (scene) paused ? scene.pauseAnimations() : scene.unpauseAnimations();
    motionButton.setAttribute("aria-pressed", String(paused));
    motionButton.setAttribute(
      "aria-label",
      paused ? "Play animation" : "Pause animation",
    );
    motionButton
      .querySelector("path")
      .setAttribute("d", paused ? "M7 5l7 5-7 5Z" : "M7 5v10M13 5v10");
  });
}

const modes = {
  durable: {
    label: "PERSIST. PROCESS. ACKNOWLEDGE.",
    title: "Put your work\nin reliable hands.",
    description:
      "Persist messages to a durable log. Distribute work across consumer groups, acknowledge completed jobs, and retry when processing fails.",
    features: [
      "Persistent storage with ack / nack / reject",
      "Consumer groups and pending-entry tracking",
      "Redelivery with backoff and retry limits",
    ],
    link: "Explore durable queues",
    path: "messaging/durable-queues/",
    topic: "$queue/orders",
    consumers: ["worker-a", "worker-b"],
    event: "Message processed. Acknowledgment received.",
    note: "Unacknowledged work remains tracked for redelivery.",
  },
  stream: {
    label: "APPEND. READ. REPLAY.",
    title: "Keep the story.\nRead it again.",
    description:
      "Write events to an immutable, append-only log. Give each consumer group its own cursor, and replay history by seeking to an offset or timestamp.",
    features: [
      "Independent cursors for consumer groups",
      "Replay by offset or timestamp",
      "Retention by time, size, or message count",
    ],
    link: "Explore event streams",
    path: "concepts/queues/#stream-queue",
    topic: "$queue/events",
    consumers: ["analytics", "audit-log"],
    event: "Offset committed. Event retained for replay.",
    note: "Acknowledgment checkpoints a cursor; it does not delete the event.",
  },
  ephemeral: {
    label: "CONNECT. DELIVER. MOVE ON.",
    title: "Live in\nthe moment.",
    description:
      "Deliver transient messages through an in-memory queue. A lightweight, best-effort option for data that does not need persistence or replay.",
    features: [
      "In-memory, best-effort delivery",
      "No disk persistence or historical replay",
      "Useful for transient data and development",
    ],
    link: "Explore ephemeral queues",
    path: "concepts/queues/#ephemeral-queue",
    topic: "$queue/live",
    consumers: ["dashboard", "live-view"],
    event: "Message delivered. No acknowledgment needed.",
    note: "Messages are not persisted and are lost on broker restart.",
  },
};
function bindTabs(selector, onSelect) {
  const tabs = [...document.querySelectorAll(selector)];
  const select = (tab) => {
    tabs.forEach((item) => {
      item.setAttribute("aria-selected", String(item === tab));
      item.tabIndex = item === tab ? 0 : -1;
    });
    onSelect(tab);
  };
  tabs.forEach((tab, index) => {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (event) => {
      let next;
      if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
      else if (event.key === "ArrowLeft")
        next = (index - 1 + tabs.length) % tabs.length;
      else if (event.key === "Home") next = 0;
      else if (event.key === "End") next = tabs.length - 1;
      else return;
      event.preventDefault();
      select(tabs[next]);
      tabs[next].focus();
    });
  });
}
let activeMode = "durable";
let demoPaused = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
let demoInView = true;
let demoStep = 0;
let demoTimer;
let ephemeralClearTimer;

const deliveryDemo = document.querySelector(".delivery-demo");
const messageTrack = document.querySelector("#message-track");
const consumerCardA = document.querySelector("#consumer-card-a");
const consumerCardB = document.querySelector("#consumer-card-b");
const demoEventBar = document.querySelector("#demo-event-bar");
const demoEventText = document.querySelector("#demo-event");
const demoToggle = document.querySelector("#demo-motion-toggle");

function triggerPulse(classes) {
  if (!deliveryDemo || demoPaused) return;
  deliveryDemo.classList.remove("pulse-a", "pulse-b");
  void deliveryDemo.offsetWidth;
  classes.forEach((cls) => deliveryDemo.classList.add(cls));
}

function flashEvent(text) {
  if (demoEventText) demoEventText.textContent = text;
  if (!demoEventBar || demoPaused) return;
  demoEventBar.classList.add("is-flash");
  setTimeout(() => demoEventBar.classList.remove("is-flash"), 450);
}

function renderDemoFrame(animate) {
  if (!deliveryDemo || !messageTrack) return;
  const slots = [...messageTrack.querySelectorAll(".message")];
  clearTimeout(ephemeralClearTimer);
  deliveryDemo.dataset.mode = activeMode;
  consumerCardA?.classList.remove("is-active", "is-active-b");
  consumerCardB?.classList.remove("is-active", "is-active-b");

  if (activeMode === "durable") {
    const idx = demoStep % slots.length;
    const toA = idx % 2 === 0;
    slots.forEach((slot, i) => {
      slot.className = "message";
      if (i < idx) {
        slot.classList.add("is-acked");
        slot.textContent = "✓";
      } else if (i === idx) {
        slot.classList.add("accent");
        slot.textContent = "{ }";
      } else if (i === slots.length - 1 && idx < slots.length - 2) {
        slot.classList.add("faded");
        slot.textContent = "{ }";
      } else {
        slot.textContent = "{ }";
      }
    });
    (toA ? consumerCardA : consumerCardB)?.classList.add("is-active");
    if (animate) {
      triggerPulse([toA ? "pulse-a" : "pulse-b"]);
      flashEvent(
        `Delivered to ${toA ? "worker-a" : "worker-b"} · ACK received.`,
      );
    } else {
      if (demoEventText) demoEventText.textContent = modes.durable.event;
    }
  } else if (activeMode === "stream") {
    const cursorA = (demoStep + 3) % slots.length;
    const cursorB = Math.floor(demoStep / 2) % slots.length;
    slots.forEach((slot, i) => {
      slot.className = "message";
      slot.textContent = `#${i + 1}`;
      if (i === cursorA && i === cursorB) {
        slot.classList.add("cursor-both");
      } else if (i === cursorA) {
        slot.classList.add("accent");
      } else if (i === cursorB) {
        slot.classList.add("cursor-b");
      }
    });
    consumerCardA?.classList.add("is-active");
    consumerCardB?.classList.add("is-active-b");
    if (animate) {
      triggerPulse(demoStep % 2 === 0 ? ["pulse-a", "pulse-b"] : ["pulse-a"]);
      flashEvent(
        `analytics @ #${cursorA + 1} · audit-log replaying #${cursorB + 1}.`,
      );
    } else {
      if (demoEventText) demoEventText.textContent = modes.stream.event;
    }
  } else {
    const hot = demoStep % 2 === 0 ? 2 : 3;
    slots.forEach((slot, i) => {
      slot.className = "message faded";
      slot.textContent = "·";
      if (i === hot) {
        slot.className = "message is-live-flash";
        slot.textContent = "{ }";
      }
    });
    consumerCardA?.classList.add("is-active");
    consumerCardB?.classList.add("is-active");
    if (animate) {
      triggerPulse(["pulse-a", "pulse-b"]);
      flashEvent("Live frame fanned out to dashboard & live-view.");
      ephemeralClearTimer = setTimeout(() => {
        if (activeMode !== "ephemeral") return;
        slots.forEach((slot) => {
          slot.className = "message faded";
          slot.textContent = "·";
        });
        consumerCardA?.classList.remove("is-active");
        consumerCardB?.classList.remove("is-active");
      }, 950);
    } else {
      if (demoEventText) demoEventText.textContent = modes.ephemeral.event;
    }
  }
}

function stopDemoLoop() {
  clearInterval(demoTimer);
  demoTimer = undefined;
}

function startDemoLoop() {
  stopDemoLoop();
  if (!deliveryDemo || demoPaused || !demoInView) return;
  demoTimer = setInterval(() => {
    demoStep += 1;
    renderDemoFrame(true);
  }, 1900);
}

if (deliveryDemo) {
  renderDemoFrame(false);
  if (demoToggle) {
    demoToggle.addEventListener("click", () => {
      demoPaused = !demoPaused;
      deliveryDemo.classList.toggle("demo-paused", demoPaused);
      demoToggle.setAttribute("aria-pressed", String(demoPaused));
      demoToggle.setAttribute(
        "aria-label",
        demoPaused ? "Play delivery simulation" : "Pause delivery simulation",
      );
      demoToggle
        .querySelector("path")
        .setAttribute("d", demoPaused ? "M7 5l7 5-7 5Z" : "M7 5v10M13 5v10");
      if (demoPaused) stopDemoLoop();
      else {
        demoStep += 1;
        renderDemoFrame(true);
        startDemoLoop();
      }
    });
  }
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        demoInView = entries.some((entry) => entry.isIntersecting);
        if (demoInView) startDemoLoop();
        else stopDemoLoop();
      },
      { threshold: 0.2 },
    );
    observer.observe(deliveryDemo);
  } else {
    startDemoLoop();
  }
}

bindTabs('.delivery-tabs [role="tab"]', (tab) => {
  activeMode = tab.dataset.mode;
  const mode = modes[activeMode];
  document
    .querySelector("#delivery-panel")
    .setAttribute("aria-labelledby", tab.id);
  document.querySelector("#mode-label").textContent = mode.label;
  const title = document.querySelector("#mode-title");
  title.replaceChildren(
    ...mode.title
      .split("\n")
      .flatMap((line, index) =>
        index
          ? [document.createElement("br"), document.createTextNode(line)]
          : [document.createTextNode(line)],
      ),
  );
  document.querySelector("#mode-description").textContent = mode.description;
  document.querySelector("#mode-features").replaceChildren(
    ...mode.features.map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }),
  );
  document.querySelector("#mode-link").textContent = mode.link;
  document.querySelector("#mode-link").href = `docs/${mode.path}`;
  document.querySelector("#demo-topic").textContent = mode.topic;
  document.querySelector("#consumer-a").textContent = mode.consumers[0];
  document.querySelector("#consumer-b").textContent = mode.consumers[1];
  document.querySelector("#demo-event").textContent = mode.event;
  document.querySelector("#demo-note").textContent = mode.note;
  demoStep = 0;
  renderDemoFrame(!demoPaused);
  startDemoLoop();
});

const installs = {
  docker:
    "# Get the source\ngit clone https://github.com/absmach/fluxmq.git\ncd fluxmq\n\n# Start the broker\ndocker compose \\\n  -f deployments/docker/compose.yaml up -d",
  source:
    "# Get the source\ngit clone https://github.com/absmach/fluxmq.git\ncd fluxmq\n\n# Build and run\nmake build\n./build/fluxmq --config examples/no-cluster.yaml",
};
let activeInstall = "docker";
let copyTimer;
const consoleScreens = {
  protocols: {
    src: "assets/screens/console-protocols.png",
    alt: "FluxMQ Svelte console displaying live incoming publish rates across MQTT TCP, WebSocket, HTTP, CoAP, AMQP 0.9.1, and AMQP 1.0 simultaneously.",
  },
  overview: {
    src: "assets/screens/console-overview.png",
    alt: "FluxMQ cluster overview showing active connections, incoming and outgoing throughput, subscriptions, and per-node load balance across 3 nodes.",
  },
  sessions: {
    src: "assets/screens/console-sessions.png",
    alt: "FluxMQ sessions inventory broken down by MQTT 3.1.1 TCP, WebSocket, AMQP 0.9.1 TCP, and AMQP 1.0 TCP across 3 cluster nodes.",
  },
  queues: {
    src: "assets/screens/console-queues.png",
    alt: "FluxMQ durable queues view showing live pending message depth, ACK and NACK throughput curves, and queue inventory across nodes.",
  },
  cluster: {
    src: "assets/screens/console-cluster.png",
    alt: "FluxMQ cluster nodes inventory showing fluxmq-0 as embedded etcd leader alongside healthy peers fluxmq-1 and fluxmq-2 with per-node throughput.",
  },
};
// Console screenshot tour: every capture is stacked in the viewport and the
// tour advances on its own. The active tab's progress bar is a CSS animation;
// its `animationend` drives the next slide, so pausing the animation
// (off-screen, hidden browser tab, pause button) pauses the tour too.
const consoleFrame = document.querySelector(".console-frame");
const consoleImg = document.querySelector("#console-image");
const consoleStage = document.querySelector("#console-stage");
if (consoleFrame && consoleImg && consoleStage) {
  const viewport = consoleImg.parentElement;
  const tabs = [...document.querySelectorAll('.console-tabs [role="tab"]')];
  const playBtn = document.querySelector("#console-play");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const slides = {};
  tabs.forEach((tab) => {
    const key = tab.dataset.screen;
    const view = consoleScreens[key];
    if (!view) return;
    let img = consoleImg;
    if (!consoleImg.src.endsWith(view.src)) {
      img = document.createElement("img");
      img.src = view.src;
      img.width = 1440;
      img.height = 920;
      img.loading = "lazy";
      img.decoding = "async";
      img.alt = "";
      viewport.append(img);
    }
    img.classList.add("console-slide");
    slides[key] = img;
  });

  const show = (tab) => {
    const key = tab.dataset.screen;
    const view = consoleScreens[key];
    if (!view) return;
    consoleStage.setAttribute("aria-labelledby", tab.id);
    Object.entries(slides).forEach(([k, img]) => {
      const active = k === key;
      img.classList.toggle("is-active", active);
      img.alt = active ? view.alt : "";
      img.setAttribute("aria-hidden", String(!active));
    });
  };

  bindTabs('.console-tabs [role="tab"]', show);
  show(tabs.find((t) => t.getAttribute("aria-selected") === "true") || tabs[0]);

  const next = () => {
    const i = tabs.findIndex((t) => t.getAttribute("aria-selected") === "true");
    const tab = tabs[(i + 1) % tabs.length];
    tabs.forEach((t) => {
      t.setAttribute("aria-selected", String(t === tab));
      t.tabIndex = t === tab ? 0 : -1;
    });
    show(tab);
  };

  tabs.forEach((tab) =>
    tab.addEventListener("animationend", (event) => {
      if (event.animationName === "console-progress") next();
    }),
  );

  let userPaused = false;
  let offscreen = false;
  const sync = () => {
    const autoplay = !reducedMotion.matches;
    consoleFrame.classList.toggle("is-touring", autoplay);
    consoleFrame.classList.toggle(
      "is-paused",
      userPaused || offscreen || document.hidden,
    );
    if (playBtn) {
      playBtn.hidden = !autoplay;
      playBtn.setAttribute("aria-pressed", String(userPaused));
      playBtn.setAttribute(
        "aria-label",
        userPaused ? "Play screenshot tour" : "Pause screenshot tour",
      );
    }
  };

  playBtn?.addEventListener("click", () => {
    userPaused = !userPaused;
    sync();
  });
  document.addEventListener("visibilitychange", sync);
  reducedMotion.addEventListener?.("change", sync);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(
      ([entry]) => {
        offscreen = !entry.isIntersecting;
        sync();
      },
      { threshold: 0.35 },
    ).observe(consoleFrame);
  }
  sync();
}

bindTabs('.code-tabs [role="tab"]', (tab) => {
  activeInstall = tab.dataset.install;
  document.querySelector("#code-panel").setAttribute("aria-labelledby", tab.id);
  const code = document.querySelector("#install-code");
  code.replaceChildren(
    ...installs[activeInstall].split("\n").flatMap((line, index) => {
      const node = line.startsWith("#")
        ? Object.assign(document.createElement("span"), {
            className: "code-comment",
            textContent: line,
          })
        : document.createTextNode(line);
      return index ? [document.createTextNode("\n"), node] : [node];
    }),
  );
  document.querySelector("#install-note").textContent =
    activeInstall === "docker"
      ? "Requires Git and Docker with Compose."
      : "Requires Git, Go, and Make. See the repo for toolchain versions.";
  document.querySelector("#copy-code span").textContent = "Copy commands";
  clearTimeout(copyTimer);
});
const copyButton = document.querySelector("#copy-code");
if (copyButton) {
  copyButton.addEventListener("click", async () => {
    const label = copyButton.querySelector("span");
    const status = document.querySelector("#copy-status");
    try {
      await navigator.clipboard.writeText(installs[activeInstall]);
      label.textContent = "Copied!";
      status.textContent = "Commands copied to clipboard.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.querySelector("#install-code"));
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      label.textContent = "Select & copy";
      status.textContent =
        "Commands selected. Use your browser’s copy command.";
    }
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => {
      label.textContent = "Copy commands";
    }, 2500);
  });
}

// Architecture flow: SMIL message packets. Pause button + pause off-screen.
const archFlow = document.querySelector(".arch-flow");
const archPlay = document.querySelector("#arch-play");
if (archFlow && typeof archFlow.pauseAnimations === "function") {
  let archUserPaused = false;
  let archOffscreen = false;
  const syncArch = () => {
    if (archUserPaused || archOffscreen || document.hidden)
      archFlow.pauseAnimations();
    else archFlow.unpauseAnimations();
    if (archPlay) {
      archPlay.setAttribute("aria-pressed", String(archUserPaused));
      archPlay.setAttribute(
        "aria-label",
        archUserPaused ? "Play message animation" : "Pause message animation",
      );
    }
  };
  archPlay?.addEventListener("click", () => {
    archUserPaused = !archUserPaused;
    syncArch();
  });
  document.addEventListener("visibilitychange", syncArch);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(([entry]) => {
      archOffscreen = !entry.isIntersecting;
      syncArch();
    }).observe(archFlow);
  }
}

// Illustrated cards: pause SVG animations while they are off-screen.
if ("IntersectionObserver" in window) {
  document.querySelectorAll(".motion-svg").forEach((svg) => {
    if (typeof svg.pauseAnimations !== "function") return;
    new IntersectionObserver(([entry]) => {
      // a scene the visitor paused stays paused when it scrolls back in
      if (entry.isIntersecting && !svg.closest(".motion-paused")) svg.unpauseAnimations();
      else svg.pauseAnimations();
    }).observe(svg);
  });
}

// Hero terminal: publish over MQTT and HTTP, receive over MQTT and AMQP 0.9.1.
// Commands and ports follow the docs (MQTT 1883, HTTP bridge 8080, AMQP 0.9.1 5682).
const term = document.querySelector(".term");
if (term) {
  const host = term.closest(".flow-visual");
  const panes = {};
  term.querySelectorAll("[data-pane]").forEach((el) => (panes[el.dataset.pane] = el));
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  const paint = (cmd) =>
    cmd
      .split(/( +)/)
      .map((tok, i) => {
        if (!tok.trim()) return tok;
        if (i === 0) return `<b class="t-cmd">${esc(tok)}</b>`;
        if (tok.startsWith("-")) return `<span class="t-flag">${esc(tok)}</span>`;
        if (/^['"{]/.test(tok)) return `<span class="t-str">${esc(tok)}</span>`;
        return esc(tok);
      })
      .join("");
  // Drop the oldest lines until everything (wrapped lines included) fits the pane.
  // Content is bottom-anchored, so overflow goes upward where scrollHeight can't see it.
  const fit = (pane) => {
    const p = panes[pane];
    const cs = getComputedStyle(p);
    const room = p.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    const used = () => [...p.children].reduce((h, c) => h + c.offsetHeight, 0);
    while (p.children.length > 1 && used() > room + 1) p.firstElementChild.remove();
  };
  const line = (pane, html, cls = "") => {
    const el = document.createElement("span");
    el.className = `t-line ${cls}`;
    el.innerHTML = html;
    panes[pane].append(el);
    fit(pane);
    return el;
  };
  const reset = () => {
    Object.values(panes).forEach((p) => (p.textContent = ""));
    line("sub", `<span class="t-prompt">$</span> ${paint("mosquitto_sub -p 1883 -t 'sensors/#' -v")}`);
    line("amqp", `<span class="t-prompt">$</span> ${paint("./worker --amqp localhost:5682")}`);
    line("amqp", `<span class="t-dim">consuming $queue/orders/# · group workers</span>`);
  };
  const rounds = [
    ["22.5", "21.8", "MjEuOA==", "19.4", "1042"],
    ["22.7", "21.9", "MjEuOQ==", "19.6", "1043"],
    ["22.6", "22.0", "MjIuMA==", "19.5", "1044"],
  ];
  const script = ([mqttVal, httpVal, httpB64, coapVal, base], n = 0) => {
    const order = Number(base) + n * rounds.length;
    return [
    { cmd: `mosquitto_pub -p 1883 -t sensors/zone-1/temp -m ${mqttVal}`,
      out: ["sub", `sensors/zone-1/temp <b>${mqttVal}</b><em>mqtt</em>`] },
    { cmd: `curl -sX POST localhost:8080/publish -d '{"topic":"sensors/zone-2/temp","payload":"${httpB64}"}'`,
      out: ["sub", `sensors/zone-2/temp <b>${httpVal}</b><em>http</em>`] },
    { cmd: `coap-cli post sensors/zone-3/temp -d ${coapVal} -p 5683`,
      out: ["sub", `sensors/zone-3/temp <b>${coapVal}</b><em>coap</em>`] },
    { cmd: `mosquitto_pub -p 1883 -q 1 -t '$queue/orders' -m order-${order}`,
      out: ["amqp", `← order-${order} <b>ack</b><em>mqtt → amqp</em>`] },
    ];
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let visible = true;
  const halted = () => !visible || document.hidden || host.classList.contains("motion-paused");
  const wait = async (ms) => {
    for (let t = 0; t < ms; t += 50) {
      await sleep(Math.min(50, ms - t));
      while (halted()) await sleep(200);
    }
  };
  const staticState = () => {
    reset();
    script(rounds[0]).forEach(({ cmd, out }) => {
      line("pub", `<span class="t-prompt">$</span> ${paint(cmd)}`);
      line(out[0], out[1]);
    });
  };
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    staticState();
  } else {
    if ("IntersectionObserver" in window)
      new IntersectionObserver(([e]) => (visible = e.isIntersecting)).observe(term);
    (async () => {
      staticState(); // open on a finished round, so the panes are never empty
      await wait(1600);
      for (let n = 1; ; n++) {
        for (const { cmd, out } of script(rounds[n % rounds.length], Math.floor(n / rounds.length))) {
          const el = line("pub", `<span class="t-prompt">$</span> <span class="t-typed"></span><i class="t-caret"></i>`);
          const typed = el.querySelector(".t-typed");
          const speed = cmd.length > 60 ? 14 : 24;
          for (let i = 1; i <= cmd.length; i++) {
            typed.textContent = cmd.slice(0, i);
            if (i % 8 === 0) fit("pub");
            await wait(speed);
          }
          await wait(380);
          el.innerHTML = `<span class="t-prompt">$</span> ${paint(cmd)}`;
          fit("pub");
          await wait(260);
          line(out[0], out[1], "t-new");
          await wait(1500);
        }
        await wait(900);
      }
    })();
  }
}
