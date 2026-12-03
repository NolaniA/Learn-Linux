import tempfile
import unittest
import os
from pathlib import Path
from linux_academy.app import LESSONS, Progress, check, lesson_by_id

class AcademyTest(unittest.TestCase):
    def test_curriculum(self):
        self.assertEqual(len(LESSONS),48)
        self.assertEqual(len({l['id'] for l in LESSONS}),48)
        for l in LESSONS:
            self.assertIn(l['quiz']['answer'],l['quiz']['choices'])
            self.assertEqual(len(set(l['quiz']['choices'])),3)
    def test_progress_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Progress(d)
            for k in ('theory','practice','lab','quiz','attempts','attempts'): p.mark('01',k)
            p.close(); p=Progress(d)
            self.assertTrue(p.complete('01')); self.assertEqual(p.get('01')['attempts'],2)
            self.assertFalse(p.complete('02')); p.close()
    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); l=lesson_by_id('01')
            self.assertFalse(check(l,root)[0]); (root/'result.txt').write_text('Linux\n'); self.assertTrue(check(l,root)[0])
            (root/'result.txt').write_text('Windows'); self.assertFalse(check(l,root)[0])
    def test_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/'private.txt'; p.touch(); p.chmod(0o600); self.assertTrue(check(lesson_by_id('08'),root)[0]); p.chmod(0o644); self.assertFalse(check(lesson_by_id('08'),root)[0])
    def test_symlink_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'result.txt').symlink_to('/etc/passwd'); self.assertFalse(check(lesson_by_id('01'),root)[0])
    def test_script_opt_in_and_behavior(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'script.sh').write_text('printf "%s\\n" "$1"\n'); l=lesson_by_id('25')
            self.assertFalse(check(l,root)[0]); self.assertTrue(check(l,root,run_scripts=True)[0]); (root/'script.sh').write_text('echo wrong'); self.assertFalse(check(l,root,run_scripts=True)[0])

if __name__=='__main__': unittest.main()
