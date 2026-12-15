# Engineering test evidence

- Fresh Windows/Python 3.14.7 run: **110/110 tests passed** (67 baseline, 40 added engineering contracts, three added workbook tests).
- Coverage measured with branch accounting over measured backend modules: **89% combined**, including campus model 96%, campus server 86%, workbook 64%.
- The test log omits the machine-specific dependency path from the Starlette/httpx deprecation warning. That warning did not affect the test outcome.
- The coverage invocation included Python modules measured in the published software-only environment. It did not measure CODESYS, browser JavaScript, or unexecuted external-connection helpers.
- No physical hardware or authenticated OPC UA connection was exercised.

```text
python -m pip install -r requirements.txt
python -m pip install coverage==7.13.4
python -m coverage run --branch --source=backend -m unittest discover -s tests -v
python -m coverage report --show-missing
```

See [test log](engineering-unit-tests.txt), [coverage detail](engineering-coverage.txt), and [benchmark protocol](../benchmarks/enhancement/README.md).

After the full run, the charging top-off contract was strengthened with a fractional final-step supply that must not snap SOC to 100%. That amended contract was then rerun in isolation and passed.
