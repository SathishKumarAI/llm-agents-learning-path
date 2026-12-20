import importlib.util
from pathlib import Path

# Lessons are folders, not packages, so load main.py by its path.
_spec = importlib.util.spec_from_file_location("lesson28_main", Path(__file__).with_name("main.py"))
assert _spec and _spec.loader
lesson = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lesson)


def test_each_labelled_answer_belongs_to_a_case_with_a_reference():
    for case_id, answer, _label in lesson.LABELLED:
        assert lesson.CASES[case_id].reference, case_id
        assert answer.strip()


def test_the_labels_hold_right_and_wrong_answers_for_the_judge_to_tell_apart():
    labels = [label for _, _, label in lesson.LABELLED]
    assert labels.count(True) >= 3 and labels.count(False) >= 3
