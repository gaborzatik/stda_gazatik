import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from quiz import DEFAULT_QUESTION_FILE, AnswerRecord, ask_play_again, main, play_game
from tests.helpers import answer_times, make_question, make_questions, no_shuffle


class AskPlayAgainTest(unittest.TestCase):
    def test_yes_answers_start_another_round(self):
        for reply in ("y", "Y", " yes ", "YES"):
            with self.subTest(reply=reply):
                self.assertTrue(ask_play_again(Mock(return_value=reply), Mock()))

    def test_no_answers_finish_the_game(self):
        for reply in ("n", "N", " no ", "No"):
            with self.subTest(reply=reply):
                self.assertFalse(ask_play_again(Mock(return_value=reply), Mock()))

    def test_unclear_reply_is_asked_again(self):
        input_fn = Mock(side_effect=["", "maybe", "y"])
        output = []

        self.assertTrue(ask_play_again(input_fn, output.append))
        self.assertEqual(input_fn.call_count, 3)
        self.assertEqual(output, ["Please answer y or n."] * 2)


class ReplayFlowTest(unittest.TestCase):
    def setUp(self):
        self.questions = make_questions(6)  # every question is easy, correct answer A

    def play(self, answers, durations):
        input_fn = Mock(side_effect=answers)
        output = []
        rounds = play_game(
            self.questions,
            input_fn=input_fn,
            output_fn=output.append,
            clock=answer_times(*durations),
            shuffle=no_shuffle,
        )
        return rounds, input_fn, output

    def test_declining_after_the_first_round_finishes_the_game(self):
        rounds, input_fn, output = self.play(["a"] * 6 + ["n"], [1] * 6)

        self.assertEqual(len(rounds), 1)
        self.assertEqual(input_fn.call_count, 7)
        self.assertEqual(input_fn.call_args_list[-1].args, ("Play again? (y/n): ",))
        self.assertEqual(output[-1], "Thanks for playing! Rounds played: 1.")

    def test_first_round_uses_every_question_with_difficulty_weights(self):
        questions = [make_question(n, "A", d) for n, d in enumerate(
            ["easy", "medium", "hard", "easy", "medium", "hard"], 1)]
        rounds = play_game(
            questions,
            input_fn=Mock(side_effect=["a"] * 6 + ["n"]),
            output_fn=Mock(),
            clock=answer_times(*[1] * 6),
            shuffle=no_shuffle,
        )

        self.assertEqual([r.weight for r in rounds[0].records], [1, 2, 3, 1, 2, 3])
        self.assertEqual((rounds[0].earned, rounds[0].maximum), (12, 12))

    def test_agreeing_starts_a_new_round_with_the_updated_pool_and_weights(self):
        # Round 1: q0 fast correct, q1 missed, q2 slow (12 s) correct, q3-q5 5 s correct.
        # Average = 33 / 6 = 5.5, so q0, q3, q4 and q5 are eligible, but only the
        # fastest (q0) may be left out: the pool must keep at least five questions.
        round_one = ["a", "b", "a", "a", "a", "a"]
        round_two = ["a"] * 5
        rounds, _, output = self.play(
            round_one + ["y"] + round_two + ["n"],
            [1, 5, 12, 5, 5, 5] + [1, 1, 1, 1, 1],
        )

        self.assertEqual(len(rounds), 2)
        self.assertEqual(
            list(rounds[1].records),
            [
                AnswerRecord(1, True, 1.0, 2),  # missed in round 1
                AnswerRecord(2, True, 1.0, 2),  # slow in round 1
                AnswerRecord(3, True, 1.0, 1),
                AnswerRecord(4, True, 1.0, 1),
                AnswerRecord(5, True, 1.0, 1),
            ],
        )
        self.assertEqual((rounds[1].earned, rounds[1].maximum, rounds[1].percentage), (7, 7, 100))
        self.assertIn("1 question will be left out of the next round.", output)
        self.assertIn("Weighted score: 7 out of 7 (100%).", output)
        self.assertEqual(output[-1], "Thanks for playing! Rounds played: 2.")

    def test_a_round_never_starts_with_fewer_than_five_questions(self):
        self.questions = make_questions(5)
        answers = (["a"] * 5 + ["y"]) * 2 + ["a"] * 5 + ["n"]
        durations = [1, 2, 3, 4, 5] * 3

        rounds, _, _ = self.play(answers, durations)

        self.assertEqual([round_.total for round_ in rounds], [5, 5, 5])

    def test_retired_questions_do_not_return(self):
        self.questions = make_questions(7)
        # Round 1 retires q0 and q1 (fast, correct); round 2 cannot retire more.
        answers = ["a"] * 7 + ["y"] + ["a"] * 5 + ["y"] + ["a"] * 5 + ["n"]
        durations = [1, 1, 5, 5, 5, 5, 5] + [1, 5, 5, 5, 5] + [1, 1, 1, 1, 1]

        rounds, _, _ = self.play(answers, durations)

        asked = [[record.index for record in round_.records] for round_ in rounds]
        self.assertEqual(asked, [[0, 1, 2, 3, 4, 5, 6], [2, 3, 4, 5, 6], [2, 3, 4, 5, 6]])


class FileBackedGameTest(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "quiz.json"
        self.path.write_text(json.dumps({"questions": make_questions(5)}), encoding="utf-8")

    def test_main_loads_the_file_and_plays_until_the_player_stops(self):
        output = []

        exit_code = main(
            [str(self.path)],
            input_fn=Mock(side_effect=["a"] * 5 + ["y"] + ["b"] * 5 + ["n"]),
            output_fn=output.append,
            clock=answer_times(*[2] * 10),
            shuffle=no_shuffle,
        )

        self.assertEqual(exit_code, 0)
        self.assertIn("Welcome to the quiz!", output)
        self.assertIn("Weighted score: 5 out of 5 (100%).", output)
        self.assertIn("Weighted score: 0 out of 5 (0%).", output)
        self.assertEqual(output[-1], "Thanks for playing! Rounds played: 2.")

    def test_main_uses_the_terminal_and_real_clock_by_default(self):
        stdout = io.StringIO()

        with patch("builtins.input", side_effect=["a"] * 5 + ["n"]) as fake_input:
            with redirect_stdout(stdout):
                exit_code = main([str(self.path)])

        self.assertEqual(exit_code, 0)
        self.assertEqual(fake_input.call_count, 6)
        self.assertIn("You answered 5 out of 5 questions correctly.", stdout.getvalue())

    def test_main_reports_an_invalid_file(self):
        self.path.write_text('{"questions": []}', encoding="utf-8")
        stderr = io.StringIO()
        input_fn = Mock()

        with redirect_stderr(stderr):
            exit_code = main([str(self.path)], input_fn=input_fn, output_fn=Mock())

        self.assertEqual(exit_code, 1)
        input_fn.assert_not_called()
        self.assertIn("at least 5 questions", stderr.getvalue())

    def test_default_question_file_is_the_shared_course_file(self):
        self.assertEqual(DEFAULT_QUESTION_FILE.name, "quiz_questions.json")
        self.assertTrue(DEFAULT_QUESTION_FILE.is_absolute())


if __name__ == "__main__":
    unittest.main()
