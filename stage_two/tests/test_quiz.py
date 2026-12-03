import unittest

from quiz import (
    DIFFICULTY_WEIGHTS,
    calculate_percentage,
    calculate_weighted_score,
    format_question,
    is_correct_answer,
    normalize_answer,
    question_weight,
)


def make_question(text="Q?", correct_answer="A", difficulty="easy"):
    return {
        "question": text,
        "options": {"A": "one", "B": "two", "C": "three", "D": "four"},
        "correct_answer": correct_answer,
        "difficulty": difficulty,
    }


class PresentChoicesTest(unittest.TestCase):
    def test_question_is_shown_with_all_four_labeled_options(self):
        lines = format_question(2, make_question("What is 2 + 2?"))

        self.assertEqual(
            [line.strip() for line in lines],
            ["Question 2: What is 2 + 2?", "A) one", "B) two", "C) three", "D) four"],
        )

    def test_labels_are_normalized_ignoring_case_and_surrounding_whitespace(self):
        cases = {"A": "A", "b": "B", " c ": "C", "\td\n": "D"}
        for answer, expected in cases.items():
            with self.subTest(answer=answer):
                self.assertEqual(normalize_answer(answer), expected)

    def test_blank_or_unknown_labels_are_not_valid_selections(self):
        for answer in ("", "   ", "E", "x", "AB", "1", "B)"):
            with self.subTest(answer=answer):
                self.assertIsNone(normalize_answer(answer))

    def test_answer_is_correct_only_when_it_matches_the_correct_answer_field(self):
        question = make_question(correct_answer="C")

        self.assertTrue(is_correct_answer(" c ", question))
        self.assertTrue(is_correct_answer("C", question))
        for answer in ("A", "b", "D", "", "E", "three"):
            with self.subTest(answer=answer):
                self.assertFalse(is_correct_answer(answer, question))


class WeightedScoreTest(unittest.TestCase):
    def test_difficulty_weights(self):
        self.assertEqual(DIFFICULTY_WEIGHTS, {"easy": 1, "medium": 2, "hard": 3})
        for difficulty, weight in (("easy", 1), ("medium", 2), ("hard", 3)):
            with self.subTest(difficulty=difficulty):
                self.assertEqual(question_weight(make_question(difficulty=difficulty)), weight)

    def test_correct_answers_earn_their_weight_and_incorrect_answers_earn_nothing(self):
        questions = [
            make_question(difficulty="easy"),
            make_question(difficulty="medium"),
            make_question(difficulty="hard"),
            make_question(difficulty="hard"),
            make_question(difficulty="easy"),
        ]
        results = [True, False, True, False, True]

        self.assertEqual(calculate_weighted_score(questions, results), (5, 10))

    def test_all_incorrect_answers_earn_zero_of_the_maximum(self):
        questions = [make_question(difficulty="hard"), make_question(difficulty="medium")]

        self.assertEqual(calculate_weighted_score(questions, [False, False]), (0, 5))

    def test_all_correct_answers_earn_the_maximum(self):
        questions = [make_question(difficulty="hard"), make_question(difficulty="medium")]

        self.assertEqual(calculate_weighted_score(questions, [True, True]), (5, 5))

    def test_results_must_match_the_questions(self):
        with self.assertRaises(ValueError):
            calculate_weighted_score([make_question()], [True, False])

    def test_percentage_is_rounded_to_the_nearest_whole_number(self):
        cases = [
            (7, 10, 70),
            (0, 10, 0),
            (10, 10, 100),
            (1, 3, 33),
            (2, 3, 67),
            (1, 8, 13),  # 12.5% rounds half up
            (5, 8, 63),  # 62.5% rounds half up
        ]
        for earned, maximum, expected in cases:
            with self.subTest(earned=earned, maximum=maximum):
                self.assertEqual(calculate_percentage(earned, maximum), expected)

    def test_percentage_of_an_empty_quiz_is_zero(self):
        self.assertEqual(calculate_percentage(0, 0), 0)


if __name__ == "__main__":
    unittest.main()
