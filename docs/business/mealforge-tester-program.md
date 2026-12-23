# MealForge tester program

**Status:** Draft, 2026-12-23. No tester has been contacted, nothing is signed, no amounts are set.
**Owner:** Bryan Wills

## Why

Paying people who know food for honest feedback is worth more than another survey. Bryan's idea (Dec 23): give industry testers a fully unlocked build, pay them for their feedback, and turn that into a program with clear rules for anyone who wants to test.

## Two tiers

| Tier | Who | What they get | What they give |
|---|---|---|---|
| Expert tester (paid) | Chefs, cooks, food pros. First candidate: Evan Lawson (sous chef, former coworker) | Every feature unlocked | Structured feedback on recipes, scaling, cook mode, grocery lists, and whatever else Bryan asks for. Paid per agreement |
| Community tester (unpaid) | Homelabbers, ND cooks, friends, people from socials and surveys | The features Bryan picks per tester | Bug reports, feature feedback, survey answers |

## How testers get the app

- **TestFlight**, not an App Store listing, while the app is in testing. Apple's TestFlight page allows up to 10,000 external testers, invite by email or public link, and the first external build needs TestFlight App Review.
- Per-tester features come from the activation-code add-in, as server-side feature flags tied to the tester's account. See [Activation codes and app compute](activation-codes-and-app-compute.md).

## Rules to stay inside (checked 2026-12-23)

- **Pay for feedback, never for a rating or a positive review.** The FTC's Consumer Review rule (final rule announced Aug 2024) bans compensation or incentives conditioned on a review expressing a particular sentiment, positive or negative, with civil penalties for knowing violators. Apple's guidelines (Section 3 intro) say paid, incentivized or fake feedback used to manipulate reviews or rankings can get a developer expelled from the Apple Developer Program.
- So the agreement pays for **time and honest feedback**, whatever it says. If an expert tester later posts a public review or testimonial, it has to disclose that they were a paid tester.
- **TestFlight Guideline 2.2:** builds can't be given to testers in exchange for compensation from the tester (for example, as a crowdfunding reward). Paying the tester for their work is the other direction and isn't what that line covers, but keep it framed as a paid feedback or consulting agreement.
- Everything a tester submits should be licensed to the LLC so Bryan can use the feedback and ideas freely.

## Draft tester guidelines (for Bryan to edit)

To be a MealForge tester you agree to:

1. Sign up by emailing the tester address and accept the tester agreement.
2. Install through TestFlight and keep the build up to date.
3. Use the app for real cooking at least _[open: how often]_.
4. Send feedback through TestFlight's feedback button or the feedback form, with screenshots for bugs.
5. Give honest feedback, good and bad. Nobody is asked or paid to post a positive review.
6. Keep unreleased features private until they ship _[open: how strict]_.
7. Answer the short survey after each round _[open: how often]_.

Expert testers also agree to:

1. A scoped assignment per round (for example: check 10 recipes for scaling, timing and technique).
2. A written feedback summary per round.
3. Payment terms in their agreement _[open: amount, per round or per hour]_.

## Open decisions (Bryan's)

- Pay amount and structure for expert testers (flat per round, hourly, or free lifetime premium plus a fee).
- How many expert testers, and which fields (chef, nutrition, accessibility, ND cooks).
- What community testers must do to keep access, and when access ends.
- Who writes the tester agreement (template now, attorney review before paying anyone).
- Ask the CPA how to pay and report contractor payments from the LLC (W-9 and 1099 rules).
- When to ask Evan. Nothing has been sent to him.
