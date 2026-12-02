# Starting a repository in Go

The example this comes from uses gqlgen's conventions and the usual `internal/` layout, with no `src/` folder.

## Layout

```
/internal
  /domain
    /course            an entity and its builder, one package per entity
  /infra
    /httpx             the HTTP provider, with /httpxtest for its mock
    /clock             the clock provider, with /clocktest for its mock
    /courseapi         how to reach one source, with /courseapitest for example answers
  /presentation
    /server            the server's settings
/graph                 schema files and one resolver file per owner
/tools                 check-imports.sh
main.go                the app
entrypoint
go.mod
```

With several apps, `main.go` and `/graph` move under `cmd/<app>`. The resolvers in `/graph` are presentation code wherever they sit.

## The entrypoint

`go/entrypoint` in this folder meets the contract as a shell script. Copy it to the repository root and keep it executable. In the example, `test` and `check` were run through it. `run` and `check-config` need a `main.go`, which the example did not have.

## The check

`internal/` keeps other modules out, and the compiler rejects import cycles. A script covers the rest by reading `go list`, and `check` runs it after `gofmt` and `go vet`.

Copy `go/check-imports.sh` from this folder to `tools/check-imports.sh`, keep it executable, and set `module` in it to the module path in `go.mod`. Each failure it prints says which rule was broken and why the rule exists. It already covers features, so it needs no change when the repository gains them. A passing run ends with `import rules hold`.
