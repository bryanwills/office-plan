# Sources for the Nexus merge plan

Checked 2026-12-22 unless a different date is shown. "Repo read" means the
file was read directly from a fresh clone.

## Repos read directly

| # | Source | What it settled |
|---|---|---|
| 1 | `github.com/open-jarvis/OpenJarvis` (last commit 2026-12-22) | Apache-2.0; Python core layout; Tauri 2 + React 19 frontend; `/v1/chat/completions`; SQLite `SessionStore`; `MemoryRegistry`; `OPENJARVIS_API_KEY` auth; opt-in telemetry modal; no Honcho code upstream. |
| 2 | `github.com/bryanwills/OpenJarvis` `main` (commit `f66e2a0`, 2026-12-21) | `main` holds only `NexusAssistant/`; SwiftUI app 72 files / ~14,900 lines; Flutter app ~1,450 lines; `HonchoClient` unused; wrong request bodies; macOS entitlements allow network client. |
| 3 | `NexusAssistant/barehands/LICENSE` and `README.md` (from `jaredrhod/barehands`) | AGPL-3.0; stdlib Python server on `:8794`; `explode`/`assemble` board actions. |
| 4 | `github.com/plastic-labs/honcho` (v3.9.0, last commit 2026-12-21) | AGPL-3.0; `generate_jwt.py` flags; `POST /v3/keys` admin endpoint; env beats `config.toml`; `SessionCreate` needs `id` matching `^[a-zA-Z0-9_-]+$`; `MessageBatchCreate` shape; `peer_id` in responses. |
| 5 | `github.com/bryanwills/office-plan` `main` (commit `a899120`, 2026-12-20) | Honcho on ai-nuc with auth off; existing mint script; Paperless on ai-nuc `:8010`; OpenJarvis command center brief. |

## Packages (npm registry, `npm view`)

| # | Package | Version | Notes |
|---|---|---|---|
| 6 | `@excalidraw/excalidraw` | 0.18.1 (modified 2026-12-17) | MIT; React 17/18/19 peers. |
| 7 | `@excalidraw/mermaid-to-excalidraw` | 3.6.0 | Mermaid to editable shapes. |
| 8 | `three` | 0.188.0 | 3D engine. |
| 9 | `@react-three/fiber` | 9.8.2 | Needs `react-dom` >=19 <19.4. |
| 10 | `@mediapipe/tasks-vision` | 1.5.0 | Apache-2.0; hand landmarker. |
| 11 | `occt-import-js` | 0.0.23 | STEP import in WebAssembly. |
| 12 | `@gltf-transform/cli` | 4.5.1 | MIT; GLB optimize and compress. |
| 13 | `@tauri-apps/plugin-deep-link` | 2.6.3 | `nexus://` links. |
| 14 | `@tauri-apps/plugin-global-shortcut` | 2.4.1 | Mode hotkeys. |

## Web sources

| # | Source | What it settled | Caveat |
|---|---|---|---|
| 15 | [npm: @excalidraw/excalidraw](https://npmjs.com/package/@excalidraw/excalidraw) | Self-hosting fonts with `EXCALIDRAW_ASSET_PATH`. | Stored copy, date unknown. |
| 16 | [Cheapest way to self-host Excalidraw in 2026 (DEV)](https://dev.to/vikasprogrammer/the-cheapest-way-to-self-host-excalidraw-in-2026-1nf5) | Live collab needs `excalidraw-room`; share links need a storage backend. | Retrieved 2026-12-02. Blog, not official. |
| 17 | [Zep CE deprecation notice](https://help.getzep.com/ce-deprecation-notice) | Zep Community Edition no longer supported; Graphiti is the open-source path. | No date on page. |
| 18 | [Open-source agent memory systems (Hindsight blog)](https://hindsight.ai/oss/blog/2026/08/11/open-source-agent-memory-systems) | Licenses and self-host needs for Mem0, Graphiti, Letta, Cognee. | Vendor-written (Hindsight); benchmark numbers self-reported. Honcho not covered. |
| 19 | [Viture developer page](https://www.viture.com/developer) | Neckband Unity XR SDK with 6DoF and hand tracking; Glasses SDK for Android/Linux/Windows/macOS. | No WebXR mentioned; Luma Ultra not named. Retrieved 2026-10-27. |
| 20 | [heise: Viture Luma Ultra tested](https://heise.de/-11093702) | Luma Ultra has 6DoF and hand tracking. | Search result title only; not opened. |
| 21 | [Elgato: Stream Deck system actions](https://help.elgato.com/hc/en-us/articles/360028234471) | Built-in Hotkey and Website actions; Website can send a background GET. | |
| 22 | [Elgato SDK: deep linking](https://docs.elgato.com/streamdeck/sdk/guides/deep-linking) | Plugin deep links are local only. | Plugin route not needed. |
| 23 | [Apple forums: Object Capture needs LiDAR?](https://developer.apple.com/forums/thread/769221) | iOS Object Capture only on select LiDAR devices; Mac needs ray tracing and a 4 GB+ GPU; output USDZ. | No device list in thread. |
| 24 | [Polycam: can I use Polycam for free?](https://learn.poly.cam/product-faqs/faq/can-i-use-polycam-for-free) | LiDAR and Room scans export GLB free. | Stored copy, date unknown; confirm in app. |
| 25 | [SkyeBrowse: Polycam vs Scaniverse](https://www.skyebrowse.com/news/posts/polycam-vs-scaniverse.md) | Scaniverse exports GLB/FBX; free tier limits. | Competitor-written; updated 2026-12-02. |
| 26 | [paperless-gpt README](https://raw.githubusercontent.com/icereed/paperless-gpt/main/README.md) | Ollama support, auto metadata, `paperless-gpt-auto` tag, MIT. | Retrieved 2026-12-20. |
| 27 | [Honcho repo page](https://github.com/plastic-labs/honcho) | Auth off by default; `generate_jwt.py` usage. | Stored copy 2026-10-27; repo clone (#4) is newer and wins. |

## Not verified (treat as open)

- Exact Honcho version and host deployed on your machines (step 1 of the
  runbook settles it).
- Whether a maintained Visio `.vsdx` to Excalidraw converter exists; none found.
- License of each Excalidraw font file; read the license files shipped in the
  package's `fonts` folder.
