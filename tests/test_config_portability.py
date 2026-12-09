"""A wheel must store user data outside its installed package directory."""
from pathlib import Path

from ticker_afterlife.config import _workspace_root


def test_real_checkout_default_requires_marker_and_source_layout(tmp_path):
    checkout = tmp_path / "checkout"
    package = checkout / "src" / "ticker_afterlife" / "config.py"
    package.parent.mkdir(parents=True)
    package.touch()
    home = tmp_path / "user"
    assert _workspace_root(package, home_setting=None, user_home=home) == home / ".ticker_afterlife"
    (checkout / "pyproject.toml").write_text('[project]\nname="ticker-afterlife"\n', encoding="utf-8")
    assert _workspace_root(package, home_setting=None, user_home=home) == checkout


def test_installed_package_ignores_ancestor_pyproject_without_checkout_layout(tmp_path):
    library = tmp_path / "install" / "Lib"
    package = library / "site-packages" / "ticker_afterlife" / "config.py"
    package.parent.mkdir(parents=True)
    package.touch()
    (library / "pyproject.toml").touch()
    home = tmp_path / "user"
    assert _workspace_root(package, home_setting=None, user_home=home) == home / ".ticker_afterlife"
    assert not (library / "data").exists()


def test_explicit_workspace_overrides_checkout_and_installed_defaults(tmp_path):
    package = tmp_path / "installed" / "ticker_afterlife" / "config.py"
    explicit = tmp_path / "chosen workspace"
    assert _workspace_root(package, home_setting=str(explicit), user_home=tmp_path / "user") == explicit


def test_relative_explicit_workspace_is_resolved_once_at_startup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _workspace_root(Path("installed/ticker_afterlife/config.py"), home_setting="chosen",
                           user_home=tmp_path / "user") == tmp_path / "chosen"


def test_blank_override_does_not_use_the_current_working_directory(tmp_path):
    package = tmp_path / "installed" / "ticker_afterlife" / "config.py"
    home = tmp_path / "user"
    assert _workspace_root(package, home_setting=" ", user_home=home) == home / ".ticker_afterlife"
