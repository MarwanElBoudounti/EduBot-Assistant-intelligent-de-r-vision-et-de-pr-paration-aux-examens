from django.test import SimpleTestCase

from services.markdown import render_markdown


class MarkdownSafetyTests(SimpleTestCase):
    def test_script_and_javascript_links_are_removed(self):
        html = render_markdown(
            "<script>alert(1)</script>\n\n**gras**\n\n[clic](javascript:alert(1))\n\n"
            "| a | b |\n| --- | --- |\n| 1 | 2 |"
        )
        self.assertNotIn("<script>", html.lower())
        self.assertNotIn("javascript:", html.lower())
        self.assertIn("<strong>gras</strong>", html)
        self.assertIn("<table>", html)
