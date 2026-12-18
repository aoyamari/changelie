import subprocess
import sys
import textwrap
from pathlib import Path

Path('test_matchreport.py').write_text(
    textwrap.dedent("""
        def test_inner(pytester):
            pytester.makepyfile(
                '''
                import pytest

                @pytest.mark.parametrize('i', [1])
                def test_x(i):
                    pass
                '''
            )
            reprec = pytester.inline_run()
            rep = reprec.matchreport('test_x[1]')
            assert rep.passed
    """).lstrip(),
    encoding='utf-8',
)

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'pytester', '-p', 'no:cacheprovider', '-q', 'test_matchreport.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0, result.stdout