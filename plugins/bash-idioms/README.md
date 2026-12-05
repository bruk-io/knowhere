# bash-idioms

How I write bash, as one skill: `bash-idioms:writing-bash-scripts`. One of the per-language idioms plugins, next to python-idioms and java-idioms.

It carries a script template and a helper library adapted from Samuel Leslie's [bash-script-template](https://github.com/ralish/bash-script-template) (MIT), ShellCheck and layout settings, and the conventions behind them: bash 3.2 for a stock Mac, an error trap that says which command failed, results on stdout and messages on stderr, and portable tools in place of GNU-only flags.

```sh
claude plugin install bash-idioms@knowhere
```

## Tests

```sh
uv run --with pytest pytest plugins/bash-idioms/tests
```

The tests check the templates against the rules a program can see, run ShellCheck through `uvx`, and confirm the error trap names the failing command.
