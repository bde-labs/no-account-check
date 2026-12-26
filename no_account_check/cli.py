"""Command line interface for checking one account number."""

import os
import sys

HELP = """no-account-check PATH

Check one saved Norwegian account number.
PATH is a file path, or - to read stdin.
A passing number prints no-account-check and 11 digits.
Exit 0 is a pass or this help. Exit 1 is a rejected file. Exit 2 is a usage error.
"""
WEIGHTS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def read_path(path):
    if path == "-":
        return os.read(0, 65)
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.read(fd, 65)
    finally:
        os.close(fd)


def main(argv=None, reader=read_path):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        sys.stdout.write(HELP)
        return 0
    if (len(argv) != 1 or not argv[0] or "\n" in argv[0]
            or (argv[0].startswith("-") and argv[0] != "-")):
        sys.stderr.write("usage: no-account-check <path>\n")
        return 2
    try:
        data = reader(argv[0])
    except OSError:
        print("error unreadable")
        return 1
    if len(data) > 64:
        code = "too-large"
    else:
        if data.endswith(b"\n"):
            data = data[:-1]
        if any(not (48 <= byte <= 57 or byte in (32, 46)) for byte in data):
            code = "bad-char"
        else:
            digits = data.replace(b" ", b"").replace(b".", b"")
            if len(digits) != 11:
                code = "bad-length"
            elif digits[4:6] == b"00":
                code = "bad-type"
            else:
                remainder = sum((digit - 48) * weight for digit, weight in zip(digits[:10], WEIGHTS)) % 11
                if remainder == 1 or digits[10] - 48 != (11 - remainder) % 11:
                    code = "bad-check"
                else:
                    print("no-account-check " + digits.decode("ascii"))
                    return 0
    print("error " + code)
    return 1


if __name__ == "__main__":
    sys.exit(main())
