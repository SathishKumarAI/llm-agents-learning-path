# `src/agentkit/tools/__init__.py`

## What this file does
It makes `agentkit/tools/` a package. It holds no code.

## Why it exists
Tools are the largest group of code in an agent. Lesson 08 adds file and shell tools, lesson 11
adds SQL, lesson 21 adds web, lesson 22 adds a browser. One file for each tool family keeps each
file small, so a change to one tool means one small file to open.

## How to think about it
Import each tool from its own module: `from agentkit.tools.calculator import calculator`. Do not
collect all tools here. A central list would import Playwright (lesson 22) for an agent that only
needs a calculator.

When this folder has more than 4 tool files, it gets a `README.md` with a change to file table.
