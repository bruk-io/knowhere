# Changelog

## 0.1.0

- First version, split out of the philosophy plugin (0.7.0). It carries the Python rules (`python`, `python-tests` and the three test-layer rules) and the idiom dictionary, renamed from `philosophy:python-idioms` to `python-idioms:choosing-python-idioms`.
- The rules arrive only in owner mode, decided by `owners.txt` the same way philosophy decides it. The hook is a copy of philosophy's, so neither plugin needs the other installed.
