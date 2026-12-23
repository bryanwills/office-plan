# MealForge growth and marketing

**Status:** Draft, 2026-12-23. No accounts created, no surveys published, no agent running.
**Owner:** Bryan Wills

## Goal

In Bryan's words (Dec 23): "I want the traditional home labber to think of MealForge instead of Mealy." Mealie should become an afterthought after MealForge reaches a certain point. Marketing should be more creative than test cases and surveys alone.

## Who MealForge is up against with homelabbers

From the MealForge research (Claude Doc "MealForge research", Dec 1 to 2, 2026):

- Self-hosters mostly point to **Mealie**, **Tandoor** and **KitchenOwl**.
- A Cooklang comparison (updated Nov 19, 2026, written by a competitor) put Mealie at about 14,000 GitHub stars and KitchenOwl at about 3,900, and noted Mealie ships about every 10 days with manual backups.
- Mealie migrates from Tandoor, Nextcloud Cookbook, Paprika, Plan to Eat, Recipe Keeper and others, and can import from photos and video URLs with AI on (Mealie docs, read Dec 2026).
- Open Mealie requests show unmet needs, for example a "serve at" backward timeline for big meals, unanswered since May 2024.
- Across recipe apps, people leave when something they had is taken away: paywalled features, ads mid-cook, price hikes, lost data. The research's edge for MealForge: a published free-forever list, no ads, full export from day one.

## How to win homelabbers (ideas to pick from)

- **Import from Mealie and Tandoor on day one**, with a dry-run preview and duplicate detection, so switching costs nothing.
- **Self-hosted option** (Docker Compose, one file) next to the App Store app. Homelabbers judge by how fast it installs.
- **Do what Mealie doesn't:** serve-at timelines, cook mode that keeps the screen awake over plain HTTP, solid imperial and metric scaling.
- **Show up where they are:** r/selfhosted and r/homelab posts, a TechHut-style setup video, Proxmox LXC and Unraid templates, and an awesome-selfhosted listing if the self-hosted version is open source (that list takes free software only).
- **Build in public** on the blog and this docs site (ties to the ND entrepreneurship content plan).
- Don't put "Mealie" or other app names in App Store keywords or metadata. Apple Guideline 2.3.7 rejects metadata packed with popular app names. Comparison pages on his own site are fine if accurate.

## Surveys and socials

- Surveys: SurveyMonkey (his pick), shared on his socials. Free-plan limits weren't checked. Self-hosted alternatives exist if he wants the data on his own servers.
- Socials: create MealForge accounts. **Hold off on claiming handles until the public name is decided**, because a live Google Play app already uses "MealForge" and the case study suggested Emberplate. Claim every platform's handle on the same day the name is set.

## AI marketing agent (human in the loop)

What Bryan asked for: an agent that manages socials and marketing, reports what's going on, and makes decisions and changes together with him.

Working rules, matching his standing approval rules:

- The agent drafts posts, replies, survey questions and campaign ideas, and reports metrics.
- **Bryan approves every public post, reply, DM, ad spend or account change.** Nothing goes out on its own.
- A weekly report: what was posted, what worked, what to change, and the decisions waiting on him.
- No buying followers, reviews or engagement (see the FTC and Apple rules on the [tester program](mealforge-tester-program.md) page).

Where it could run (options, not decisions):

- A **marketing lane** in the agent pipeline (PR #4), next to the Nexus and MealForge lanes, using the same approve-before-acting flow.
- A self-hosted social scheduler such as Postiz as the posting tool the agent drafts into, so posts sit in a queue until he approves.

## Open decisions (Bryan's)

- Public name (gates socials and domain).
- Which social platforms first.
- Which agent and where it runs.
- Survey tool and what the first survey asks.
- Marketing budget, if any.
