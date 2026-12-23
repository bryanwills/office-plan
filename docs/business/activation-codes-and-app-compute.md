# Activation codes and app compute

**Status:** Draft, 2026-12-23. No repo created, no hardware bought.
**Owner:** Bryan Wills

## 1. Activation-code add-in (separate repo)

### What Bryan described (Dec 23)

- A **separate repo**: his own activation-code management add-in that any of his apps can use for testers.
- Flow: the app is on the App Store; people email a set address; he picks which features each person gets; he emails a code; the app only activates with a code.

### What Apple allows (checked 2026-12-23 on Apple's App Review Guidelines)

- **3.1.1:** to unlock features or functionality you must use in-app purchase; "Apps may not use their own mechanisms to unlock content or functionality, such as license keys, augmented reality markers, QR codes..."
- **2.2:** "Demos, betas, and trial versions of your app don't belong on the App Store - use TestFlight instead."
- **2.1(a):** App Review needs full access, so a code-gated app has to ship a demo account or demo mode for the reviewer.

So an App Store build that only works with his own emailed codes would likely be rejected. The same idea works if it's aimed correctly:

| Stage | How testers get in | What the add-in does |
|---|---|---|
| Testing | TestFlight invite (email or public link, up to 10,000 external testers) | Tester signs in; the add-in's server returns that tester's feature flags. The code becomes a one-time invite that links the tester to their account and flag set. |
| Public launch, free tier | App Store | Free features need no code. |
| Public launch, comped premium | App Store offer codes from App Store Connect | Apple's offer codes can be free; one-time-use codes come in batches of 500 to 25,000, custom codes up to 25,000 redemptions, up to 1 million codes per app per quarter, expiry up to 6 months. Paid unlocks go through in-app purchase. |

### Suggested shape for the repo (for Bryan to approve)

- Name: open (for example, `tester-gate`). New private repo, separate from each app.
- Pieces: a small API (invite codes, tester accounts, per-tester feature flags, audit log), an admin page for him to pick features per tester, an inbox flow for the tester email address (he approves before any code goes out), and a client SDK each app calls at sign-in.
- Hosting: netcup behind Traefik, reachable by the apps; admin page only over Tailscale.
- Later: feed tester feedback into the tester program pages.

### Open decisions (Bryan's)

- Repo name and stack.
- The tester email address (which domain, once the public name is set).
- Which features are flag-controlled in MealForge first.

## 2. Dedicated GPU for app users

### The problem (Bryan, Dec 23)

- ai-nuc has one 3090 Ti. If public app users share it, he can't use his own model when he wants it.
- He knows two GPUs on ai-nuc (one over OCuLink plus one over Thunderbolt 5) won't work.

### Direction he's leaning

- Put a dedicated app GPU in the **Fractal Design Define R5 NAS build** (storage box plan in the project notes).
- If the Synthesia-clone cooking videos aren't ready, MealForge may need no big model at all. A **smaller card running a small model, loaded on demand,** may be enough for things like substitutions and tips, not a 27B model.
- The agent pipeline plan already queues its own work on the 3090 Ti (one 27B request at a time, decision D4 in [the build plan](../agent-pipeline/BUILD-PLAN.md)). App users would add a third claim on the same card, which is why a second card helps.

### Decisions pending (Bryan's)

- Whether the apps need a GPU at launch at all, or only once video generation ships.
- Card size and budget (no numbers set; check cost with him first).
- NAS parts and the networking gear for his room (UniFi plan in the project notes).
- Plan **N+1** on PCIe slots, drive bays, ports and power for the NAS build.
