# `tests/test_files.py`

## What this file does
It tests the path guard and the five file tools in a temp project folder.

## Why it exists
The path guard is a security boundary. Its tests are the attacks it must stop: `..`, `src/../..`,
absolute paths, a path to another temp folder, and a link that points outside.

## How to think about it
Each test gets a new temp folder with two files (`tmp_path` fixture). So no test can change your
real files, and no test depends on another.

## Block by block

### Block 1: the attacks

```python
@pytest.mark.parametrize("path", ["../secret.txt", "src/../../secret.txt", "/etc/passwd"])
def test_resolve_inside_refuses_paths_outside_the_root(root, path):
    with pytest.raises(OutsideRootError):
        resolve_inside(root, path)
```

- **What:** three paths that leave the root in three different ways.

### Block 2: the link

```python
@pytest.mark.skipif(sys.platform == "win32", reason="symlinks need admin rights on Windows")
def test_resolve_inside_refuses_a_symlink_that_points_outside(root, tmp_path_factory):
```

- **What:** a link inside the root that points to a file outside it.
- **Why skipped on Windows:** making a link on Windows needs admin rights or developer mode. CI runs
  on Linux, so the test runs there on each pull request.

### Block 3: no full path in errors

```python
assert str(caught.value) == "no file shop/shop.py"
assert str(root) not in str(caught.value)
```

- **What:** the error for a missing file shows the path the model sent, not the disk path.
- **Why:** this test failed first. The old error showed `C:\Users\<name>\AppData\...` to the model.

### Block 4: skip tool folders

```python
for folder in (".git", ".venv", "node_modules", "__pycache__"):
    (root / folder).mkdir()
    (root / folder / "junk.py").write_text("TODO: not yours", encoding="utf-8")
```

- **What:** puts a file that matches both the glob and the search in each folder that must be
  skipped. The results must still show only the user's files. This test also failed first.

## Try it

1. Add `"src\\..\\..\\x"` (Windows separators) to the attack list. Check: it is refused on Windows.
