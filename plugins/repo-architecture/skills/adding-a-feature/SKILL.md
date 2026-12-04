---
description: 'Adds a feature (the code for one surface: its schema, decisions, shaping, resolver and tests) to a backend repository that has a features folder on top of domain, infra and presentation. Claude otherwise starts from the resolver, gives every feature infra of its own, reaches into a peer feature or puts shared code in the feature, so load this before planning, scoping, scaffolding or reviewing a new feature there.'
---

# Adding a feature

For a team adding its own surface to a repository that already has a `features` folder. In a repository with no `features` folder, the owning team decides first whether to have one: the `introducing-features` skill.

## Decide whether it is a feature

Two questions settle it before any file exists.

- **Does more than one feature need it?** Then it is platform. It goes in the platform's parts, with a platform owner, and it is not a feature.
- **Does it need data that nothing in platform infra reaches?** Then the feature gets infra of its own. That is a change the platform's owners review, so say so to the user before writing it. If platform infra already reaches the data, the feature's resolver calls the platform's request function and parser, and the feature has no infra.

## Build it from the inside out

Take the file names and the wiring from the nearest existing feature in this repository. The file each step lands in, and what is particular to the language, are in `${CLAUDE_SKILL_DIR}/references/python.md`, `go.md` or `java.md`.

1. Create the feature's folder and record its one owner in the code-owners file.
2. Write the schema. Extend a platform type with the feature's field and define the types that field returns. The platform's schema never refers to a feature's type.
3. Write the decisions as pure functions over platform entities, and unit-test them with plain values.
4. Write the shaping function that turns the result into the schema's type.
5. If the feature has settings, write their shape, default and parser in the feature's domain. Name each one under the feature, with its unit.
6. Write the resolver last among the feature's files. It is handed the parent the graph loaded, the providers and the settings, and it calls what the earlier steps wrote.
7. Mount the feature in the app, and hand its resolver what it needs.
8. Write one integration test that sends a query through the schema with the providers' mocks. It mocks providers and nothing else.
9. Run `./entrypoint test`, then `./entrypoint check`.

Starting from the resolver is how a decision ends up inside it.

## What the finished feature looks like

- It has domain and presentation. It has infra only under the second question above.
- Its unit tests use no mock, and its integration test mocks only providers. The number of mocks is the count of what the feature reaches outside.
- A change to it touches its own files, the app's mount, and nothing in the platform.

The checks stop a peer import, a domain that reaches infra, and impure code. They do not see a decision held in the resolver, so read the resolver once more before calling the feature done: it fetches, passes, acts on a value and shapes.
