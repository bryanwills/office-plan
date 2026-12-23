# DESIGN.md

Design system and UX principles for Bryan's apps (Nexus, MealForge and the rest). Read with
`AGENTS.md` and `SOUL.md`. Each app may add a section at the bottom; it may not remove a principle.

The goal: neurodivergent-friendly, calm and accessible by default. Low working-memory load, one clear
next step, no nagging, and nothing that punishes a missed day.

## Use the design skills

Before you design or build UI, list the installed skills and load the ones that match:

```bash
ls ~/.agents/skills .agents/skills ~/.config/opencode/skills 2>/dev/null
```

Look for skills about design systems, UI/UX review, accessibility, typography, color, motion,
empty states, forms, mobile (Flutter, React Native, SwiftUI) and frontend quality. Load them with the
`skill` tool or `@skill-id`. Follow them unless they conflict with this file.

## Principles

1. **Calm first.** Neutral backgrounds, one accent color, few borders, no flashing, no badges that
   nag. The screen should lower stress, not add to it.
2. **One clear next step.** Every screen answers "what do I do now?" with one primary action.
   Secondary actions are visually quieter.
3. **Reduce working memory load.** Show state instead of making people remember it: progress, what
   is done, what is next, where they left off. Never hide important state behind a tap.
4. **Short and plain words.** Labels are verbs ("Save recipe", not "Submit"). Sentences under 20 words.
   No jargon. Errors say what happened and what to do next.
5. **Forgiving.** Undo over "Are you sure?". Autosave drafts. Never lose typed input.
6. **Time-aware.** Show durations and deadlines in the user's time zone, with gentle reminders, never
   countdown pressure unless the user asked for it.
7. **Predictable.** Same thing, same place, same name, every time. No surprise layout shifts.
8. **Respect attention.** Notifications are opt-in, batched, quiet-hours aware and always actionable.

## Accessibility (required, not optional)

- WCAG 2.2 AA contrast: 4.5:1 for body text, 3:1 for large text and UI components.
- Touch targets at least 44x44 pt (iOS) / 48x48 dp (Android).
- Supports Dynamic Type / font scaling to 200% without clipping.
- Full keyboard and screen reader support. Every control has an accessible name.
- Honors reduce motion: no parallax or large animation when it is on. Motion under 300 ms otherwise.
- Never use color alone to carry meaning. Pair with text or an icon.
- Light and dark themes, both tested.

## Tokens (starting point, adjust per app)

| Token | Value |
|---|---|
| Spacing scale | 4, 8, 12, 16, 24, 32, 48 |
| Radius | 8 (controls), 12 (cards), 999 (pills) |
| Type scale | 12, 14, 16 (body), 20, 24, 32 |
| Line height | 1.5 body, 1.25 headings |
| Font | System font (SF Pro / Roboto / Inter fallback) |
| Accent | One brand color per app, checked for contrast in light and dark |
| Max line length | About 70 characters |

## Patterns

- **Empty states:** explain what goes here and offer the first action.
- **Loading:** skeletons for content, spinners only for short actions. Never block the whole screen.
- **Lists:** most important item first, clear grouping, swipe actions mirrored by visible buttons.
- **Forms:** one column, labels above fields, inline validation after the field loses focus.
- **Onboarding:** three screens or fewer, skippable, value shown before asking for permissions.
- **AI output:** always show what the AI did, let the user edit or undo it, and cite sources.

## Definition of done for UI work

- Screenshots in light and dark, at default and largest text size, attached to the PR.
- An accessibility check run (platform tool or an installed accessibility skill) with results in the PR.
- Matches this file; any intentional deviation is written in the PR description.
