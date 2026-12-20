# `lessons/28_evals/test_main.py`

## What this file does
It checks that each labelled answer points to a case with a reference, and that the set holds at
least 3 right and 3 wrong answers.

## Why it exists
A judge test with only right answers passes a judge that always says "right". Both kinds must be in
the set.

## Try it

1. Remove the three `False` answers. Check: the second test fails.
