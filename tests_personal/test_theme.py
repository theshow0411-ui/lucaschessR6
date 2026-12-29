import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bin"))

from Code.Personal.ui import theme  # noqa: E402


class ThemeTest(unittest.TestCase):
    def test_dark_css(self):
        css = theme.dark_css("background-color: white; color: black; border-color: #ffffff;")
        self.assertNotIn("background-color: white", css)
        self.assertNotIn(" color: black", css)
        self.assertIn("border-color: #ffffff", css)

    def test_keeps_white_text_on_strong_color(self):
        css = "background: #437FBC; color: white;"
        self.assertEqual(theme.dark_css(css), css)


if __name__ == "__main__":
    unittest.main()
