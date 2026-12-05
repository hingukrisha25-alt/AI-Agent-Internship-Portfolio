"""
Automatic tests.  Run from the project folder:

    python -m unittest discover -s tests -v

The "correct answer" tests expect the two PDFs that came with the project:
K_J_Somaiya_Institute_of_Technology.pdf and faq.pdf
"""

import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from chatbot import NOT_FOUND, CollegeChatbot   # noqa: E402
from pdf_reader import load_documents           # noqa: E402

MAIN = "K_J_Somaiya_Institute_of_Technology.pdf"
FAQ = "faq.pdf"


class DocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chunks, cls.loaded, _ = load_documents(PROJECT / "documents")
        if not {MAIN, FAQ} <= set(cls.loaded):
            raise unittest.SkipTest("The original two PDFs are not in 'documents'.")
        cls.bot = CollegeChatbot(cls.chunks)

    def assert_answer(self, question, source, *expected):
        answer = self.bot.ask(question)
        self.assertTrue(answer.found, question)
        self.assertIn(source, answer.sources, question)
        for text in expected:
            self.assertIn(text, answer.text, question)

    def assert_refused(self, question):
        answer = self.bot.ask(question)
        self.assertFalse(answer.found, question)
        self.assertTrue(answer.text.startswith(NOT_FOUND), question)
        self.assertEqual([p for s in answer.sections for p in s.passages], [], question)

    # 1. Correct answers from the PDFs
    def test_correct_answers(self):
        self.assert_answer("What courses are offered?", (MAIN, 2), "Computer Engineering", "M.Tech")
        self.assert_answer("Where can I find examination information?", (FAQ, 1), "ATKT", "CGPI")
        self.assert_answer("What admission information is available?", (FAQ, 1), "Admission")
        self.assert_answer("What facilities are available on campus?", (MAIN, 5), "Library")
        self.assert_answer("How many books are in the library?", (MAIN, 5), "24914 Volumes")
        self.assert_answer("What is the phone number?", (MAIN, 6), "44444408")
        self.assert_answer("When was Somaiya Vidyavihar founded?", (MAIN, 1), "1959")

    # 2. Different wording of the same question
    def test_different_wording(self):
        for question in ["Which programmes does KJSIT have?", "list of branches",
                         "courses?", "Which UG courses are there?"]:
            self.assert_answer(question, (MAIN, 2), "Information Technology")
        for question in ["Where is the college located?", "What is the address of KJSIT?"]:
            self.assert_answer(question, (MAIN, 6), "400 022")
        for question in ["How can I contact the college?", "email id of kjsit"]:
            self.assert_answer(question, (MAIN, 6), "info.tech@somaiya.edu")
        self.assert_answer("tell me about the libary", (MAIN, 5), "Titles")   # typo

    # 3. College questions that the PDFs do not cover
    def test_not_covered(self):
        for question in ["What is the fee for computer engineering?", "What is the attendance rule?",
                         "Is there a hostel?", "Who is the principal?", "When is the exam?",
                         "What is the last date for admission?", "What is the admission eligibility?",
                         "Is mechanical engineering offered?", "What are the library timings?",
                         "What is ATKT?", "How is CGPI calculated?", "How many students were placed?"]:
            self.assert_refused_or_chart(question)

    def assert_refused_or_chart(self, question):
        if "placed" in question:
            answer = self.bot.ask(question)
            self.assertFalse(answer.found)
            self.assertIn("chart", answer.text)
        else:
            self.assert_refused(question)

    # 4. Completely unrelated questions
    def test_unrelated(self):
        for question in ["Who won the cricket world cup?", "Write me a poem",
                         "What is the capital of France?", "What's the weather in Mumbai?",
                         "Who is the founder of Microsoft?", "asdfgh"]:
            self.assert_refused(question)

    # 5. Several topics in one question
    def test_multiple_topics(self):
        answer = self.bot.ask("What courses are offered and what is the hostel fee?")
        self.assertEqual([s.found for s in answer.sections], [True, False])
        answer = self.bot.ask("library and contact details")
        self.assertEqual([s.found for s in answer.sections], [True, True])
        # A course name containing "and" must not be split.
        self.assertEqual(len(self.bot.ask("Electronics and Telecommunication intake").sections), 1)

    def test_greetings(self):
        self.assertIn("Hello", self.bot.ask("hi").text)
        self.assertIn("welcome", self.bot.ask("thank you").text)
        self.assertIn("type a question", self.bot.ask("   ").text)

    def test_website_clutter_removed(self):
        text = " ".join(c.text for c in self.chunks).lower()
        for clutter in ["http", "privacy policy", "view admission details", "know more"]:
            self.assertNotIn(clutter, text)


class MissingFileTests(unittest.TestCase):
    # 6. Missing or broken PDF files
    def test_missing_folder(self):
        chunks, loaded, warnings = load_documents(PROJECT / "no_such_folder")
        self.assertEqual((chunks, loaded), ([], []))
        self.assertIn("not found", warnings[0])

    def test_empty_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            chunks, _, warnings = load_documents(folder)
            self.assertIn("No PDF files", warnings[0])
            answer = CollegeChatbot(chunks).ask("What courses are offered?")
            self.assertFalse(answer.found)
            self.assertIn("no readable PDF", answer.text)

    def test_damaged_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "broken.pdf").write_text("this is not a pdf")
            chunks, loaded, warnings = load_documents(folder)
            self.assertEqual((chunks, loaded), ([], []))
            self.assertIn("broken.pdf", warnings[0])

    def test_blank_scanned_pdf(self):
        from pypdf import PdfWriter
        with tempfile.TemporaryDirectory() as folder:
            writer = PdfWriter()
            writer.add_blank_page(width=200, height=200)
            with open(Path(folder) / "scan.pdf", "wb") as file:
                writer.write(file)
            _, _, warnings = load_documents(folder)
            self.assertIn("no selectable text", warnings[0])


if __name__ == "__main__":
    unittest.main()
