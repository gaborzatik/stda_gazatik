from unittest.mock import Mock

import pytest

from quiz import (
    QUESTIONS,
    calculate_score,
    is_correct_answer,
    is_valid_question,
    normalize_answer,
    play_quiz,
)


def make_question(text="Q?", correct_answer="A"):
    return {
        "question": text,
        "options": {"A": "one", "B": "two", "C": "three", "D": "four"},
        "correct_answer": correct_answer,
    }


def test_quiz_has_at_least_five_questions():
    assert len(QUESTIONS) >= 5


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda q: q["question"])
def test_every_built_in_question_has_four_labeled_choices_and_one_correct_label(question):
    assert is_valid_question(question)


def test_valid_question_is_accepted():
    assert is_valid_question(make_question())


@pytest.mark.parametrize(
    "question",
    [
        {**make_question(), "question": "  "},
        {**make_question(), "options": {"A": "one", "B": "two", "C": "three"}},
        {**make_question(), "options": {"A": "1", "B": "2", "C": "3", "E": "4"}},
        {**make_question(), "options": {"A": "1", "B": "2", "C": "3", "D": ""}},
        make_question(correct_answer="E"),
        make_question(correct_answer="b"),
    ],
    ids=["blank text", "three options", "wrong label", "empty choice", "unknown answer", "lowercase answer"],
)
def test_invalid_question_is_rejected(question):
    assert not is_valid_question(question)


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("A", "A"),
        ("b", "B"),
        (" c ", "C"),
        ("\td\n", "D"),
    ],
)
def test_normalize_answer_accepts_labels_case_and_whitespace_insensitively(answer, expected):
    assert normalize_answer(answer) == expected


@pytest.mark.parametrize("answer", ["", "   ", "E", "x", "AB", "1", "B)"])
def test_normalize_answer_rejects_blank_or_invalid_labels(answer):
    assert normalize_answer(answer) is None


@pytest.mark.parametrize(
    ("answer", "correct_answer"),
    [
        ("A", "A"),
        ("a", "A"),
        (" b ", "B"),
        ("  d", "D"),
    ],
)
def test_correct_answer_ignores_case_and_surrounding_spaces(answer, correct_answer):
    assert is_correct_answer(answer, correct_answer)


@pytest.mark.parametrize("answer", ["A", "c", "D"])
def test_different_label_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


@pytest.mark.parametrize("answer", ["", " ", "E", "BB", "b b"])
def test_empty_or_invalid_answer_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


def test_calculate_score_returns_correct_and_total_counts():
    assert calculate_score([True, False, True, False, True]) == (3, 5)


def test_calculate_score_handles_no_questions():
    assert calculate_score([]) == (0, 0)


def test_play_quiz_shows_choices_gives_feedback_and_asks_once_per_question():
    answers = Mock(side_effect=[" b ", "X", "", "A", " b "])
    output = []

    result = play_quiz(input_fn=answers, output_fn=output.append)

    assert result == (3, 5)
    assert answers.call_count == len(QUESTIONS)
    displayed = "\n".join(output)
    assert "A) func" in displayed
    assert "B) def" in displayed
    assert "Correct!" in displayed
    assert "Not quite. The correct answer is C) dictionary." in displayed
    assert "You scored 3 out of 5." in displayed


def test_play_quiz_presents_each_question_once_in_order_and_scores_it():
    questions = [make_question("First?", "A"), make_question("Second?", "B"), make_question("Third?", "C")]
    answers = Mock(side_effect=["a", "a", " c "])
    output = []

    result = play_quiz(questions, input_fn=answers, output_fn=output.append)

    assert result == (2, 3)
    assert answers.call_count == 3
    question_lines = [line.strip() for line in output if line.strip().startswith("Question")]
    assert question_lines == ["Question 1: First?", "Question 2: Second?", "Question 3: Third?"]
    assert output.count("A) one") == 3
    assert output.count("D) four") == 3
    assert output.count("Correct!") == 2
    assert "Not quite. The correct answer is B) two." in output
    assert output[-1].strip() == "You scored 2 out of 3."
