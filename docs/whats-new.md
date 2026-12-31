# What's new in NeoLoad 2026.3

Write the test as YAML, prove it on your machine with one virtual user, then run that same file at scale.

## A fast local check loop

`neoload checkvu` replays your test with one virtual user on your machine, before you use any dedicated load generator. It validates the as-code file, runs each user path once, and exits with 0 only when every user path passes. That is the loop you, or an AI agent, use to generate, check, and fix.

[neoload checkvu](commands/checkvu.md) · [Quick start](quick-start.md)

## Let an AI agent build the test, end to end

Download the design workspace from the Tricentis Support Hub, open it in your AI coding agent, and describe your application. The agent reads your sources, or explores and records the running application itself. It writes the YAML, then checks and fixes it with `neoload checkvu` until it passes. It asks you only what it cannot infer.

[Download the design workspace](https://support-hub.tricentis.com/downloads.do?number=DOW0010285)

## Or write it yourself

NeoLoad tests are plain YAML files, versioned and reviewed with your application code. Declare the as-code `$schema` in the YAML and your IDE validates and completes them as you type.

[`$schema`](dsl/index.md#schema) · [As-code DSL reference](dsl/index.md)

## Same test, any scale

The same YAML you check on your laptop runs from any CI/CD pipeline on NeoLoad Web. SLA results are published as JUnit tests, so a performance regression fails the build.

[neoload test-results junitsla](commands/test-results.md) · [Automate as-code checks in your pipeline](https://docs.tricentis.com/neoload-web-2026.3/en-us/content/as_code/automate_as_code_ci.htm)
