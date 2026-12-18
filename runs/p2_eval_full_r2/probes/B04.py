import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('test_fixturenames_order.py').write_text(textwrap.dedent('''
    import pytest


    @pytest.fixture
    def dynamic():
        pass


    @pytest.fixture
    def a(request):
        request.getfixturevalue('dynamic')


    @pytest.fixture
    def b(a):
        pass


    def test_order(b, request):
        names = request.fixturenames
        assert names.index('request') < names.index('a'), names
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', '-q', 'test_fixturenames_order.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0