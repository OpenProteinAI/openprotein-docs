import ast
import json
import sysconfig
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NOTEBOOKS = {
    "Gibbs_conformer_sampling_tutorial.ipynb": "89c1b62d",
    "Gibbs_constrained_sampling_allostery_tutorial.ipynb": "29a06d57",
}


class CorrectedPublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = {
            e["path"]: e
            for f in (ROOT / "specs").glob("openprotein*.json")
            for e in json.loads(f.read_text())["entries"]
            if e.get("page")
        }

    def test_recovered_job_targets_and_fields(self):
        names = [
            "AttentionFuture",
            "CrossvalidateFuture",
            "EmbeddingFuture",
            "GPFitFuture",
            "IndelScoreFuture",
            "LogLikelihoodFuture",
            "LogitsFuture",
            "PredictionFuture",
            "SVDFitFuture",
            "SequenceGenerationFuture",
            "SingleSitePredictionFuture",
            "SingleSiteScoreFuture",
            "StructureDesignFuture",
            "StructurePredictionFuture",
            "Future",
            "UMAPFitFuture",
        ]
        paths = ["openprotein.jobs." + n for n in names]
        self.assertEqual(len(paths), 16)
        for path in paths:
            with self.subTest(path=path):
                member = next(
                    m for m in self.entries[path]["members"] if m["name"] == "job"
                )
                self.assertEqual(member["annotation"], "Job")
                self.assertEqual(
                    member["annotation_parts"],
                    [{"text": "Job", "path": "openprotein.jobs.Job", "page": "jobs"}],
                )
                self.assertEqual(
                    member["source"]["file"], "openprotein/jobs/futures.py"
                )
        fields = {m["name"]: m for m in self.entries["openprotein.jobs.Job"]["members"]}
        for name in ("job_type", "status", "metadata"):
            self.assertIn(name, fields)
            self.assertEqual(
                fields[name]["source"]["file"], "openprotein/jobs/schemas.py"
            )
        self.assertFalse({"args", "path", "provider_id", "version"} & fields.keys())

    def test_fitted_model_links(self):
        for name in ("SVD", "UMAP", "GP"):
            with self.subTest(name=name):
                parts = self.entries[f"openprotein.jobs.{name}FitFuture"][
                    "bases_parts"
                ][0]
                self.assertIn(
                    {
                        "text": f"'{name}Model'",
                        "path": f"openprotein.models.{name}Model",
                        "page": "models",
                    },
                    parts,
                )

    def test_notebooks_use_jobs_export(self):
        old = "from openprotein.models import StructurePredictionFuture"
        directory = Path("content/notebooks/tutorials/predict/structure-ensemble")
        for filename, cell_id in NOTEBOOKS.items():
            path = directory / filename
            notebook = json.loads((ROOT / path).read_text())
            source = "".join(
                "".join(cell.get("source", [])) for cell in notebook["cells"]
            )
            self.assertNotIn(old, source)
            cell = notebook["cells"][4]
            self.assertEqual(cell["id"], cell_id)
            if "StructurePredictionFuture" not in source:
                continue
            imports = ast.parse("".join(cell["source"]))
            self.assertTrue(
                any(
                    isinstance(node, ast.ImportFrom)
                    and node.module == "openprotein.jobs"
                    and any(
                        name.name == "StructurePredictionFuture" for name in node.names
                    )
                    for node in imports.body
                )
            )
        jobs = Path(sysconfig.get_paths()["purelib"]) / "openprotein/jobs/__init__.py"
        tree = ast.parse(jobs.read_text())
        self.assertTrue(
            any(
                isinstance(n, ast.ImportFrom)
                and n.module == "futures"
                and any(a.name == "StructurePredictionFuture" for a in n.names)
                for n in tree.body
            )
        )
