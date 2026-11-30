import click

from neoload_cli_lib import docker_lib, rest_crud


@click.command()
@click.argument('command', required=True,
                type=click.Choice(['up', 'down', 'clean', 'forget', 'install', 'uninstall', 'status']))
@click.option('--no-wait', is_flag=True,
              help="Do not wait for controller and load generator in zones api", default=False)
def cli(command, no_wait):
    """Use the local Docker to bring your own infrastructure for a test: a controller and load generators in containers.

    This feature is not supported by NeoLoad: your own Docker configuration is out of scope for support.

    \b
    - up / down: start or remove the containers of the configuration
    - install / uninstall: add or remove a step of the run command that starts the containers when the controller zone of the test is docker.zone and empty, and removes them at the end of the test
    - forget: remove containers from the list that down removes
    - clean: remove every container created by neoload-cli, forgotten ones included
    - status: show the configuration and the containers

    Configuration, set with neoload config set key=value:

    \b
    - docker.controller.image (default: neotys/neoload-controller:latest)
    - docker.controller.default_count (default: 1)
    - docker.lg.image (default: neotys/neoload-loadgenerator:latest)
    - docker.lg.default_count (default: 2)
    - docker.zone (default: defaultzone)
    """
    rest_crud.set_current_command()
    if command == "install":
        docker_lib.install()
    elif command == "uninstall":
        docker_lib.uninstall()
    elif command == "status":
        docker_lib.status()
    elif command == "up":
        docker_lib.up(no_wait)
    elif command == "down":
        docker_lib.down()
    elif command == "clean":
        docker_lib.clean()
    elif command == "forget":
        docker_lib.forget()
