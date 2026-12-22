# Nexus: one assistant from OpenJarvis + Nexus + Barehands

**Status:** Plan, 2026-12-22. Nothing built or deployed from this page yet.
**Owner:** Bryan Wills
**Branch:** `claude/jarvis-nexus-merge-plan` (office-plan). Not merged.
**Related pages:** [Honcho key and chat sync](honcho-key-and-sync.md),
[Ingestion pipelines (3D scans and documents)](ingestion-pipelines.md),
[Sources](sources.md), [OpenJarvis command center](../infrastructure/openjarvis-command-center.md).

This is the build plan for merging the OpenJarvis app (the brain) with the Nexus
assistant (the face, voice, hands and eyes) into one app that is Bryan's own
assistant. Every claim below was checked against the repos as they stood on
2026-12-22 or against a source listed on the [Sources](sources.md) page.

---

## 1. Short version

- **Keep OpenJarvis's guts.** Its Python core (agents, memory registry, skills,
  scheduler, connectors, speech, an OpenAI-compatible `/v1/chat/completions`
  server with API key auth) becomes the one brain server. It runs on ai-nuc next
  to Ollama and the 3090 Ti. Every client talks to that one server.
- **New layout, same structure.** The desktop app is OpenJarvis's own
  Tauri 2 + React 19 frontend, reskinned with the Nexus look (Catppuccin) and a
  three-way mode switch: **Chat**, **Plan** (whiteboard) and **3D**.
- **Plan mode is real Excalidraw.** Embed the MIT-licensed
  `@excalidraw/excalidraw` package (0.18.1, published 2026-12-17), so every
  Excalidraw feature comes along, fonts and colors included. Hand gestures sit
  on top as an input layer.
- **3D mode** is a three.js scene that loads GLB files from your scans, with
  exploded views.
- **One memory, synced everywhere.** Keep Honcho. The server owns chat history
  and writes every message into Honcho, so phones and Macs never hold a Honcho
  key. Details: [Honcho key and chat sync](honcho-key-and-sync.md).
- **Two separate ingestion pipelines:** 3D object scans into 3D mode, and
  documents and receipts into Paperless-ngx. Details:
  [Ingestion pipelines](ingestion-pipelines.md).

---

## 2. What exists today (checked 2026-12-22)

| Piece | Where | State |
|---|---|---|
| OpenJarvis upstream | `github.com/open-jarvis/OpenJarvis`, Apache-2.0 | Active (last commit 2026-12-22). Python core in `src/openjarvis/`, React 19 + Tauri 2 desktop in `frontend/` and `desktop/`. Sessions stored in SQLite (`server/session_store.py`). Telemetry is opt-in through an opt-in modal. |
| Your fork | `github.com/bryanwills/OpenJarvis` | `main` now holds only the `NexusAssistant/` folder (last commit 2026-12-21, "docs: add LiDAR and whiteboard features to README"). The upstream OpenJarvis code is not on your `main`. |
| Nexus iPhone app (SwiftUI) | `NexusAssistant/NexusAI/` | The full-featured one: 72 Swift files, about 14,900 lines. Voice, "Hey Nexus", Siri Shortcuts, tools, memory, skills, MCP plugins, Claude export import, wellbeing, Kokoro voices. |
| Nexus Flutter app | `NexusAssistant/app/` | New (Dec 21): about 1,450 lines of Dart. Chat, chat list, settings, a whiteboard launcher (opens Barehands in the browser), RoomPlan LiDAR screen, and a Honcho client. |
| Barehands | `NexusAssistant/barehands/` (from `jaredrhod/barehands`) | Browser page (MediaPipe hands + three.js) served by a stdlib Python server on `:8794`. Already does GLB cards and exploded views (`explode`, `assemble`). **License: AGPL-3.0.** |
| Honcho | `stacks/honcho/` in this repo | Running on **ai-nuc** (`100.73.71.29:8000`) since 2026-09-13 per `PROJECT_STATE.md`, with `USE_AUTH = false`. Hermes uses workspace `hermes`. A JWT mint script already exists: `scripts/ai-nuc/honcho-mint-hermes-key.sh`. |
| Paperless-ngx | `stacks/paperless/` in this repo | Running on ai-nuc, Tailscale only, `http://ai-nuc.taild5c0d3.ts.net:8010`, consume folder `/opt/stacks/paperless/consume` (since 2026-09-17). |

### Things that are off, and what to do about them

1. **Honcho location.** You said Honcho runs on netcup. This repo, the Flutter
   app's default URL and the Hermes config all point at ai-nuc
   (`100.73.71.29:8000`). One of them is out of date. The check is in
   [Honcho key and chat sync, step 1](honcho-key-and-sync.md#step-1-find-where-honcho-runs-and-whether-auth-is-on).
2. **The Honcho JWT field in the app does nothing yet.** The Flutter app saves
   the token, but no screen or service ever calls `HonchoClient`. So minting a
   JWT alone will not sync anything. The client also sends request bodies that
   Honcho's current API rejects (session `name` instead of `id`, and
   `sender`/`content` instead of `{"messages": [{"peer_id", "content"}]}`).
   Fixed client and wiring: [Honcho key and chat sync](honcho-key-and-sync.md).
3. **Barehands is AGPL-3.0.** Fine for personal use. If Nexus becomes a product
   (App Store or sold to other people), any app that includes Barehands code
   must ship its full source under AGPL, and AGPL is generally treated as
   incompatible with App Store distribution terms. Plan: keep Barehands as a
   separate reference while prototyping, and write our own gesture layer on
   MediaPipe Tasks Vision (Apache-2.0) for the merged app.
4. **Flutter vs what already works.** The Dec 21 choice was Flutter for Nexus.
   Since then the facts are: the SwiftUI app has about ten times the features,
   Apple's Object Capture (the "own Polycam" piece) and RoomPlan are Swift
   APIs, and Excalidraw and three.js are React/web libraries. Flutter would
   wrap Excalidraw, the gesture layer and the 3D scene in web views anyway.
   Recommendation in section 3. This is your call.
5. **Polycam export fees.** Polycam's own help page says LiDAR and Room scans
   export to GLB free on the free plan (only 360 photo mode adds a watermark
   without Pro). Building your own scan app is still worth it for automation
   and privacy, but not for export cost. Check in the app before you rely on it.

---

## 3. Target architecture

```
                 ┌──────────────── Tailscale only ─────────────────┐
  iPhone (SwiftUI Nexus) ─┐                                         │
  Mac (Tauri Nexus app) ──┼──► netcup Traefik (front door) ──► ai-nuc
  Work PC (Edge, page) ───┘      nexus.<your domain>                 │
                                                                    ▼
                                              ┌───────── ai-nuc ──────────┐
                                              │ nexus-core (OpenJarvis)   │
                                              │  /v1/chat/completions     │
                                              │  agents, skills, tools    │
                                              │  sessions (Postgres)      │
                                              │  HonchoMemory backend ────┼──► Honcho :8000
                                              │  events (SSE/WebSocket)   │
                                              │ Ollama (3090 Ti) :11434   │
                                              │ Kokoro TTS :8880          │
                                              │ Paperless-ngx :8010       │
                                              └───────────────────────────┘
```

### Recommended split (your decision)

| Layer | Recommendation | Why |
|---|---|---|
| Brain | OpenJarvis Python core, unchanged where possible, run as a container on ai-nuc | This is "keep the guts". It already has agents, memory backends, skills, scheduler, connectors and an authenticated server. |
| Desktop (Mac, later Windows/Linux) | OpenJarvis `frontend/` + Tauri, reskinned | It already builds `.dmg`, `.exe`, `.deb`. Excalidraw and three.js drop in natively as React components. Tauri has global shortcuts (already in its `package.json`) for Stream Deck. |
| iPhone | Keep the SwiftUI NexusAI app, point it at the brain server | It holds most of the work, and Object Capture, RoomPlan, Siri and background audio are native Swift. Plan and 3D modes open in a `WKWebView` that loads the same web bundle as desktop. |
| Shared web bundle (`workspace/`) | React + Excalidraw + gesture layer + three.js | Written once. Used by the Tauri app directly, by the iPhone in a web view, and by the work PC in Edge with no install. |
| Flutter app | Retire, or keep as a sandbox | Nothing in it is lost: chat, settings and RoomPlan exist in SwiftUI already. |

**Alternative (Flutter everywhere):** one Dart codebase for iPhone, Mac,
Windows and Android. Cost: port about 14,900 lines of Swift features to Dart,
write platform channels for Object Capture, RoomPlan and Siri, and still host
Excalidraw, gestures and 3D in web views. It gets you Android sooner. It is
slower to reach the app you described.

### Repository layout

Your fork's `main` no longer carries the OpenJarvis code, so start a clean,
private monorepo and pull upstream in at a pinned commit:

```
nexus/                         (new private repo, e.g. github.com/bryanwills/nexus)
  core/        OpenJarvis Python core (upstream at a pinned commit, Apache-2.0 NOTICE kept)
  desktop/     OpenJarvis frontend + Tauri, reskinned
  workspace/   shared web bundle: Excalidraw, gestures, 3D scene
  ios/         SwiftUI NexusAI app (moved from OpenJarvis/NexusAssistant/NexusAI)
  ingest/      3D scan converter worker (USDZ/OBJ to GLB)
  deploy/      docker compose for ai-nuc, Traefik route for netcup
  docs/        ADRs, this plan's build notes
```

Upstream updates come in by `git fetch upstream` and a merge on a
`claude/upstream-sync-<date>` branch. **No pull requests ever go to
`open-jarvis/OpenJarvis` or `jaredrhod/barehands`.** Every piece of work goes on
its own `claude/` branch; `main` is yours to merge.

---

## 4. The three modes

One window, one conversation, three views. The chat, the voice and the memory
stay live in every mode, so you can talk to it while drawing or turning a model.

| Mode | What you see | Input |
|---|---|---|
| **Chat** | OpenJarvis/Open WebUI style chat: conversation list on the left, chat in the middle, a right panel for tools, sources and approvals | Keyboard, push-to-talk, conversation mode |
| **Plan** | Full Excalidraw canvas. Chat collapses to a side drawer. | Mouse, pen, keyboard, hand gestures from the camera |
| **3D** | three.js scene with your GLB models, orbit controls, explode slider, measure tool | Mouse, gestures (pinch grab, two-hand scale, separate rotate gesture) |

### Switching modes

| Trigger | How |
|---|---|
| In the app | Segmented control at the top: Chat / Plan / 3D |
| Keyboard (Mac) | `Ctrl+Option+Cmd+1/2/3`, registered with Tauri's global-shortcut plugin so it works even when the app is in the background |
| Stream Deck | Built-in **System > Hotkey** action sending the same keys. No plugin needed. |
| Stream Deck (alternative) | Built-in **System > Website** action with "GET request in background" pointed at `http://127.0.0.1:47731/mode/plan` (a tiny local listener in the Tauri app). Works even if the shortcut is taken. |
| Voice | "Plan mode", "3D mode", "Chat mode" as built-in commands that never go to the model |
| Deep link | `nexus://mode/plan` through Tauri's deep-link plugin, so the iPhone or a Shortcut can switch the Mac's mode |

---

## 5. Plan mode: Excalidraw + gestures

### Embed, don't rebuild

- Package: `@excalidraw/excalidraw` 0.18.1, MIT, React 17/18/19 peer support.
  OpenJarvis's frontend is on React 19, so it fits.
- You get the whole editor: shapes, arrows, freedraw, text, the Excalidraw
  fonts, color palette, libraries, frames, laser pointer, dark mode, export to
  PNG/SVG/`.excalidraw`, and import of `.excalidraw` files.
- **Fonts offline:** copy `node_modules/@excalidraw/excalidraw/dist/prod/fonts`
  into `workspace/public/fonts` and set `window.EXCALIDRAW_ASSET_PATH = "/"`.
  Otherwise the fonts load from a CDN. Each font ships its own license file in
  that folder; keep them.
- **Saving:** scenes save to the brain server (`/v1/workspace/scenes`) as
  `.excalidraw` JSON, versioned, so the same board opens on the Mac, the phone
  and the work PC.
- **Sharing with other people (later):** self-hosted live collaboration needs
  the separate `excalidraw-room` socket server plus a storage backend for share
  links. Not needed for single-user sync, which the brain server covers.

### What we add on top

| Feature | How |
|---|---|
| Gesture input | MediaPipe Tasks Vision hand landmarker (`@mediapipe/tasks-vision` 1.5.0, Apache-2.0) in the page. Pinch maps to pointer down, move maps to drag, open palm to pointer up. Events go into Excalidraw through its imperative API (`excalidrawAPI.updateScene`, selection and viewport calls). Our own code, not Barehands code. |
| Your grab-rotates problem | Fixes from the Dec 21 call become defaults: OBSBOT AI tracking off while in Plan/3D, a 120 ms pinch dwell before a grab starts, One Euro smoothing on landmarks, rotation only on a separate two-hand twist gesture. |
| AI draws for you | "Draw the netcup to ai-nuc network" goes to the brain, which returns Mermaid. `@excalidraw/mermaid-to-excalidraw` (3.6.0) turns it into editable Excalidraw shapes. |
| AI reads the board | The server gets the scene JSON plus a PNG export, so a vision model on the 3090 Ti can answer "what's missing from this diagram". |
| Cards from chat | Any chat answer can be dropped onto the board as a card (Barehands-style glass card, our own component). |
| Send to 3D | Select an image or a GLB card and press "Open in 3D". |

---

## 6. 3D mode

- `three` 0.188 with `@react-three/fiber` and `@react-three/drei` in the
  shared bundle. `GLTFLoader` with Draco and Meshopt decoders for compressed
  scans.
- **Exploded view:** works when the model has separate parts (separate meshes
  or nodes). Each part slides outward along the line from the model's center to
  the part's center, scaled by one slider; "Assemble" reverses it. Barehands
  already shows this works in the browser.
- **Important nuance:** a photogrammetry or LiDAR scan of one object comes out
  as **one fused mesh**. It cannot explode by itself. Three ways to get parts:
  1. Scan each part on its own (take the thing apart, scan, reassemble in 3D
     mode by snapping).
  2. Use CAD models (STEP files from manufacturers). STEP converts to GLB with
     `occt-import-js` (OpenCascade compiled to WebAssembly), keeping every part.
  3. Later: AI segmentation of a scan into parts. Research item, not v1.
- Tools: measure (point to point), section plane, annotate in 3D, snapshot to
  the Plan board.

---

## 7. Memory and chat sync (summary)

Full runbook: [Honcho key and chat sync](honcho-key-and-sync.md).

- **Keep Honcho.** It is the most active of the options (v3.9.0, last commit
  2026-12-21), already runs on your Postgres + pgvector with local
  `nomic-embed-text` embeddings, and Hermes already uses it.
- **Alternatives checked:** Mem0 (Apache-2.0, biggest community, production
  usually needs an external vector DB and the easy path leads to its hosted
  service), Letta (Apache-2.0, but a full agent runtime that would duplicate
  OpenJarvis's agents), Graphiti (Apache-2.0, needs Neo4j or FalkorDB; Zep's
  self-hosted Community Edition is deprecated), plain Postgres + pgvector
  (that is what Honcho already sits on, minus the reasoning layer). None gives
  you something Honcho lacks for this setup.
- **Design:** the brain server is the source of truth for chat history
  (Postgres), and mirrors every message into Honcho for long-term memory.
  Clients hold one Nexus API key, never a Honcho JWT. Clients subscribe to
  server events, so a message typed on the phone appears on the Mac within a
  second, like Claude.
- **Now, before the merge:** the runbook shows how to mint the JWT and the
  fixed Flutter client, if you want sync working in the current app this week.

---

## 8. Phases and order of work

Each phase is its own `claude/` branch and ends with something you can use.

| Phase | Goal | Done when | Yours to do |
|---|---|---|---|
| **0. Decide and set up** | Pick the client split (section 3). Create the private `nexus` repo. | Repo exists with `core/` at a pinned upstream commit and `ios/` moved in. | Answer the client question. Create the repo, or tell me to. |
| **1. Sync this week** | Honcho JWT minted, app sync wired (current Flutter app or SwiftUI app). | A chat typed on the Mac shows up after restart and on the phone. | Run the mint commands on the Honcho host. Paste the key. Build in Xcode. |
| **2. Brain server** | OpenJarvis core in Docker on ai-nuc, Postgres sessions, `HonchoMemory` backend, API key auth, Traefik route on netcup over Tailscale. | `curl` to `/v1/chat/completions` through netcup answers from the 3090 Ti and the message lands in Honcho. | Deploy at night (no prod changes during the day). |
| **3. Desktop reskin** | Tauri app: Nexus layout, Catppuccin, settings page with connection test, mode switch, shortcuts, Stream Deck. | Chat mode works from the Mac app against the brain server; Stream Deck switches modes. | Build and sign on the Mac. Set the two Stream Deck keys. |
| **4. iPhone on the brain** | SwiftUI app talks to the brain server instead of Ollama directly; history synced; Plan/3D in a web view. | Same conversation on phone and Mac. | Xcode build and phone test. |
| **5. Plan mode** | Excalidraw embedded with offline fonts, server-side saving, mermaid drawing, board reading. | You can draw, save, reopen on the phone, and ask the AI to draw a diagram. | Try it, list gaps. |
| **6. Gesture layer** | MediaPipe input layer with dwell, smoothing, separate rotate. | You can pinch-drag and resize shapes with the OBSBOT without accidental rotation. | Test with the Tiny 3, AI tracking off. |
| **7. 3D mode + scan import** | three.js scene, GLB import, explode, measure; scan ingestion worker. | A scan from the iPhone shows up in 3D mode without manual file moves. | Scan a few objects. |
| **8. Document pipeline** | Paperless-ngx pipeline with AI tags, kept separate from 3D. | A receipt shared from the iPhone is OCR'd, titled and tagged in Paperless. | Review the Mac network mounts with me. |
| **Later** | Viture glasses and neckband input, SharePoint diagrams (only with Arvato approval), workbench build-out, product hardening. | | |

Order matters: phase 2 before 3 and 4, because both clients need one server to
talk to. Phase 1 is a stopgap so you get synced history now.

---

## 9. Later options

### Viture Luma Ultra and the Viture neckband

- Viture's developer page lists a **Unity XR SDK for the Viture Neckband** with
  6DoF and hand tracking, and a **Glasses SDK** for Android, Linux, Windows and
  macOS with 3DoF/6DoF. It does not mention WebXR.
- That means the glasses' hand tracking is reachable from a Unity or native
  app, not from the web bundle. Path: a small Unity (or native Android) bridge
  on the neckband that streams hand joints over the local network to the
  gesture layer, fused with the OBSBOT's MediaPipe data. Two sensors from two
  angles should cut tracking misses.
- Separate track, after phase 6 is stable.

### Work SharePoint network diagrams

- Only after written approval from Arvato, and only from a work-approved
  device and tenant. Your work PC blocks claude.ai in Chrome; the Edge page
  route (no install) is the one to propose.
- Technical path: Microsoft Graph download of the file; `.drawio` and `.svg`
  can be placed directly, Mermaid sources convert to editable shapes. I did not
  find a maintained converter that turns Visio `.vsdx` into editable Excalidraw
  shapes; for Visio, the realistic v1 is open in draw.io desktop, export SVG,
  place on the board, annotate, export.
- Nothing from work leaves the work tenant without approval. Treat this as
  blocked until approved.

### Workbench at your own place

- Mirror the work desk: same monitor layout, OBSBOT on a top mount, a second
  camera for top-down bench work, Stream Deck within reach.
- N+1 rule for every hardware line: if the bench needs 2 cameras, plan
  mounts, ports and USB bandwidth for 3; if it needs 6 USB-C devices, the hub
  has at least 7 ports.
- Nothing to buy now. Revisit when the office lease is signed.

---

## 10. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| VRAM contention on the 24 GB 3090 Ti (chat model, vision model, paperless-gpt, embeddings) | Slow replies or swaps | Pin one vision-capable small model (`qwen3.5:9b`) for chat and vision; run paperless-gpt batches at night; keep the 27B on demand only. |
| AGPL code slipping into the product | Forced source release, App Store problems | Barehands stays outside the `nexus` repo. Gesture layer written from MediaPipe docs. |
| Upstream OpenJarvis changes fast | Merge pain | Pin a commit; sync monthly on a branch; keep our changes in `desktop/` and plugins, not in core files. |
| Honcho version drift | API calls break | Check the deployed version before phase 1 (command in the runbook). |
| ai-nuc down | Nothing works (models live there) | Health page in the app; ntfy alert from netcup when ai-nuc stops answering. |
| Turning on Honcho auth breaks Hermes | Hermes memory stops | Mint Hermes's key first, paste it, then turn on auth (the runbook orders it this way). |
| Honcho is AGPL-3.0 too | Same question as Barehands if Honcho is ever modified and offered to others | Run Honcho unmodified as a separate service; decide before shipping to other people. |
| Product name | "Jarvis" is a Marvel/Disney mark | Keep "Nexus" as a working name; run the full name check before any App Store listing. |

---

## 11. What's yours to do, in order

1. Decide the client split (section 3).
2. Run step 1 of the [Honcho runbook](honcho-key-and-sync.md) to settle where
   Honcho runs.
3. When you want sync now: run the mint commands and paste the key.
4. Later: review your MacBook's network mount ingestion points with me
   (paths not assumed here).
