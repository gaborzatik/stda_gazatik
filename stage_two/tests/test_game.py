import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from quiz import DEFAULT_QUESTION_FILE, QuizResult, main, play_quiz

QUIZ_DATA = {
    "questions": [
        {
            "question": "What is the capital of France?",
            "options": {"A": "Berlin", "B": "Paris", "C": "Rome", "D": "Madrid"},
            "correct_answer": "B",
            "difficulty": "easy",
        },
        {
            "question": "How many sides does a triangle have?",
            "options": {"A": "2", "B": "3", "C": "4", "D": "5"},
            "correct_answer": "B",
            "difficulty": "easy",
        },
        {
            "question": "Which planet is known as the Red Planet?",
            "options": {"A": "Venus", "B": "Jupiter", "C": "Mars", "D": "Saturn"},
            "correct_answer": "C",
            "difficulty": "medium",
        },
        {
            "question": "What is 12 * 12?",
            "options": {"A": "144", "B": "124", "C": "132", "D": "154"},
            "correct_answer": "A",
            "difficulty": "medium",
        },
        {
            "question": "Which gas makes up most of Earth's atmosphere?",
            "options": {"A": "Oxygen", "B": "Carbon dioxide", "C": "Argon", "D": "Nitrogen"},
            "correct_answer": "D",
            "difficulty": "hard",
        },
    ]
}
QUESTIONS = QUIZ_DATA["questions"]


class PlayQuizTest(unittest.TestCase):
    def play(self, answers):
        input_fn = Mock(side_effect=answers)
        output = []
        result = play_quiz(QUESTIONS, input_fn=input_fn, output_fn=output.append)
        return result, input_fn, output

    def test_each_question_is_presented_once_in_order_with_its_choices(self):
        _, input_fn, output = self.play(["b", "b", "c", "a", "d"])

        self.assertEqual(input_fn.call_count, len(QUESTIONS))
        question_lines = [line.strip() for line in output if line.strip().startswith("Question")]
        self.assertEqual(
            question_lines,
            [f"Question {number}: {q['question']}" for number, q in enumerate(QUESTIONS, 1)],
        )
        for label in ("A", "B", "C", "D"):
            self.assertEqual(sum(line.startswith(f"{label}) ") for line in output), 5)

    def test_invalid_or_empty_selection_is_incorrect_and_not_asked_again(self):
        result, input_fn, output = self.play(["", "E", " c ", "a", "D"])

        self.assertEqual(input_fn.call_count, 5)
        self.assertEqual(result.correct, 3)
        self.assertIn("Not quite. The correct answer is B) Paris.", output)
        self.assertIn("Not quite. The correct answer is B) 3.", output)

    def test_feedback_follows_each_answer(self):
        _, _, output = self.play([" b ", "A", "c", "a", "a"])

        feedback = [line for line in output if line.startswith(("Correct!", "Not quite."))]
        self.assertEqual(
            feedback,
            [
                "Correct!",
                "Not quite. The correct answer is B) 3.",
                "Correct!",
                "Correct!",
                "Not quite. The correct answer is D) Nitrogen.",
            ],
        )

    def test_final_result_shows_correct_count_and_weighted_score(self):
        # weights: easy 1, easy 1, medium 2, medium 2, hard 3 -> maximum 9
        result, _, output = self.play(["b", "a", "c", "b", "d"])

        self.assertEqual(result, QuizResult(correct=3, total=5, earned=6, maximum=9, percentage=67))
        self.assertEqual(output[-2].strip(), "You answered 3 out of 5 questions correctly.")
        self.assertEqual(output[-1], "Weighted score: 6 out of 9 (67%).")

    def test_perfect_game(self):
        result, _, output = self.play(["B", "B", "C", "A", "D"])

        self.assertEqual(result, QuizResult(5, 5, 9, 9, 100))
        self.assertEqual(output[-1], "Weighted score: 9 out of 9 (100%).")


class FileBackedGameTest(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.directory = Path(temp_dir.name)

    def write_quiz(self, data):
        path = self.directory / "quiz.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_main_loads_questions_from_the_given_file_and_plays_them(self):
        path = self.write_quiz(QUIZ_DATA)
        output = []

        exit_code = main(
            [str(path)],
            input_fn=Mock(side_effect=["b", "b", "c", "a", "a"]),
            output_fn=output.append,
        )

        self.assertEqual(exit_code, 0)
        displayed = "\n".join(output)
        self.assertIn("Welcome to the quiz!", displayed)
        self.assertIn("Question 5: Which gas makes up most of Earth's atmosphere?", displayed)
        self.assertIn("You answered 4 out of 5 questions correctly.", displayed)
        self.assertIn("Weighted score: 6 out of 9 (67%).", displayed)

    def test_main_uses_terminal_input_and_output_by_default(self):
        path = self.write_quiz(QUIZ_DATA)
        stdout = io.StringIO()

        with patch("builtins.input", side_effect=["b", "b", "c", "a", "d"]) as fake_input:
            with redirect_stdout(stdout):
                exit_code = main([str(path)])

        self.assertEqual(exit_code, 0)
        self.assertEqual(fake_input.call_count, 5)
        self.assertIn("Weighted score: 9 out of 9 (100%).", stdout.getvalue())

    def test_main_reports_an_unreadable_file_without_starting_the_game(self):
        missing = self.directory / "missing.json"
        input_fn = Mock()
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = main([str(missing)], input_fn=input_fn, output_fn=Mock())

        self.assertEqual(exit_code, 1)
        input_fn.assert_not_called()
        self.assertIn("Cannot read question file", stderr.getvalue())

    def test_main_reports_invalid_question_data(self):
        data = json.loads(json.dumps(QUIZ_DATA))
        data["questions"][1]["difficulty"] = "impossible"
        path = self.write_quiz(data)
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = main([str(path)], input_fn=Mock(), output_fn=Mock())

        self.assertEqual(exit_code, 1)
        self.assertIn("Question 2: 'difficulty' must be one of easy, medium, hard", stderr.getvalue())

    def test_default_question_file_is_the_shared_course_file(self):
        self.assertEqual(DEFAULT_QUESTION_FILE.name, "quiz_questions.json")
        self.assertTrue(DEFAULT_QUESTION_FILE.is_absolute())


if __name__ == "__main__":
    unittest.main()
