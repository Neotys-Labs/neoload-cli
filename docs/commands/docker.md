# neoload docker

Start a controller and load generators on the local Docker to run a test.

!!! note "Generated section"
    The *Usage and options* section below is generated from the Click definitions of neoload-cli by `mkdocs-click`. The rest of the page is hand-written.

## Usage and options

::: mkdocs-click
    :module: neoload_cli_ref
    :command: docker
    :prog_name: neoload docker
    :style: table
    :depth: 2

!!! warning "Experimental, not supported"
    The help of the command says it: your own Docker configuration is out of scope for NeoLoad support.

## Examples

```bash
neoload docker status
neoload config set docker.controller.image=neotys/neoload-controller:<version> docker.lg.image=neotys/neoload-loadgenerator:<version>
neoload docker up
neoload run
neoload docker down
```

## Details

- Use it on a development workstation or a Docker-in-Docker CI node, when no controller and load generators are available for the test ("bring your own infrastructure").
- `install` adds a step to [`run`](run.md): when the controller zone of the test settings is `docker.zone`, it starts one controller and the number of load generators of the test settings in that zone, then removes the containers at the end of the test. `uninstall` removes that step.
- `up` / `down` start and remove the containers by hand; their number comes from `docker.controller.default_count` (default 1) and `docker.lg.default_count` (default 2). `--no-wait` does not wait for them to appear in the zones of NeoLoad Web.
- `forget` removes containers from the list that `down` deletes; `clean` deletes every container created by the CLI, forgotten ones included. `status` prints the configuration and the containers.
- Configuration (`neoload config set`): `docker.controller.image` (default `neotys/neoload-controller:latest`), `docker.controller.default_count` (1), `docker.lg.image` (default `neotys/neoload-loadgenerator:latest`), `docker.lg.default_count` (2), `docker.zone` (default `defaultzone`).
- The controller and the load generators must be the same NeoLoad version.
- The Docker CLI must be installed; the CLI uses the configured Docker daemon. A Docker-in-Docker context is detected automatically; on a workstation, Docker Desktop is enough. Not supported with Docker for Windows.

```bash
neoload docker install
neoload login "$NEOLOAD_TOKEN" \
        test-settings --lgs 2 --scenario sanityScenario create NewTest1 \
        project --path tests/neoload_projects/example_1 upload \
        run
```

Replace `<version>` with the NeoLoad version of your NeoLoad Web, the same for both images.
