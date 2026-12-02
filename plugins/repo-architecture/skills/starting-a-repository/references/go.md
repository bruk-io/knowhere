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

`go/entrypoint` in this folder meets the contract as a shell script. Copy it to the repository root and keep it executable. `run` and `check-config` use a built binary named `app` when one sits beside the script, which is what the image holds, and `go run .` in a checkout. In the example, `test`, `check` and `check-config` were run through it, from source and from a built binary. `run` was not: the example's `main.go` stops short of serving the graph, because the gqlgen server was never generated.

## The check

`internal/` keeps other modules out, and the compiler rejects import cycles. A script covers the rest by reading `go list`, and `check` runs it after `gofmt` and `go vet`.

Copy `go/check-imports.sh` from this folder to `tools/check-imports.sh`, keep it executable, and set `module` in it to the module path in `go.mod`. Each failure it prints says which rule was broken and why the rule exists. It already covers features, so it needs no change when the repository gains them. A passing run ends with `import rules hold`.

## Settings

`main.go` runs every owner's parser and joins what they return, so every problem is reported at once. `os.Environ` and `os.LookupEnv` have the signatures it takes.

```go
func parseSettings(environ []string, lookup func(string) (string, bool)) (settings, error) {
	httpSettings, errHTTP := httpx.ParseSettings(environ)
	courseCard, errCourseCard := coursecard.ParseConfig(lookup)
	if err := errors.Join(errHTTP, errCourseCard); err != nil {
		return settings{}, err
	}
	return settings{http: httpSettings, server: server.ParseSettings(lookup), courseCard: courseCard}, nil
}

func main() {
	checkConfig := flag.Bool("check-config", false, "parse the settings, report every problem and stop")
	flag.Parse()

	parsed, err := parseSettings(os.Environ(), os.LookupEnv)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	if *checkConfig {
		fmt.Println("configuration ok")
		return
	}
	serve(parsed)
}
```

The environment files, secrets and the image are in `settings.md` in this folder, and `go/Dockerfile` is the image.
