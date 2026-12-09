from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MESSAGE_DIR = "process-one-vacancy-messages"
CLEANED_DIR = "cleaned"


class ArtifactPathTests(unittest.TestCase):
    def test_helper_scripts_use_renamed_artifact_directories(self):
        build_parsed = (ROOT / "tools" / "build_parsed.py").read_text(encoding="utf-8")
        run_mcp = (ROOT / "tools" / "run_mcp.py").read_text(encoding="utf-8")

        self.assertIn(f'data/{MESSAGE_DIR}/{{STEM}}.txt', build_parsed)
        self.assertIn(f'data/{CLEANED_DIR}/{{STEM}}.txt', build_parsed)
        self.assertIn('parser.add_argument("parsed_file"', run_mcp)
        self.assertIn('artifact_path("message_file")', run_mcp)
        self.assertIn('artifact_path("input_file")', run_mcp)
        self.assertIn('artifact_path("raw_file")', run_mcp)
        self.assertIn('session.call_tool("ingest_vacancy", {"payload": parsed})', run_mcp)

    def test_instructions_use_renamed_message_and_cleaned_directories(self):
        files = [
            ROOT / "README.md",
            ROOT / "skills" / "process-one-vacancy" / "SKILL.md",
            ROOT / "skills" / "retry-failed-vacancies" / "SKILL.md",
        ]
        contents = "\n".join(path.read_text(encoding="utf-8") for path in files)

        self.assertIn(f"data/{MESSAGE_DIR}/", contents)
        self.assertIn(f"data/{CLEANED_DIR}/", contents)
        self.assertNotIn("data/messages/", contents)
        self.assertNotIn("data/input/", contents)

    def test_project_helper_scripts_have_no_legacy_paths(self):
        files = [ROOT / "tools" / "build_parsed.py", ROOT / "tools" / "run_mcp.py"]
        contents = "\n".join(path.read_text(encoding="utf-8") for path in files)

        self.assertNotIn("data/messages", contents)
        self.assertNotIn("data/input", contents)


if __name__ == "__main__":
    unittest.main()
