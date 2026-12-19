# Contributing

Start with a small reproducible example. Include the OS, Python and Pillow versions, the command used, expected behavior and actual output. Use generated images only in public reports. Before proposing a new check, explain how it changes review decisions and when it could give false positives.

1. Fork the repository and create a focused branch.
2. Create a virtual environment and run `python -m pip install -e .`.
3. Add a regression test in tests/test_audit.py and run `python -m unittest discover -s tests -v`.
4. For interface changes run `python -m pip install playwright`, then `python -m playwright install chromium` and `python tests/browser_smoke.py`.
5. Refresh the example after report changes. Run `python -m splitlens examples/landscapes --previews -o demo` and copy demo/index.html over examples/sample-report.html.
6. Describe the user-visible change and test results in a pull request. Keep generated private data, virtual environments and personal reports out of commits.

By contributing you agree that your contributions may be distributed under this project's MIT license.
