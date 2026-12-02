---
paths:
  - "**/Dockerfile"
  - "**/Dockerfile.*"
  - "**/dockerfiles/**"
---
# Image

Applies when reading or writing a Dockerfile in a repository that has an `entrypoint`.

- The image's entrypoint is the repository's `entrypoint` and its default command is `run`. Starting the app any other way makes a second way to run it, and the two drift apart.
- Nothing that differs between environments is built into the image. No environment file is copied in, and no `ENV` line holds an address or a secret. Settings arrive when the container starts.
- Apps that build the same way share one Dockerfile and take the app as a build argument. A second Dockerfile is for an app that builds differently.

Starting one from a template: Skill(repo-architecture:starting-a-repository).
