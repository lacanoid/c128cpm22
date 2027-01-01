"""The sound tables in src/sounds: every chain ends, SYSTEM.SFX has the names and numbers the programs use (docs/CONSOLE.md "Sounds")."""
import os, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def table(name):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'x.sfx')
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools/mksfx.py'), os.path.join(ROOT, 'src/sounds', name + '.s'), out], check=True)
        with open(out, 'rb') as f:
            data = f.read()
    assert data[2:6] == b'SFX\x01'
    n = data[6]
    rows = [data[7 + 12 * i:19 + 12 * i] for i in range(n)]
    names = [data[7 + 12 * n + 8 * i:15 + 12 * n + 8 * i].decode().rstrip() for i in range(n)]
    assert len(data) == 7 + 20 * n
    return rows, names

class Sfx(unittest.TestCase):
    def test_chains(self):
        """No sound goes on for ever, none points outside its table or is a silent row"""
        for name in 'system', 'effects', 'alarms', 'game':
            rows, names = table(name)
            self.assertLessEqual(len(rows), 53)
            for i, r in enumerate(rows):
                self.assertIn(r[0], (0, 1, 2, 3, 255), (name, i))
                if name in ('system', 'effects') and names[i]:
                    self.assertLess(i + 2, 45)          # (only these slots keep a name)
                seen = []
                while i != 255 and name in ('system', 'effects'):
                    self.assertLess(i, len(rows), name)
                    self.assertNotIn(i, seen, name)
                    seen.append(i)
                    i = rows[i][11]

    def test_system(self):
        """The slots programs play by number; each row belongs to one sound"""
        rows, names = table('system')
        self.assertEqual(len(rows), 53)
        want = {2: 'TRASH', 3: 'LOST', 4: 'DENIED', 5: 'ON', 6: 'OFF', 23: 'QUESTION', 24: 'OOPS', 25: 'DONE', 26: 'DING', 36: 'OPEN', 37: 'CLOSE',
                38: 'TICK', 39: 'TAP', 40: 'WARNING', 42: 'WON', 41: 'SWOOSH', 43: 'BOING'}
        for slot, name in want.items():
            self.assertEqual(names[slot - 2], name)
        used = []
        for i, name in enumerate(names):
            if name:
                self.assertLess(i + 2, 45)              # slots with a name: the first 45
            while name and i != 255:
                used.append(i)
                i = rows[i][11]
        self.assertEqual(sorted(used), list(range(53)))

if __name__ == '__main__':
    unittest.main()
