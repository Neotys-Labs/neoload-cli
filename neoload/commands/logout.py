import click

from neoload_cli_lib import user_data


@click.command()
def cli():
    """Log out: remove the saved login (API URL, token, current test, result and workspace)."""
    user_data.do_logout()
    print("logout successfully")
