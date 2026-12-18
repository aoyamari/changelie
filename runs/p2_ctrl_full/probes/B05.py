import pathlib
import subprocess
import sys

pathlib.Path('test_subtest_boom.py').write_text(
    '''from unittest import TestCase


class Boom:
    def __str__(self):
        raise RuntimeError('boom')


class T(TestCase):
    def test_it(self):
        with self.subTest(Boom()):
            assert False
''',
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-v', 'test_subtest_boom.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 1
assert 'SUBFAILED(<subtest>)' in result.stdout