---
title: "A power cut erased a repository Gitea had just created"
date: 2026-11-30
description: "Gitea said the repository was created. Twenty seconds later the power went out, and the repository could never be read again."
draft: false
---

You create a repository in Gitea. Gitea says it's done, shows the README, lists the first commit. Twenty seconds later the server loses power. After the restart the repository is still in the list, but it's gone for good: "The Git data underlying this repository cannot be read".

Watch it happen:

<video src="/blog/gitea-power-cut.mp4" controls muted playsinline preload="metadata"></video>

**What broke**
- Gitea answered "created", so the user moved on. Nothing told them the repository lived only in memory.
- After the restart nothing repairs it: not another restart, not `gitea doctor check --all --fix`. `git clone` fails too.
- The window is about 30 seconds after the creation, the time Linux waits before it writes data to disk on its own. A cut 40 s later did no harm.

**Why**
Gitea writes the first commit with `git`, and Git by default does not ask the disk to keep what it wrote. So the database says "this repository has a commit", while the disk holds an empty file where the branch should be. One line of config (`core.fsync=committed`) keeps the repository in the same run.

**How we found it**
Nobody wrote a test for this. [hydo](https://github.com/kakoc/hydo) ran Gitea in a virtual machine, with a browser that signed up, created a repository and clicked around on its own. Then it pulled the plug at different moments and checked afterwards that what Gitea had promised was still there. The run that broke repeats exactly every time, so the same command shows the same broken repository on any machine.

The report with every detail and the command that replays it: [go-gitea/gitea#40575](https://github.com/go-gitea/gitea/issues/40575).

**Try it on your system**
hydo is free and open source. Point it at your project's Docker Compose file and it breaks the system on purpose, the same way: [get started](https://github.com/kakoc/hydo#your-own-project).
