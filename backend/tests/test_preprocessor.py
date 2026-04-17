"""
Tests for Stage 3 — Preprocessor.

Uses only the pure preprocess() function — no I/O, no models.
Run with: pytest backend/tests/test_preprocessor.py -v
"""

from app.engines.preprocessor import preprocess


class TestPreprocess:
    def test_empty_input_returns_empty(self):
        assert preprocess("") == ""

    def test_strips_outer_whitespace(self):
        assert preprocess("  hello  ") == "hello"

    def test_merges_hyphenated_linebreak(self):
        assert preprocess("thermo-\ndynamics") == "thermodynamics"

    def test_collapses_multi_blank_lines(self):
        text = "Line 1\n\n\n\n\nLine 2"
        result = preprocess(text)
        assert "\n\n\n" not in result
        assert "Line 1" in result
        assert "Line 2" in result

    def test_removes_repeated_separator(self):
        result = preprocess("UNIT 1\n----------\nThermodynamics")
        assert "----------" not in result
        assert "Thermodynamics" in result

    def test_normalises_bullets(self):
        result = preprocess("- Item A\n* Item B\n● Item C")
        assert result.count("•") == 3

    def test_collapses_multi_spaces(self):
        result = preprocess("hello   world")
        assert "hello world" == result

    def test_unicode_normalisation(self):
        # Ligature fi (U+FB01) should normalise to "fi"
        result = preprocess("\ufb01nal exam")
        assert result.startswith("fi")

    def test_soft_hyphen_removed(self):
        result = preprocess("thermo\u00addynamics")
        assert "\u00ad" not in result
        assert "thermodynamics" in result

    def test_strips_trailing_spaces_per_line(self):
        result = preprocess("line one   \nline two  ")
        for line in result.splitlines():
            assert line == line.rstrip()
