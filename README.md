# FocusLock

[![CI](https://github.com/dhruv4740/focuslock/actions/workflows/ci.yml/badge.svg)](https://github.com/dhruv4740/focuslock/actions/workflows/ci.yml)

A screen-time enforcer for Android and Windows that shares one daily limit
across your phone and PC through Firebase Firestore.

The Android app (Kotlin) puts friction and lock overlays in front of
distracting apps. The Windows agent (Electron) closes blocked browser tabs and
apps. Both read and write the same Firestore tree, so time spent on one device
counts against the limit on the other. There is no backend server and no
browser extension.

## Why it is interesting

- **On-demand Accessibility.** Banking apps refuse to run while a third-party
  Accessibility service is on. So, after a one-time adb grant, app switches
  are detected by a usage-stats poller (once a second, only while the screen
  is on), and the Accessibility service is switched on only while Instagram
  Reels or YouTube Shorts is in front. There it matches the reel viewer's view IDs, counts reels and presses
  Back when the reel mode says to block. It parks itself again on the way out.
  See `service/OnDemandAccessibility.kt` and `surface/`.
- **Overlays.** Friction, lock, timer and forced-break screens are
  `TYPE_APPLICATION_OVERLAY` windows drawn over the target app. The friction
  gate has seven step types: breathing, delay, intention, shake, reflection,
  stats and math.
- **Policy ratchet.** Tightening a rule applies at once. Loosening it (a higher
  limit, a weaker mode, a removed app or block window) is deferred by a delay
  that defaults to 24 hours. Lowering the delay is itself delayed. The split is
  pure Kotlin in `data/PolicyRatchet.kt` and is unit tested.
- **Approval gate.** If you name an accountability partner, their approval
  replaces the timer: approved changes apply at once, rejected ones are
  dropped. Waiting it out is not an option in that mode (`data/ApprovalGate.kt`).
- **Shared limit across devices.** Both clients write minutes to
  `users/<sync code>/usage_days/<local date>`. The day is keyed by local date on
  both platforms, so it rolls over at local midnight everywhere. Focus sessions
  and scheduled block windows apply to every device on the same code.
- **Firestore security rules.** Clients sign in anonymously and must join a
  per-tree `members` allowlist before they can read or write it. Trees cannot be
  listed. Friendships, approval requests and challenges have field-level rules,
  so for example only the named partner can approve a request. See
  [Security model](#security-model).
- **Over-the-air updates.** The Android app reads the latest GitHub Release,
  downloads the APK, checks it against an optional `.apk.sha256` sidecar and
  installs it through a `PackageInstaller` session. The desktop agent updates
  through `electron-updater` and the release's `latest.yml`.
- **Fails closed.** Firestore offline persistence keeps the last policy and
  usage, a local minute counter takes over when Firestore is unreachable, and a
  watchdog records and alerts when protection was off.

Android source lives under `android/app/src/main/java/com/focuslock/`.

## Features

Android:

- Daily limit with optional extensions, focus sessions and scheduled block
  windows (time range plus weekdays).
- Per-app modes: off, friction only, daily limit, hard block.
- Category budgets (a shared budget for a group of apps) and an overall phone
  cap across every app outside an allow-list.
- Reels and Shorts modes: off, quota, one at a time, block, plus a daily reel
  limit.
- Session chunking: after a set number of minutes of use, a forced break.
- Insights with an hour-of-day heatmap, streaks and a consistency score.
- Google sign-in linking, friend codes, a friend leaderboard and group
  challenges.

Windows agent:

- Checks the active window every 4 seconds with `active-win` and matches
  process names and browser URLs against the policy.
- Closes a blocked browser tab with a real Ctrl+W (SendInput through a
  PowerShell helper) or ends a blocked app with `taskkill`. A sweep every 30
  seconds also ends blocked apps running in the background.
- Tray app with a dashboard for policy, todos, focus sessions, weekly usage and
  streak.
- In the installed build, a scheduled task relaunches the agent if it is
  killed.

## Tech stack

| Part | Stack |
|------|-------|
| Android app | Kotlin, Android Views, Material 3, minSdk 28, targetSdk 35 |
| Android platform APIs | AccessibilityService, UsageStatsManager, overlay windows, DeviceAdminReceiver, PackageInstaller |
| Windows agent | Electron, Node.js (ES modules), `active-win`, PowerShell helpers |
| Backend | Firebase Firestore and Firebase Auth (anonymous, plus Google sign-in on Android) |
| Packaging | Gradle with AGP 8.13, electron-builder (NSIS installer), electron-updater |
| Tests and CI | JUnit 4, `node:test`, GitHub Actions |

## Architecture

```mermaid
flowchart LR
    subgraph Phone["Android app"]
        Poller["UsageMonitorService<br/>usage-stats poller"]
        A11y["FocusAccessibilityService<br/>(reel surfaces only)"]
        Engine["PolicyEngine and PolicyRatchet<br/>(pure Kotlin)"]
        Overlays["Friction, lock, timer<br/>and break overlays"]
        Updater["UpdateChecker"]
        Poller --> Engine
        A11y --> Engine
        Engine --> Overlays
    end

    subgraph PC["Windows agent"]
        Loop["agent.js<br/>active window loop"]
        Logic["logic.js<br/>(pure JS)"]
        Enforce["Ctrl+W or taskkill"]
        Dash["Dashboard"]
        Loop --> Logic --> Enforce
    end

    subgraph Firebase["Firebase"]
        Auth["Anonymous Auth"]
        FS[("Firestore<br/>users/sync-code/...")]
        Rules["firestore.rules"]
        Rules -. guards .-> FS
    end

    GH["GitHub Releases"]

    Engine <-->|policy, usage, focus session| FS
    Loop <-->|realtime listeners| FS
    Dash -->|policy, todos| FS
    Phone --> Auth
    PC --> Auth
    Updater -->|APK and sha256| GH
    PC -->|electron-updater| GH
```

Firestore layout under `users/<sync code>`:

| Path | Holds |
|------|-------|
| `policy/global` | limits, target apps and domains, block windows, app modes, categories, overall cap, reel settings |
| `usage_days/<local date>` | used minutes, opens, extensions used, per-category minutes, reel counts |
| `focus_session/current` | active flag and end time |
| `streak/current`, `todos`, `events` | streak, shared todo list, usage records |

More detail is in [docs/architecture.md](docs/architecture.md).

## Install from Releases

The demo is the APK and the Windows installer on the
[Releases page](https://github.com/dhruv4740/focuslock/releases).

Android:

1. Download `app-release.apk` from the latest release and install it. You will
   need to allow installs from your browser or file manager.
2. Android 13 and later grey out the Accessibility toggle for sideloaded apps.
   Open App info for FocusLock, tap the menu in the top right, choose **Allow
   restricted settings**, then turn Accessibility on.
3. Continue from step 3 of [Android setup](#android-setup).

Releases v0.3.1 and earlier were signed with a key that has since been retired.
Android will not update over an install signed with a different key, so
uninstall an old version first.

Windows:

1. Download `FocusLock-Setup-<version>.exe` and run it. The installer is not
   code signed, so SmartScreen shows an unknown publisher warning.
2. The agent starts in the system tray and registers itself to start at login.
3. Set the same sync code as your phone in **Settings**.

## Sync code

All data lives under `users/<sync code>/...` in Firestore. The sync code is how
accounts are separated:

- Put the **same** sync code on your phone and your PC and they stay in sync
  (shared limit, todos, focus sessions, streak).
- Someone else picks **their own** sync code and their data is separate.

Where to set it:

- **Phone:** FocusLock app, **Settings** tab, **Sync Code** card, type a code
  (for example `my-code-01`), **Save**.
- **Desktop:** FocusLock agent, **Settings** tab, **Sync Code**, type the same
  code, **Save & Restart** (the agent relaunches to apply it).

Codes are normalized the same way on both platforms (lowercased, spaces and
symbols become `-`), so `My Code 01` and `my-code-01` are the same account. If
left blank, the desktop agent uses `user_default`. A phone that still has the
old shared `user_default` code is moved to a private code made from its device
ID, so set your own code on both devices to pair them.

## Build from source

### Android setup

Needs JDK 17. Android Studio is the easiest route.

1. Open `android/` in Android Studio and let Gradle sync, or build from the
   command line: `cd android && ./gradlew assembleDebug`.
2. Install the app on a **physical** device. Overlays and Accessibility do not
   work well on emulators.
3. Open the app and grant **Usage Access**, **Accessibility**, **Display over
   other apps** and **Notifications**.
4. Set your **Sync Code** in **Settings**.
5. In **Rules**, open **Blocking Rules**, add the apps to limit (package names
   such as `com.instagram.android`) and set a daily limit. Then tap **Start
   Monitor** in **Settings**.

Without `android/keystore.properties` the build uses the default debug key.
Release signing is described in [docs/UPDATES.md](docs/UPDATES.md).

### On-demand Accessibility (one-time setup)

FocusLock keeps its Accessibility service **off** except while a reel surface
(Instagram Reels or YouTube Shorts) is in front. Time limits, friction and the
lock overlay do not need it; they run off the usage-stats poller. Once per
install:

1. OnePlus or OxygenOS only: Developer options, turn on **Disable system
   optimisation**.
2. `adb shell pm grant com.focuslock android.permission.WRITE_SECURE_SETTINGS`

Without the grant nothing parks and the service stays on all the time, so
banking apps will refuse to run.

### Budgets (Android)

Open **Rules**, then **Budgets**.

- **Category budgets:** a shared daily budget for a group of apps. Modes are
  *Limit* (friction, then lock) and *Hard block*. An app is over its limit when
  its category budget **or** the global daily limit is used up. "Add Games"
  finds installed games (`ApplicationInfo.category`), and the app pickers list
  games first. No categories means only the global limit applies.
- **Overall phone cap:** total foreground time across every app except the
  allow-list, FocusLock, the launcher and system UI, read from usage stats.
  *Friction only* (default) sends every app outside the allow-list through the
  friction gate once over the cap; *Hard block* shows the lock overlay. The
  allow-list defaults to the phone's dialer, SMS, contacts, camera, maps, clock
  and settings apps. Add banking apps with **Add apps**.
- **Ratchet:** both follow the normal rules. Tightening applies at once.
  Raising a limit, lowering a mode, removing a category or app, or adding to
  the cap allow-list (while the cap is on) is delayed or needs partner
  approval.

The Windows agent does not read these fields and leaves them untouched when it
saves the policy.

### Windows agent setup

Needs Node.js 22, and Windows for enforcement.

1. `cd windows-agent`
2. `npm install`
3. `npm start` (launches the Electron app in the system tray).
4. Set your **Sync Code** in Settings, configure the policy and keep it
   running.

Optional: `npm run install-startup` registers a scheduled task so the agent
starts with Windows (`npm run remove-startup` to undo). `npm run dist` builds
the NSIS installer. See [windows-agent/README.md](windows-agent/README.md) for
the CLI commands.

### Firestore rules

Deploy with `firebase deploy --only firestore:rules`. Read the rollout order in
[docs/UPDATES.md](docs/UPDATES.md) first, or devices that have not joined the
allowlist yet get locked out.

## How enforcement works

- **Daily limit:** minutes on target apps and sites add up in
  `usage_days/<local date>`. Once used minutes reach the effective limit
  (daily limit plus granted extensions times extension minutes), blocking
  starts.
- **Focus session:** `focus_session/current` blocks **all** targets on every
  device until it ends.
- **Scheduled block windows:** time ranges plus a weekday mask block all
  targets inside those windows.
- **Friction first:** on Android, opening a target first shows the friction
  sequence before access. The lock overlay appears once the limit is hit.

## Tests

```
(cd android && ./gradlew testDebugUnitTest)
(cd windows-agent && npm test)
```

The Android tests are plain JUnit 4 on the pure logic, including the policy
engine, ratchet, approval gate, budgets, streaks, insights, reel detection,
enforcement health, session chunking and the update version check. The agent
tests use `node:test` on `src/logic.js` (limits, URL matching, block windows,
dates) and need no installed dependencies.

CI (`.github/workflows/ci.yml`) runs both suites on every push and pull
request. Pushing a `v*` tag runs `.github/workflows/release.yml`, which runs the
tests again, builds the signed APK and the Windows installer, and publishes a
GitHub Release.

## Security model

- **Auth:** both clients sign in with Firebase Anonymous Auth before any read
  or write. No rule grants access to a user who is not signed in.
- **Sync trees:** `users/{code}` can be fetched by id but not listed. The first
  client creates it with itself as the only member. Others may add only
  themselves, one at a time, up to 10 members. Everything under the tree needs
  membership. The sync code is the pairing secret: anyone who knows it can
  join, and any member can prune stale members.
- **Social data:** `profiles` and `leaderboards` are readable by any signed-in
  user and writable only by their owner. A friendship is readable only by its
  two people, starts as pending, and only the person who did not send it can
  accept it.
- **Policy change log:** `policy_changes` is append-only. Nobody can edit or
  delete their own loosening history.
- **Approval requests:** only the owner can create one, and only as pending.
  Only the named partner can move it to approved or rejected, and no other
  field may change. No deletes.
- **Challenges:** created once, never edited. Only participants can read a
  challenge or its progress.
- **Keys:** the Firebase web API keys in the clients are public identifiers;
  access is controlled by the rules above. The release signing keystore is not
  in the repo. CI decodes it from repository secrets. An earlier keystore was
  committed by mistake and has been rotated, which is why releases v0.3.1 and
  earlier cannot be updated in place.

## Limits

- The ratchet and partner approval are enforced by the Android client, not by
  Firestore rules. The Windows dashboard saves the policy directly, without the
  delay.
- The Windows agent ignores category budgets, the overall cap and the reel
  settings.
- Reel detection matches internal Instagram and YouTube view IDs. A redesign
  can stop it matching. It then fails open (no detection), never a wrong block.
- Browser tabs are closed only when they are in the foreground. Background
  apps are swept every 30 seconds.
- Aggressive OEM battery managers (ColorOS, MIUI and others) can kill
  background services. Exclude FocusLock from battery optimization if
  enforcement stops.
- Device admin cannot stop an uninstall. It only shows a warning while a block
  is active.
- Not on the Play Store. Sideloading needs the restricted settings step above,
  and the Windows installer is unsigned.

## Battery notes (Android)

With the adb grant, the Accessibility service is parked outside reel surfaces
and the usage-stats poller runs once a second only while the screen is on. The
overall cap is recounted about every 20 seconds, policy is refreshed at most
every 15 minutes (limits are still checked on each app open), and the
per-minute timer runs only while a target app is in the foreground.

## Docs

- [docs/architecture.md](docs/architecture.md): data model, reel detection,
  budgets, offline behavior.
- [docs/UPDATES.md](docs/UPDATES.md): versioning, release signing, OTA updates,
  rules rollout.
