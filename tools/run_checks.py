"""Write a UTF-8 test log and machine-readable results, with a clean exit code."""
import json
import sys
import time
import unittest
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',default='verification/hearth/final')
    parser.add_argument('--pattern',default='test*.py')
    args = parser.parse_args()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True,exist_ok=True)
    suite = unittest.defaultTestLoader.discover('tests',pattern=args.pattern)
    started = time.perf_counter()
    with (output_dir/'tests.txt').open('w',encoding='utf8') as output:
        result = unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    report = dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                  skipped=len(result.skipped),success=result.wasSuccessful(),
                  elapsed_seconds=round(time.perf_counter()-started,3))
    (output_dir/'tests.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report),flush=True)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
