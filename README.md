Check one saved Norwegian account number: 11 digits and modulus 11 with weights 5, 4, 3, 2, 7, 6, 5, 4, 3, 2.

[![Checks](https://github.com/bde-labs/no-account-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/no-account-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen) ![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/no-account-check no-account-check samples/clean.txt
```

Or install with pipx:

```sh
pipx install git+https://github.com/bde-labs/no-account-check
```

From a checkout, run:

```sh
python3 -B -m no_account_check samples/clean.txt
```

Output:

```text
no-account-check 86011117947
```

`samples/dotted.txt` is the same number with the published dots. `samples/spaced.txt` is the same number with the published spaces. Both print that line. `samples/bad-check.txt` changes the last digit from 7 to 8:

```text
error bad-check
```

`samples/bad-type.txt` is eleven zeros. Digits 5 and 6 are both 0, so the file is rejected:

```text
error bad-type
```

Use `-` to read stdin. `-h` or `--help` prints help and exits 0. Exit 0 is a pass or that help. Exit 1 means the file was rejected. Exit 2 means the arguments are wrong.

## What it checks

The domestic number is the 11-digit Norwegian account number from ECBS TR 201, version 3.23, February 2007, Norway chapter. Spaces and ASCII dots may be removed. The first 10 digits are multiplied from the left by 5, 4, 3, 2, 7, 6, 5, 4, 3, 2. The whole products are added and divided by 11. Remainder 0 means check digit 0. Any other remainder is subtracted from 11. Remainder 1 means the check digit would be 10, and the number is rejected. If digits 5 and 6 are both 0, the number is rejected before that sum, because the chapter prints no weights for the shorter calculation.

| Code | When |
| --- | --- |
| bad-char | a byte outside digits, space, and `.` |
| bad-length | removing spaces and dots does not leave 11 digits, including an empty file |
| bad-type | digits 5 and 6 are both 0 |
| bad-check | the check digit does not match, including a remainder of 1 |
| too-large | the file is longer than 64 raw bytes |
| unreadable | the path cannot be read |

## Scope and non-goals

The tool judges one saved account number. It does not look up a bank, build an IBAN, or accept a hyphen as a separator. It does not invent weights for the four-digit calculation used when digits 5 and 6 are both 0. It does not check a Norwegian KID or an organisation number.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` before submitting changes.
