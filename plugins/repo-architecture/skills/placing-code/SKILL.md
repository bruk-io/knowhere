---
description: 'Decides which part (domain, infra, presentation or the app) and which level (the platform or one feature) a piece of backend code belongs in. Claude places code by its name or its caller, and by habits from clean and hexagonal architecture that are wrong here (a parser that returns the entity, a use-case layer, a decision left in a resolver, a builder that takes the source''s record), so load this before adding, moving, splitting or reviewing a function, type or module in a repository laid out as domain, infra and presentation, when the repository''s check fails on an import, and before advising on where something should live.'
---

# Placing code

For anyone writing or reviewing code in a repository that has `domain`, `infra` and `presentation`, with or without a `features` folder.

Decide the level first, then the part. The plugin's rules, once installed, state the short constraints for each part. This is the judgement they leave open.

## Level: the platform or one feature

- Code for one surface goes in that surface's feature.
- Code a second feature needs is platform. Move it when the second caller appears, and not before: every feature that imports platform domain is retested when it changes, so platform domain stays small.
- A peer import that fails the check is that second caller showing up. Move the code into the platform. Never import the peer, and never copy the function into both features.
- A repository with no features folder has one level, and only the part is left to decide.

## Part: what the code knows

Place code by what it has to know, never by its name or by who calls it.

| The code knows | It belongs in |
|---|---|
| how a source lays out its answer: field names, encodings, paths, status codes | infra, as a request function or a parser |
| how to perform one kind of I/O | infra, as a provider with its mock beside it |
| what the business allows: what makes an entity valid, a threshold, a decision | domain |
| what a consumer sees: a schema type, a label, a format | presentation, as the schema or a shaping function |
| the order of the calls for one request | presentation, as the resolver or handler |
| which implementation runs, or anything read from the environment | the app |
| a setting's shape, default and parser | beside the code that reads it: a provider's in infra, a feature's in its domain |
| a value that has to change without a deploy | infra, as a provider that fetches the flag. It reaches pure code as an argument |

Code that knows two rows is two functions.

When a case is close, ask which change would edit the code. The service renames a field: infra. The business starts to accept another currency: domain. The label's wording changes: presentation. A new address or credential: the app's environment, and no code.

## A resolver that has started holding a decision

The tells:

- it compares business values: a time against now, a status, an amount, a count
- it holds a literal threshold or a list of allowed values
- it could say why the request was refused
- its integration test needs a second case to cover a branch that no unit test reaches

Move the condition into a domain function that takes plain values and returns a value from a closed set. The resolver keeps one job, which is to act on that value. The new function gets a unit test with plain values and no mock.

## A builder that takes source-shaped data

The tells:

- a parameter is infra's record, a response or a raw mapping
- a parameter is spelled the way the service spells it
- domain parses a string, a date format or a nested object

Give the builder plain values in the business's own terms. The resolver reads the fields off infra's record and passes them one by one, and any parsing moves into infra's parser. The test for the result: when the service renames a field, no file in domain changes.

The mirror case is a parser that returns the entity. The tell is infra importing domain, and the fix is the same seen from the other side: the conversion leaves the parser, and the resolver hands the parser's fields to the builder.

## Other code in the wrong part

- A pure function reads the clock, randomness or the environment: the resolver reads it from a provider and passes the value down.
- A shaping function fetches or decides: the fetch moves up to the resolver, and the decision moves to domain.
- A domain function needs data it was not handed: the resolver fetches it first. When what to fetch depends on a decision, the decision returns a value that says so.
- A provider retries on a business condition: the condition is a decision in domain, and the provider only performs.
- The app holds a rule about the business: it moves to domain, and the app keeps the binding.

## When the check fails on an import

The message comes from the repository's own check, and it says which rule was broken. The check judges the whole tree, so an import that was already there fails it too, and removing it is the way out. The import is never the thing to repair, so do not alias it, re-export it through a third module, make it lazy, move it into a neighbouring file in the same part or add an exception to the check's configuration. Re-place the code that needed it:

- Domain reaches for infra, or infra for domain: the value crosses in presentation. The resolver calls infra and hands plain values to domain.
- A feature reaches for a peer: the level section above.
- The platform reaches for a feature: the dependency points the wrong way. The feature extends the platform's schema and imports the platform's types, and the platform stays unaware of it.

## After the move

Pure code gets a unit test with plain values and no mock. A mock in a unit test means something that performs is still inside. Run `./entrypoint check` for the rules a single edit cannot show, such as purity.
