# Settings, environment files and the image

## Where a value comes from

A setting's default lives in code, and the process environment overrides it. Nothing else supplies a value.

| Where the app runs | What sets its environment |
|---|---|
| a developer's machine | an environment file at the repository root, which is never committed |
| a deployed environment | whatever deploys the app, with the secret store supplying the secrets |

How an app is deployed is outside this layout. The one requirement is that a deployed app receives its settings through the environment.

## The files

With one app:

```
.env               not committed
.env.example       committed
```

With several apps, one file per app per environment, so each app can run with the settings of the environment being worked on:

```
/.envs             not committed
  /<app>
    local.env
    staging.env
.env.example       committed
```

`.env.example` lists every variable the apps read, with a placeholder for each. Version control ignores `.env` and `.envs`.

## How an app loads its settings

1. It reads the environment once, at startup.
2. It runs every owner's parser and collects every problem. If there are any, it reports all of them together and does not start.
3. It constructs the providers with their settings, and hands each resolver its providers and its feature's settings.

The app's own settings check runs the first two steps and stops: `tools/check_config.py` in Python, `-check-config` in Go and `--check-config` in Java. `./entrypoint doctor` runs it as its last step. The reference for each language has the function that does this, and in each example it was run with two settings wrong and printed both.

Each owner's parser stops at its own first problem, so the report has one line per owner that found something wrong.

## Secrets

A secret is never committed. On a developer's machine it sits in the environment file, and in a deployed environment the secret store supplies it as an environment variable. A settings record marks which of its fields are secret, so that the logs and the record itself do not print them. None of the examples has a secret, so that marking has not been built in any of them.

## What the check and the pipeline cover

- `.env.example` lists exactly the variables the apps read. No example has this check yet.
- Version control ignores `.env` and `.envs`, and no secret appears anywhere in the repository.
- Before a rollout, the deploy pipeline runs the app's own settings check in the image, against the target environment, for example `docker run --entrypoint ./app <image> -check-config`. The repository's own check cannot see production values, so this is where a missing one is caught.

## The image

The image's entrypoint is the repository's `entrypoint`, and its default command is `run`:

```dockerfile
ENTRYPOINT ["./entrypoint"]
CMD ["run"]
```

A Dockerfile that ends this way sits beside each entrypoint template, as `python/Dockerfile`, `go/Dockerfile` and `java/Dockerfile` in this folder. Copy it to the repository root. None of the three has been built into an image, so build one and run the app's settings check in it before relying on it. For Python, the commands the image runs were run outside one: `uv sync --locked --no-dev`, then the settings check and `run` with no sync at start.

With several apps that build the same way, the one Dockerfile takes the app as a build argument, and `run` takes the app's name:

```dockerfile
ARG APP
ENV APP=${APP}
ENTRYPOINT ["./entrypoint"]
CMD ["sh", "-c", "exec ./entrypoint run \"$APP\""]
```

Apps that build differently get one Dockerfile each, in a `dockerfiles` folder at the root.
