# Lesson 18: skills

## Goal

At the end of this lesson, you can:

1. Write a skill: a folder with `SKILL.md` (front matter and instructions) and extra files.
2. Show the agent only each skill's name and description, and load the full text on demand.
3. Keep `read_skill_file` inside the skill's folder.
4. Measure when a skill helps, and when loading on demand is cheaper than putting everything in
   the prompt.

## Concept

A tool lets an agent **do** something. A skill teaches it **how** to do a task well: the steps, the
rules, the format. Claude Code uses the same layout:

```text
skills/
  refund-calculator/
    SKILL.md        front matter: name, description; then the steps
    examples.md     extra file, read only if needed
  monthly-report/
    SKILL.md
```

```mermaid
sequenceDiagram
  participant A as agent
  participant S as skills
  Note over A: system prompt: "- refund-calculator: Work out the refund ... (1 line)"
  A->>S: load_skill("refund-calculator")
  S-->>A: the 5 steps (and: "Files in this skill: examples.md")
  A->>S: read_skill_file("refund-calculator", "examples.md")  (only if needed)
  A->>A: query, calculator, answer
```

**Progressive disclosure.** Many skills can exist, and the agent pays for each skill's body only in
the run that uses it. Only the `description` is always in the prompt. So the description must say
**when** to use the skill: "Use for any question about how much money a customer gets back."

## Code walk

| File | What it does |
|---|---|
| `skills/*/SKILL.md`, `skills/refund-calculator/examples.md` | The two skills of this lesson |
| `src/agentkit/skills.py` | `discover_skills`, `skills_prompt`, `load_skill` and `read_skill_file` |
| `main.py` | 3 questions in 3 modes: no skills, all bodies in the prompt, load on demand |
| `test_main.py`, `tests/test_skills.py` | Front matter, names, the prompt, the path guard, a scripted load |

## Run it

```bash
uv run python lessons/18_skills/main.py ollama:qwen38-27b
```

Real run on 2026-12-19, `qwen38-27b`, `temperature=0`, the same 3 questions in each mode:

| Mode | System prompt (tokens, approx.) | Score | Input tokens, 3 questions | Time |
|---|---|---|---|---|
| no skills | 23 | **1/3** | 11,373 | 133.6 s |
| all bodies in the prompt | 320 | 3/3 | **9,332** | 31.1 s |
| load on demand | 126 | 3/3 | 12,840 | **28.9 s** |

In "load" mode the agent loaded the right skill each time: `refund-calculator` for both refund
questions, `monthly-report` for the report.

What the numbers say:

1. **Skills fix knowledge, not intelligence.** With no skill, the model said the Kid Spark refund was
   the full $310, because it did not know the 30-day rule. With the skill, it gave $0 with the rule.
2. **With 2 small skills, "all in the prompt" is cheaper.** Each `load_skill` is one more model call.
   Loading on demand pays when there are many skills or long ones. A rough count: 50 skills of about
   150 tokens each are about 7,500 tokens in every call, against about 2,500 for 50 description lines.
3. **No skills was slow** (133.6 s), because the model searched the database for rules that are not
   in it.

### A bug in my judge, found by reading the answers

The first check for "the refund is 0" looked for the text `"0.00"`. The no-skill answer said
"**$310.00**", which contains `"0.00"`, and the check passed it. The real score of "no skills" is
1/3, not 2/3. The check now uses a regular expression that needs a `0` with no digit before it, and a
test keeps the `$310.00` case.

## What can go wrong

| Problem | Cause | Fix |
|---|---|---|
| `ValueError: x/SKILL.md: needs front matter between two --- lines` | No front matter | Start the file with `---`, `name:`, `description:`, `---` |
| `ValueError: ... name 'a' does not match the folder 'b'` | The name and the folder differ | Make them the same; the folder name is the skill's ID |
| The agent never loads a skill | The description does not say when to use it | Write "Use when ..." in the description |
| `OutsideRootError` from `read_skill_file` | A path outside the skill folder | Nothing: the guard worked |

## Exercises

1. Add a skill `warranty-claim` with steps for a warranty question. Ask "My frame cracked after 3
   years, what now?". Check: the agent loads it.
2. Make the `refund-calculator` description vague ("Refund stuff."). Check: does the agent still
   load it for the refund questions?
3. Add 20 empty test skills. Check: compare the "load" system prompt size with "inline".

Next: lesson 19, hooks: code that runs before and after each tool call.
