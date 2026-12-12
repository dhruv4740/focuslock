# Draft layout for C:\dev (v6, nothing moved yet)

`D:` = OneDrive\Desktop, `Docs:` = OneDrive\Documents, `~` = C:\Users\hp. Folders with a GitHub repo take the repo's name. Absolute paths inside project notes (CLAUDE.md, AGENTS.md, handoffs, .bat, .vscode) get updated during the move.

## Rules: ask in order, stop at the first yes
1. **collab**: Is the GitHub repo owned by someone other than dhruv4740?
2. **internship**: Did you make it during or for an internship (e.g. the Blink growth tools), or is it for getting work (applications, job hunt)?
3. **college**: Did a course, lab, exam or teacher ask for it?
4. **projects**: Is it something you built (site, web app, Android/Windows app, extension, bot, script) that is on your GitHub *and* still alive: you use it, show it, or are still building it?
5. **extras**: Something you built that has no GitHub repo, or that you no longer use (incl. Arduino, PC scripts).
6. **scratch**: Duplicate copy, leftover, or temporary.
7. **_vault**: Secrets or data backups.

Ties: one repo is one folder, never split; if it does two things, file it by its main purpose. Helper folders go inside or next to their project, never in a separate category. A project moves between projects and extras when it comes alive or goes quiet.

## collab
| New name | From |
|---|---|
| DarkSentinel | D:\DarkSentinel (keeps its name; the repo is called `demo_website`) |
| rsr_website | Docs:\rsr_website |
| kharghar-hacks | ~\kharghar-hacks |
| beyond_hosted | Downloads\beyond_hosted\beyond_hosted |
| Vision_website | Docs:\GitHub\Vision_website |
| hexfence | Downloads\final_hexfence (2)\final_hexfence\hexfence_merged |
| crane-sim | ~\Crane_sim_leveldesign; Docs:\crane sim → crane-sim\blender (`blender/` added to .git/info/exclude) |

## internship
| New name | From |
|---|---|
| job-hunt | D:\internship (renamed so the path isn't internship\internship) |
| blink_email_automation | D:\outreach (Blink affiliate outreach engine) |
| linkbuilding | D:\linkbuilding (Blink link building) |
| reddit-growth-copilot | D:\reddit chrome extension (Blink Reddit growth; plain copy, git clone deleted 2026-11-15) |
| reddit_account_creation | Docs:\reddit_account_creation (Blink Reddit account work) |
| reddit-personal-dashboard | Docs:\reddit-personal-dashboard (built to get Reddit API access for the Blink work) |

Each sits next to job-hunt, not inside it: job-hunt has its own CLAUDE.md/AGENTS.md, which Claude would also load in any repo nested under it.

## college
| New name | From |
|---|---|
| wp2lab | Documents\antigravity\silly-heisenberg (git worktree repair for ~\.gemini\antigravity\worktrees\silly-heisenberg\*) |
| wp2lab-experiments\* (14) | Documents\antigravity\* other folders, incl. delightful-pythagoras (IA2 hotel, 573 MB) |
| somaiyasat-dashboard | Documents\antigravity\noble-davinci (repo is also `wp2lab`; work on branch feat/somaiyasat-dashboard-wip) |
| mongodb-local | ~\mongodb-local (start-mongo.bat in wp2lab gets the new path) |
| tomatoapp | D:\tomatoapp |
| wp2, wp2expt | D:\wp2, D:\random sites\wp2expt |
| mlminiproj, dsa | D:\mlminiproj, Docs:\dsa |
| c-programs, cpp-programs, cpp-experiments, personal-c-programs, pic-experiments, eeee, ltspice, webdev | Docs:\* |
| academic-archive | ~\Academic Archive |
| labs-misc | D:\New folder |
| linux-experiment | ~\Linux_Experiment |
| final-submission-ia2 | D:\Final_Submission_IA2 |

## projects (on your GitHub and alive)
| New name | From |
|---|---|
| portfolio-room | D:\random sites\portfolio |
| portfolio-room-worktrees\pf-askfix, pf-home-d, pf-redirect, pf-release, pf-security, pf-truescale | ~\pf-* (git worktrees; repaired after move) |
| pf-prod | ~\pf-prod (separate clone, not a worktree) |
| focuslock | D:\new-focuslock |
| blackout | ~\blackscreen |
| password-manager | D:\password_manager |
| gaze-voice | D:\gaze-voice; D:\gaze-tests → gaze-voice\qa\reports, D:\phone-test → gaze-voice\qa\phone (`qa/` added to .git/info/exclude: repo is public) |
| expense-tracker | ~\expense-tracker |
| expense-tracker-backups | ~\expense-tracker-backups (next to the repo, not inside: real expense data, repo is public) |
| basketprice | D:\comparison |

## extras (no GitHub repo, or no longer used)
| New name | From |
|---|---|
| portfolio | ~\portfolio (old portfolio) |
| visionfinalwebsite | ~\visionfinalwebsite (index reset) |
| raswebsite | D:\random sites\rasfinalwebsite |
| kerabeaute-desktop-homepage | ~\kerabeaute-desktop-homepage |
| valentines | D:\random sites\valentines |
| period-tracker | ~\rove-period-tracker |
| reliability-intelligence-platform | ~\reliability-intelligence-platform |
| artemis, new-website, portfolio2, uipexpt, test, aiusecasewebsite, hackathons | D:\random sites\* |
| vision-website | D:\random sites\vision-website (2026 build, no repo) |
| investment-test | D:\investment-test |
| cryptochain | D:\cryptochain |
| aqi | D:\aqi |
| vayu-drishti-v2fe | Docs:\vayu-drishti-v2fe |
| railone | D:\railone |
| myjioapp | Docs:\myjioapp |
| pc-tuneup | D:\PC-Tuneup |
| arduino | Docs:\Arduino (sketches; Arduino IDE settings point to the new path) |
| tanttu | ~\tanttu (Shopify theme) |

## scratch (safe to delete later)
| What | From |
|---|---|
| duplicate copies | D:\random sites\my-portfolio, D:\random sites\vision new website, D:\random sites\vision website (2025), Docs:\GitHub → GitHub-outer (stale outer clone) |
| leftovers | ~\tmpscripts, ~\silly-backup, ~\whisper_work, ~\tmp-homed, ~\src → home-src, ~\public → home-public (stray Vite files) |
| portfolio temp folders | ~\pf-edit, pf-lh, pf-scratch, pf-shots, pf-resume-build, pf-dist-base |
| empty | Docs:\New project (empty repo), D:\hermes |

## _vault
| env-vault | ~\env-vault |

## Stays where it is
- Documents\Codex (incl. its eth_pramaan clone)
- Tool-owned: Docs:\ArduinoData (IDE data), ~\mitmproxy-venv and ~\whisper_env (venvs break when moved), ~\blenderkit_data, ~\.claude\cc-meter, ~\.codex, ~\.gemini, ~\.autoscroll (+ its backup; app data, moving could break the tool)
- Downloads leftovers, incl. reddit-growth-copilot and reddit-growth-copilot-main (downloaded copies) and cellbook-windows-installer (x2)
- Non-project: video edits, kbc photos, random files, certicates, quizitt, ar project, O+ Connect, filmmaking, datasets
- Empty: ~\flask, ~\New folder, Docs:\reddit-growth-copilot.worktrees
