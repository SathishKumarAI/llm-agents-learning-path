# `lessons/09_permissions/test_main.py`

## What this file does
It tests the question loop with a fake person: yes, no, always, an empty answer, and "always" for
a call that comes again.

## Why it exists
A permission prompt is only as good as the loop around it. The "always" bug of this lesson lived
in the loop, not in the policy. The policy tests passed; only this file caught it.

## How to think about it
A fake person is a list of answers and a list of questions asked. If the code asks more questions
than the test has answers, `pop` fails, and the test says "the person was asked too often".

## Block by block

### Block 1: the fake person

```python
def answers(*replies: str):
    """A fake person: returns the replies in order and records each question."""
    asked: list[str] = []
    queue = list(replies)

    def read(prompt: str) -> str:
        asked.append(prompt)
        return queue.pop(0)

    return read, asked
```

- **What:** `read` is the same shape as `input`: a prompt in, an answer out.

### Block 2: always, the second time

```python
command = {"command": "pip --version"}
model = fake_model(
    tool_call("run_command", command, "c1"), tool_call("run_command", command, "c2"), "done"
)
read, asked = answers("a")
lesson.run(lesson.make_agent(model, tmp_path, policy), policy, "check pip", read)
assert len(asked) == 1  # the second identical call ran with no question
```

- **What:** the model runs the same command two times. The person answers "a" once.
- **Why `pip --version`:** it is not on the allow list, so it asks. It is harmless, and it exists
  wherever this project's tests run.
- **History:** this test failed on the first version of `run` with `IndexError: pop from empty list`.

## Try it

1. Move the `always_allow` loop after `agent.invoke(Command(...))` in `main.py`. Run
   `uv run pytest lessons/09_permissions`. Check: only the "always" test fails.
