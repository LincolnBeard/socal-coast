# Accounts and Phase 3: the plan

Date: 2026-12-03. Plan only, no code yet. Phase 3 is "own the habit"
(briefing, alerts, local spot notes). Accounts are its foundation, not
a feature in themselves. This document settles the decisions before
the build so the build is one pass.

## Why accounts at all

Three things the product cannot do with on-device storage alone:

1. **Favorites that survive.** Safari deletes a website's script-
   writable storage after about a week away, unless the site is
   installed to the Home Screen. A casual user's stars can silently
   vanish today. Synced favorites cannot.
2. **Alerts.** Telling a user their break just turned dirty (or just
   cleared) requires a server-side list of their spots and a push
   subscription to send to.
3. **A briefing with a destination.** The 6 AM briefing needs to know
   whose spots to summarize and where to deliver.

Favorites sync is the rider. Alerts are the reason anyone bothers to
sign in, so the sign-in ask is made next to the alert opt-in, not on
its own.

## Standing rules (do not break these in the build)

- **Optional forever.** Everything works logged out. The verdict, the
  water call, the outlook, the map: no account, ever.
- **No wall, no nag.** Nothing on the cold open asks for an account.
  The ask lives in the drawer as "Sync favorites" and next to the
  alerts opt-in. The persona panel's one universal win was "free, no
  account, no paywall" (4 of 4). That is a product property, not a
  phase.
- **Local stays the source of truth offline.** localStorage keeps
  working exactly as now; the account is a sync target, not a
  replacement. Signed out, the app behaves identically to today.
- **No email marketing, no tracking pixels, no third-party analytics
  tied to identity.** The account exists to store a spot list and a
  push subscription. That is all it is for.

## Provider: Firebase Authentication, Google first

- The site is static (GitHub Pages) and the server is Python
  functions on Vercel. Firebase Auth drops into both: the JS SDK
  signs the user in on the static site, and the server verifies the
  ID token against Google's public certs (JWKS). No session cookies,
  no auth server to run.
- Free tier is orders of magnitude beyond this project's scale.
- **Apple sign-in is phase two of this plan, deliberately.** Web
  Apple sign-in needs a paid Apple Developer account ($99/yr) and a
  services ID. The "offer Google, must offer Apple" rule is an App
  Store rule for native apps, not the open web, so the site may start
  Google-only. The native Waves app will need the developer account
  anyway, and will trigger the parity rule if it ships with Google
  login. One account, bought once, covers both.
- Rejected: Supabase (good, but it is a second database platform to
  operate when only auth plus a small per-user record is needed);
  Clerk (a vendor's UI and pricing between us and a simple need);
  hand-rolled magic links (deliverability and token security become
  our problem for no gain).

## Data model and sync

Server record per user, keyed by Firebase uid, stored in Firestore
(mutable per-user data does not belong in the GitHub-backed feedback
file):

```
users/{uid}:
  favs: [spot names]            // the sync payload
  alerts: { dirty: bool, clears: bool }
  push: [ { endpoint, keys } ]  // Web Push subscriptions, per device
  updated_at
```

- Sign-in merge: on first sign-in, the account list and the device
  list union. Nothing a user starred on any device is ever lost by
  signing in somewhere new.
- While signed in, a favorite change posts the full list to
  `/api/favs` with the ID token; the server verifies and writes.
  localStorage updates first, the post is fire-and-forget, so the UI
  never waits on the network to star a spot.
- Sign-out keeps the local favorites. They were the user's before the
  account existed.
- Account deletion is one button in the drawer; it deletes the
  server record and the Firebase user. `docs/terms.html` gains an
  accounts section when this ships: what is stored, why, and the
  deletion path.

Server access to Firestore uses a service account key held in a
Vercel environment variable (`SOCAL_FIREBASE_SA`), created by Kevin
in the Firebase console. Same pattern as the feedback token: a
scoped credential in env, never in the repo.

## Phase 3 build order

1. **Accounts + favorites sync.** Firebase project, Google provider,
   drawer UI ("Sync favorites", signed-in state, sign out, delete
   account), `/api/favs`, the merge. Done when: star on the phone,
   see it on the desktop, signed in on both.
2. **Dirty-water alerts.** A scheduled server job evaluates each
   subscribed user's favorites against the live engine (the same
   runoff and county state the app shows) and sends a Web Push on
   transitions: clean to dirty or raining, county posting appears,
   and (opt-in separately) dirty to clear. Transitions only, never a
   daily repeat of a standing state. The Hearth morning push is the
   working template for Web Push on this stack.
3. **The 6 AM briefing.** One push per user per morning: the day's
   call for their favorites (best daylight window, water state, the
   one line that matters), computed server-side from the same engine.
   One notification, not one per spot. Default 6:00 AM Pacific,
   per-user time is a later refinement.
4. **Local spot notes.** Per-spot free text ("park at the pier lot",
   "shower by the stairs"), stored with the account and cached
   locally, shown in the spot sheet. Last because it is the least
   load-bearing of the four.

## Kevin's setup steps (in order, when we build)

1. Create the Firebase project (console, his Google account, about
   five minutes, guided) and enable the Google sign-in provider.
2. Paste the project's web config here. It is a public identifier,
   not a secret; it is safe in chat and in the client code.
3. Create the Firestore service account key and put it in the Vercel
   env var via the secure flow, never in chat.
4. Later, only when Apple sign-in or the native app firms up: the
   Apple Developer account.

## Parked questions

- Alert quiet hours (default: none, transitions are rare and the
  dirty alert is time-sensitive by nature).
- Whether the briefing leads with the best favorite or lists all
  (decide from real use after step 3 ships).
- Notes sharing (v1 is private-only; sharing is a different product
  decision, not a default).
