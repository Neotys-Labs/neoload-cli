import click

from commands import test_results
from neoload_cli_lib import running_tools, user_data, tools, rest_crud


@click.command()
@click.argument("name_or_id", type=str)
@click.option('--return-0', 'return_0', is_flag=True, default=False,
              help="Exit with 0 when the test completes, even if SLAs failed. A test that does not complete still exits with 2")
def cli(name_or_id, return_0):
    """Wait for the end of a test and exit with its verdict."""
    rest_crud.set_current_command()
    if not name_or_id or name_or_id == "cur":
        name_or_id = user_data.get_meta(test_results.meta_key)

    id_ = tools.get_id(name_or_id, test_results.__resolver)

    running_tools.wait(id_, not return_0, data_lock={})
