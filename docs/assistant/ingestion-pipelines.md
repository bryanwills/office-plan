# Ingestion pipelines: 3D scans and documents

**Status:** Plan, 2026-12-22. **Part of:** [Nexus merge plan](index.md).

Two separate pipelines that share the word "scan" and nothing else:

| | Pipeline A: 3D objects | Pipeline B: documents and receipts |
|---|---|---|
| What goes in | An object you scan with the iPhone (later a dedicated scanner), or a CAD file | Receipts, letters, manuals, forms (photos or PDFs) |
| Where it ends up | Nexus **3D mode** (GLB library), and the Plan board as a card | **Paperless-ngx** on ai-nuc (OCR, search, tags) |
| Output format | GLB (binary glTF) | Searchable PDF with metadata |
| Brain's job | Name, tag and file the model; answer "show me the bracket I scanned last week" | Title, tag, correspondent, date, custom fields (e.g. fuel log); answer "what did I spend on gas in November" |

They never share an inbox folder, so a receipt photo never lands in 3D mode and
a scan never lands in Paperless.

---

## Pipeline A: 3D objects into 3D mode

### A1. Capture options (cheapest first)

| Option | Output | Cost | Notes |
|---|---|---|---|
| Polycam (existing app) | GLB | Free for LiDAR/Room scans per Polycam's help page (360 photo mode watermarks without Pro) | Works today; manual export. Check the export screen yourself before relying on the free tier. |
| Scaniverse | GLB, FBX; USDZ for cloud-processed assets | Free tier listed with on-device scanning | Source for that was a competitor's comparison (Dec 2, 2026); confirm in the app. |
| **Own iPhone app (Object Capture)** | USDZ | Free (Apple framework) | Apple: iOS Object Capture runs only on select LiDAR devices; your iPhone 17 Pro Max qualifies as a LiDAR device. Gives full automation: scan, tag, upload in one tap. |
| Mac Object Capture (`PhotogrammetrySession`) | USDZ | Free | Higher quality from a photo set; needs a Mac GPU meeting Apple's minimums (your M2 Max qualifies under Apple's ray-tracing and 4 GB GPU rules, per Apple's DTS answer; test it). |
| Dedicated scanner (later) | OBJ/STL/PLY | Paid | For sub-millimeter work. Pick only after phase 7 shows where phone scans fall short. N+1: plan turntable, light and USB ports for one more device than you think. |
| CAD files (STEP) | STEP to GLB | Free | Only source that gives real separate parts for exploded views (see A4). |

### A2. Flow

```
iPhone scan (own app or Polycam)
   │  share / auto-upload
   ▼
netcup front door (Tailscale) ──► nexus-core /v1/ingest/3d  (stores original)
                                     │ job queue
                                     ▼
                          ingest worker on ai-nuc
                          1. USDZ/OBJ/PLY/STEP -> GLB
                          2. compress (Draco or Meshopt), make a thumbnail
                          3. read size, part count, bounding box
                          4. vision model names + tags it from the thumbnail
                                     │
                                     ▼
                         3D library (Postgres row + GLB on disk)
                                     │ event
                                     ▼
                  3D mode and Plan board on every device
```

### A3. Conversion tools (all free)

| Input | Tool | Command shape |
|---|---|---|
| USDZ / USD | Blender, headless, using its built-in USD import and glTF export | `blender -b -P ingest/usd_to_glb.py -- in.usdz out.glb` |
| OBJ / PLY / STL | Blender, same script with the matching importer | same |
| STEP (CAD) | `occt-import-js` (OpenCascade in WebAssembly) in a Node script, then glTF writer | keeps each part as its own node |
| Any GLB | `@gltf-transform/cli` 4.5.1 (MIT) | `gltf-transform optimize in.glb out.glb --compress meshopt` |

### A4. Exploded views

A scan of a whole object comes out as one fused mesh, so it cannot explode.
To get exploded views:

1. Scan parts separately, then snap them together in 3D mode and save as an
   assembly (each part stays a node).
2. Use STEP files, which already carry parts.
3. Later research: AI segmentation of a scan into parts.

### A5. Your own scan app (the "own Polycam")

- Lives in the SwiftUI app as a "Scan object" screen using RealityKit's
  `ObjectCaptureSession` (iOS) for guided capture, and `RoomPlan` for rooms
  (already in the Flutter prototype via `flutter_roomplan`).
- One button: capture, reconstruct on the phone, upload USDZ to
  `/v1/ingest/3d` with a spoken name ("this is the tripod clamp").
- Phase 7. Not needed to start; Polycam export works meanwhile.

---

## Pipeline B: documents and receipts into Paperless-ngx

Builds on what already exists: Paperless-ngx on ai-nuc (Tailscale only,
`http://ai-nuc.taild5c0d3.ts.net:8010`, consume folder
`/opt/stacks/paperless/consume`), and the receipt pipeline work on the
`claude/receipt-pipeline` branch of your docker repo (iPhone share shortcut to
Google Drive now, NAS later, AI rename by date/time/business, auto-tags,
Accord fuel log).

### B1. Flow

```
iPhone share sheet ("Save receipt")      MacBook network-mount inbox (later, paths TBD)
          │                                          │
          ▼                                          ▼
   Google Drive folder  ──(rclone, every 5 min)──►  /opt/stacks/paperless/consume  (ai-nuc)
                                                     │
                                                     ▼
                                    Paperless-ngx: OCR (Tesseract), archive PDF
                                                     │  tag "paperless-gpt-auto"
                                                     ▼
                                    paperless-gpt + Ollama on the 3090 Ti:
                                    title, tags, correspondent, date, custom fields
                                                     │
                                                     ▼
                                    Nexus can search it: "gas receipts in November"
```

### B2. Pieces

| Piece | Choice | Why |
|---|---|---|
| Inbox | Existing Drive folder from the receipt pipeline branch; NAS share later | Already designed; no new app on the phone. |
| Mover | `rclone move` on ai-nuc from the Drive folder to the consume folder | Simple, logs every file, no cloud processing. |
| OCR | Paperless built-in Tesseract | Already on. Vision-model OCR later for faded receipts. |
| AI metadata | `paperless-gpt` (MIT, image `icereed/paperless-gpt`), `LLM_PROVIDER=ollama` | Generates titles, tags, correspondents, document types, dates and custom fields; documents tagged `paperless-gpt-auto` are processed automatically. |
| Fuel log | Paperless custom fields (gallons, price per gallon, odometer) on documents tagged `fuel` | Keeps the Accord log inside Paperless; export to CSV when needed. |
| Nexus access | A Paperless tool in nexus-core (read-only search and fetch) | Ask in chat; open the PDF in the right panel. |

### B3. Rules

- VRAM: paperless-gpt runs as a night batch (for example at 0 2 * * *) so it
  never competes with chat on the 3090 Ti during the day.
- Read-only from Nexus: the assistant can search and summarize documents; it
  does not delete or retag without your yes.
- Your MacBook already has network-mount ingestion points. Reviewing those
  (paths, which mount feeds what) is a later step together; nothing here
  assumes their paths.

---

## Sources

See [Sources](sources.md), sections "3D capture" and "Documents".
