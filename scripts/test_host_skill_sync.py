import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("sync_host_skills", Path(__file__).with_name("sync_host_skills.py"))
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class SyncTests(unittest.TestCase):
    def test_add_remove_and_preserve_other_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, host = root / "source", root / "host"
            source.mkdir()
            host.mkdir()
            skill = source / "new"
            skill.mkdir()
            (skill / "SKILL.md").touch()
            (host / "old").symlink_to(source / "old")
            (host / "external").symlink_to(root / "elsewhere")
            (host / "local").mkdir()
            actions, conflicts = sync.plan(source, [host])
            self.assertFalse(conflicts)
            self.assertEqual(set(actions), {
                ("add", host / "new", skill),
                ("remove", host / "old", source / "old"),
            })

    def test_collision_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, host = root / "source", root / "host"
            (source / "same").mkdir(parents=True)
            (source / "same/SKILL.md").touch()
            (host / "same").mkdir(parents=True)
            _, conflicts = sync.plan(source, [host])
            self.assertEqual(conflicts, [str(host / "same")])


if __name__ == "__main__":
    unittest.main()
