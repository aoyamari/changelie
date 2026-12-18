import pathlib
import subprocess
import sys
import textwrap

pathlib.Path('test_nonprop.py').write_text(textwrap.dedent('''
    import logging

    logger = logging.getLogger('nonpropagating_logger')
    logger.propagate = False


    def test_it(caplog):
        caplog.set_level(logging.INFO)
        logger.info('hello from non-propagating logger')
        assert 'hello from non-propagating logger' not in caplog.text
'''))

result = subprocess.run(
    [sys.executable, '-m', 'pytest', '-p', 'no:cacheprovider', 'test_nonprop.py'],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
assert result.returncode == 0