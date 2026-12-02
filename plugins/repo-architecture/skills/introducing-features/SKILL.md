---
description: 'Decides whether a repository that has only domain, infra and presentation should gain a features folder, and makes the change when it should. Claude otherwise adds the split as soon as a second piece of work arrives, renames or moves the existing code into a platform folder, or lets the first outside contribution land in the three parts, so load this before proposing, planning or making that change, and when a team that does not own such a repository asks to contribute to it.'
---

# Introducing features

For the team that owns a repository with the three parts and no `features` folder. Whether to split is the owner's decision, so ask before creating the folder.

## Keep the three parts when

- the repository is small, or
- mostly its own team changes it.

Nothing is missing in that state. One owner for the whole repository is enough, and the rules about features have nothing to check.

## Introduce features when

Other teams have started to contribute regularly. The split limits how far one team's change reaches into another team's work, and a repository with one team has no such boundary to protect. A new piece of work arriving is not a reason, and neither is the repository getting larger.

## The change

1. Create `features/`. Nothing is renamed and nothing moves: the three parts that are already there are the platform.
2. Record the owners as data in the code-owners file. The owning team owns the platform's parts, and each feature has exactly one owner.
3. Extend `./entrypoint check` so that no feature imports a peer, the platform never imports a feature, and a feature's domain and infra stay apart the way the platform's do. The configuration to add is in `${CLAUDE_SKILL_DIR}/references/python.md` and `java.md`. The Go script from the `starting-a-repository` skill already covers features.
4. Break each new rule once on purpose and run the check, so it is known to fail.
5. The outside team's work goes in as the first feature: the `adding-a-feature` skill.

## What stays in the platform

Code that more than one feature uses stays in the platform. Platform domain is kept small, because every feature that imports it is retested when it changes.
