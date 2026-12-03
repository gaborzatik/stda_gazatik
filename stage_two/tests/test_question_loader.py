import json
import tempfile
import unittest
from pathlib import Path

from question_loader import QuestionFileError, load_questions


def make_question(number=1, correct_answer="A", difficulty="easy"):
    return {
        "question": f"Question number {number}?",
        "options": {"A": "one", "B": "two", "C": "three", "D": "four"},
        "correct_answer": correct_answer,
        "difficulty": difficulty,
    }


def make_quiz(count=5):
    difficulties = ["easy", "medium", "hard"]
    return {
        "questions": [
            make_question(number, "ABCD"[number % 4], difficulties[number % 3])
            for number in range(1, count + 1)
        ]
    }


class TempFileTestCase(unittest.TestCase):
    """Writes question files into a temporary directory removed after each test."""

    def setUp(self):
        self._temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp_dir.cleanup)
        self.directory = Path(self._temp_dir.name)

    def write_text(self, text, name="questions.json"):
        path = self.directory / name
        path.write_text(text, encoding="utf-8")
        return path

    def write_json(self, data, name="questions.json"):
        return self.write_text(json.dumps(data), name)


class LoadValidQuestionsTest(TempFileTestCase):
    def test_loads_every_question_with_text_options_answer_and_difficulty(self):
        path = self.write_json(make_quiz(6))

        questions = load_questions(path)

        self.assertEqual(len(questions), 6)
        self.assertEqual(questions[0]["question"], "Question number 1?")
        self.assertEqual(
            questions[0]["options"],
            {"A": "one", "B": "two", "C": "three", "D": "four"},
        )
        self.assertEqual(questions[0]["correct_answer"], "B")
        self.assertEqual(questions[0]["difficulty"], "medium")
        self.assertEqual(
            [question["difficulty"] for question in questions[:3]],
            ["medium", "hard", "easy"],
        )

    def test_accepts_a_string_path(self):
        path = self.write_json(make_quiz(5))

        self.assertEqual(len(load_questions(str(path))), 5)

    def test_keeps_options_in_a_to_d_order_even_if_the_file_lists_them_differently(self):
        quiz = make_quiz(5)
        quiz["questions"][0]["options"] = {"D": "four", "B": "two", "A": "one", "C": "three"}
        path = self.write_json(quiz)

        questions = load_questions(path)

        self.assertEqual(list(questions[0]["options"]), ["A", "B", "C", "D"])


class RejectUnreadableFileTest(TempFileTestCase):
    def test_missing_file_reports_a_clear_error(self):
        path = self.directory / "missing.json"

        with self.assertRaisesRegex(QuestionFileError, "Cannot read question file"):
            load_questions(path)

    def test_directory_instead_of_file_reports_a_clear_error(self):
        with self.assertRaisesRegex(QuestionFileError, "Cannot read question file"):
            load_questions(self.directory)

    def test_malformed_json_reports_a_clear_error(self):
        path = self.write_text('{"questions": [')

        with self.assertRaisesRegex(QuestionFileError, "not valid JSON"):
            load_questions(path)


class RejectInvalidQuizStructureTest(TempFileTestCase):
    def assert_rejected(self, data, message):
        path = self.write_json(data)
        with self.assertRaisesRegex(QuestionFileError, message):
            load_questions(path)

    def test_top_level_must_be_an_object_with_questions(self):
        self.assert_rejected([make_question()], "'questions'")
        self.assert_rejected({"items": []}, "'questions'")

    def test_questions_must_be_a_list(self):
        self.assert_rejected({"questions": {"first": make_question()}}, "'questions' must be a list")

    def test_fewer_than_five_questions_is_rejected(self):
        self.assert_rejected(make_quiz(4), "at least 5 questions")

    def test_empty_question_list_is_rejected(self):
        self.assert_rejected({"questions": []}, "at least 5 questions")


class RejectMalformedQuestionTest(TempFileTestCase):
    def assert_question_rejected(self, change, message):
        """Apply change to the third question and expect the file to be rejected."""
        quiz = make_quiz(5)
        change(quiz["questions"][2])
        path = self.write_json(quiz)
        with self.assertRaisesRegex(QuestionFileError, rf"Question 3: .*{message}"):
            load_questions(path)

    def test_question_must_be_an_object(self):
        quiz = make_quiz(5)
        quiz["questions"][2] = "What is 2 + 2?"
        path = self.write_json(quiz)
        with self.assertRaisesRegex(QuestionFileError, "Question 3: .*must be an object"):
            load_questions(path)

    def test_missing_fields_are_rejected(self):
        for field in ("question", "options", "correct_answer", "difficulty"):
            with self.subTest(field=field):
                self.assert_question_rejected(
                    lambda question: question.pop(field), f"missing '{field}'"
                )

    def test_blank_or_non_text_question_is_rejected(self):
        for text in ("", "   ", 42, None):
            with self.subTest(text=text):
                self.assert_question_rejected(
                    lambda question: question.update(question=text), "'question' must be"
                )

    def test_options_must_be_an_object(self):
        self.assert_question_rejected(
            lambda question: question.update(options=["one", "two", "three", "four"]),
            "'options' must be an object",
        )

    def test_incorrect_number_of_options_is_rejected(self):
        three = {"A": "one", "B": "two", "C": "three"}
        five = {"A": "one", "B": "two", "C": "three", "D": "four", "E": "five"}
        for options in (three, five, {}):
            with self.subTest(count=len(options)):
                self.assert_question_rejected(
                    lambda question: question.update(options=options), "exactly four options"
                )

    def test_options_must_be_labeled_a_to_d(self):
        for options in (
            {"A": "one", "B": "two", "C": "three", "E": "four"},
            {"a": "one", "b": "two", "c": "three", "d": "four"},
        ):
            with self.subTest(labels=list(options)):
                self.assert_question_rejected(
                    lambda question: question.update(options=options), "labeled A, B, C and D"
                )

    def test_option_text_must_not_be_blank(self):
        for text in ("", "  ", 4):
            with self.subTest(text=text):
                self.assert_question_rejected(
                    lambda question: question["options"].update(C=text), "option C must be"
                )

    def test_correct_answer_must_be_one_of_the_labels(self):
        for answer in ("E", "b", "", "Paris", 1, None):
            with self.subTest(answer=answer):
                self.assert_question_rejected(
                    lambda question: question.update(correct_answer=answer),
                    "'correct_answer' must be one of A, B, C, D",
                )

    def test_unsupported_difficulty_is_rejected(self):
        for difficulty in ("expert", "Easy", "", 2, None):
            with self.subTest(difficulty=difficulty):
                self.assert_question_rejected(
                    lambda question: question.update(difficulty=difficulty),
                    "'difficulty' must be one of easy, medium, hard",
                )


if __name__ == "__main__":
    unittest.main()
