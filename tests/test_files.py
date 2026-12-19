import os
import sys
from pathlib import Path

import pytest

from agentkit.tools.files import OutsideRootError, make_file_tools, resolve_inside


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("a = 1\nb = 2\nc = 3\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# demo\nTODO: write docs\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def tools(root: Path) -> dict:
    return {t.name: t for t in make_file_tools(root)}


# --- the path guard ---


@pytest.mark.parametrize("path", ["../secret.txt", "src/../../secret.txt", "/etc/passwd"])
def test_resolve_inside_refuses_paths_outside_the_root(root, path):
    with pytest.raises(OutsideRootError):
        resolve_inside(root, path)


def test_resolve_inside_refuses_an_absolute_path_to_another_folder(root, tmp_path_factory):
    other = tmp_path_factory.mktemp("other") / "x.txt"
    with pytest.raises(OutsideRootError):
        resolve_inside(root, str(other))


def test_resolve_inside_accepts_a_path_inside_the_root(root):
    assert resolve_inside(root, "src/./app.py") == (root / "src" / "app.py").resolve()


@pytest.mark.skipif(sys.platform == "win32", reason="symlinks need admin rights on Windows")
def test_resolve_inside_refuses_a_symlink_that_points_outside(root, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "secret.txt"
    outside.write_text("key", encoding="utf-8")
    os.symlink(outside, root / "link.txt")
    with pytest.raises(OutsideRootError):
        resolve_inside(root, "link.txt")


# --- read ---


def test_read_file_numbers_the_lines(tools):
    assert tools["read_file"].invoke({"path": "src/app.py"}) == "1\ta = 1\n2\tb = 2\n3\tc = 3"


def test_read_file_reads_a_window_of_lines(tools):
    out = tools["read_file"].invoke({"path": "src/app.py", "offset": 2, "limit": 1})
    assert out == "2\tb = 2"


def test_read_file_says_when_the_file_does_not_exist(tools):
    with pytest.raises(FileNotFoundError, match="no file src/nope.py"):
        tools["read_file"].invoke({"path": "src/nope.py"})


# --- write and edit ---


def test_write_file_creates_parent_folders(tools, root):
    tools["write_file"].invoke({"path": "new/dir/x.txt", "content": "hi"})
    assert (root / "new" / "dir" / "x.txt").read_text(encoding="utf-8") == "hi"


def test_write_file_refuses_a_path_outside_the_root(tools):
    with pytest.raises(OutsideRootError):
        tools["write_file"].invoke({"path": "../escape.txt", "content": "x"})


def test_edit_file_replaces_one_exact_match(tools, root):
    tools["edit_file"].invoke({"path": "src/app.py", "old": "b = 2", "new": "b = 20"})
    assert (root / "src" / "app.py").read_text(encoding="utf-8") == "a = 1\nb = 20\nc = 3\n"


def test_edit_file_refuses_text_that_is_not_in_the_file(tools):
    with pytest.raises(ValueError, match="not found"):
        tools["edit_file"].invoke({"path": "src/app.py", "old": "z = 9", "new": "x"})


def test_edit_file_refuses_text_that_matches_more_than_once(tools):
    with pytest.raises(ValueError, match="3 times"):
        tools["edit_file"].invoke({"path": "src/app.py", "old": " = ", "new": "="})


# --- list and search ---


def test_list_files_finds_files_by_pattern_with_forward_slashes(tools):
    assert tools["list_files"].invoke({"pattern": "**/*.py"}) == "src/app.py"


def test_search_finds_lines_with_file_and_line_number(tools):
    assert tools["search"].invoke({"pattern": "TODO"}) == "README.md:2: TODO: write docs"


def test_search_says_when_nothing_matches(tools):
    assert tools["search"].invoke({"pattern": "nothing-here"}) == "no matches"


def test_edit_file_names_a_missing_file_by_its_relative_path_only(tools, root):
    with pytest.raises(FileNotFoundError) as caught:
        tools["edit_file"].invoke({"path": "shop/shop.py", "old": "a", "new": "b"})
    # The model must not see the absolute path: it shows the user name and the folder layout.
    assert str(caught.value) == "no file shop/shop.py"
    assert str(root) not in str(caught.value)


def test_list_and_search_skip_tool_folders_like_git_and_venv(tools, root):
    for folder in (".git", ".venv", "node_modules", "__pycache__"):
        (root / folder).mkdir()
        (root / folder / "junk.py").write_text("TODO: not yours", encoding="utf-8")
    assert tools["list_files"].invoke({"pattern": "**/*.py"}) == "src/app.py"
    assert tools["search"].invoke({"pattern": "TODO"}) == "README.md:2: TODO: write docs"
