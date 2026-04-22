"""Tests for ichnite.bioturbation module."""

from ichnite.bioturbation import (
    BioturbationProfile,
    assign_stratigraphic_layers,
    bioturbation_index,
    repo_bioturbation_profile,
)


class TestAssignStratigraphicLayers:
    def test_basic(self):
        files = ["frontend/app.js", "backend/api.py", "db/schema.sql"]
        layers = assign_stratigraphic_layers(files)
        assert layers["frontend/app.js"] == "frontend"
        assert layers["backend/api.py"] == "backend"
        assert layers["db/schema.sql"] == "db"

    def test_empty(self):
        assert assign_stratigraphic_layers([]) == {}

    def test_leading_slash(self):
        layers = assign_stratigraphic_layers(["/src/main.py"])
        assert layers["/src/main.py"] == "src"


class TestBioturbationIndex:
    def test_no_commits(self):
        assert bioturbation_index("a.py", [], {"a.py": "src"}) == 1

    def test_pristine(self):
        commits = [{"files": ["a.py"]}, {"files": ["a.py"]}]
        layers = {"a.py": "src"}
        assert bioturbation_index("a.py", commits, layers) == 1

    def test_moderate(self):
        commits = [
            {"files": ["a.py", "frontend/x.js"]},
            {"files": ["a.py", "frontend/y.js"]},
            {"files": ["a.py"]},
        ]
        layers = {"a.py": "src", "frontend/x.js": "frontend", "frontend/y.js": "frontend"}
        idx = bioturbation_index("a.py", commits, layers)
        assert 1 <= idx <= 5

    def test_high_homogenization(self):
        commits = [
            {"files": ["a.py", "b.py", "c.py", "d.py"]},
            {"files": ["a.py", "b.py", "c.py", "d.py"]},
            {"files": ["a.py", "b.py", "c.py", "d.py"]},
        ]
        layers = {"a.py": "src", "b.py": "frontend", "c.py": "backend", "d.py": "db"}
        idx = bioturbation_index("a.py", commits, layers)
        assert idx >= 4


class TestRepoBioturbationProfile:
    def test_empty(self):
        profile = repo_bioturbation_profile([], [])
        assert profile.indices == {}
        assert profile.histogram == {}

    def test_simple(self):
        commits = [{"files": ["a.py"]}]
        profile = repo_bioturbation_profile(commits, ["a.py"])
        assert profile.indices["a.py"] == 1
        assert profile.histogram[1] == 1
