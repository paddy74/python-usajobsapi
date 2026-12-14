"""MkDocs hooks: set site metadata from the package and fix edit links.

Pages copied from repository-root files by the extrafiles plugin have no
source in the docs directory, so MkDocs gives them no edit link. Point
those pages at their root file instead.
"""

from mkdocs.config.defaults import MkDocsConfig  # pyright: ignore[reportMissingImports]
from mkdocs.structure.files import Files  # pyright: ignore[reportMissingImports]
from mkdocs.structure.pages import Page  # pyright: ignore[reportMissingImports]

from usajobsapi import _version as md

# Docs page -> repository-root source file. The changelog (written by
# semantic-release) and the license are left without edit links.
EDIT_SOURCES = {
    "index.md": "README.md",
    "about/conduct.md": "CODE_OF_CONDUCT.md",
    "about/security.md": "SECURITY.md",
}


def on_config(config: MkDocsConfig):
    """Set the site name, author and copyright from package metadata."""
    config.site_name = f"{md.__title__} {md.__version__}"
    config.site_author = md.__author__
    config.copyright = f"Copyright &copy; {md.__copyright__}"

    return config


def on_page_markdown(
    markdown: str, *, page: Page, config: MkDocsConfig, files: Files
) -> str:
    """Point edit links of pages copied from root files at those files."""
    source = EDIT_SOURCES.get(page.file.src_uri)
    if source and config.repo_url and config.edit_uri:
        page.edit_url = config.repo_url.rstrip("/") + "/" + config.edit_uri + source
    return markdown
