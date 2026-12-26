import contextlib
import importlib
import io
import os
import subprocess
import sys
import unittest
from unittest import mock

from no_account_check import cli

CLEAN = 'no-account-check 86011117947\n'
USAGE = 'usage: no-account-check <path>\n'
HELP = ('no-account-check PATH\n\nCheck one saved Norwegian account number.\n'
        'PATH is a file path, or - to read stdin.\n'
        'A passing number prints no-account-check and 11 digits.\n'
        'Exit 0 is a pass or this help. Exit 1 is a rejected file. Exit 2 is a usage error.\n')


class CliTests(unittest.TestCase):
    def run_main(self, args, data=b'', reader=None):
        out, err = io.StringIO(), io.StringIO()
        if reader is None:
            reader = lambda path: data
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = cli.main(args, reader)
        return status, out.getvalue(), err.getvalue()

    def check_data(self, data, expected, status=1):
        self.assertEqual(self.run_main(['file'], data), (status, expected + '\n', ''))

    def test_no_args(self):
        self.assertEqual(self.run_main([]), (2, '', USAGE))

    def test_extra_arg(self):
        self.assertEqual(self.run_main(['a', 'b']), (2, '', USAGE))

    def test_unknown_option(self):
        self.assertEqual(self.run_main(['--verbose']), (2, '', USAGE))

    def test_option_like_path(self):
        self.assertEqual(self.run_main(['--clean.txt']), (2, '', USAGE))

    def test_newline_argument(self):
        self.assertEqual(self.run_main(['a\nb']), (2, '', USAGE))

    def test_help_short(self):
        self.assertEqual(self.run_main(['-h']), (0, HELP, ''))

    def test_help_long(self):
        self.assertEqual(self.run_main(['--help']), (0, HELP, ''))

    def test_help_columns(self):
        outputs = [subprocess.run([sys.executable, '-B', '-m', 'no_account_check', '--help'],
                                 env={'COLUMNS': value}, capture_output=True, check=True).stdout
                   for value in ('40', '80')]
        self.assertEqual(outputs, [HELP.encode(), HELP.encode()])

    def test_help_does_not_read(self):
        reader = mock.Mock(side_effect=OSError())
        self.assertEqual(self.run_main(['-h'], reader=reader), (0, HELP, ''))
        reader.assert_not_called()

    def test_help_with_path(self):
        reader = mock.Mock(side_effect=OSError())
        self.assertEqual(self.run_main(['-h', 'file'], reader=reader), (2, '', USAGE))
        reader.assert_not_called()

    def test_stdin_dash(self):
        result = subprocess.run([sys.executable, '-B', '-m', 'no_account_check', '-'],
                                input=b'86011117947\n', capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, CLEAN.encode(), b''))

    def test_missing_unreadable(self):
        self.assertEqual(self.run_main(['samples/missing'], reader=cli.read_path), (1, 'error unreadable\n', ''))

    def test_directory_unreadable(self):
        self.assertEqual(self.run_main(['samples'], reader=cli.read_path), (1, 'error unreadable\n', ''))

    def test_sixty_four_zeros(self):
        self.check_data(b'0' * 64, 'error bad-length')
        self.check_data(b'\x00' * 64, 'error bad-char')

    def test_remainder_one_every_digit(self):
        for digit in range(10):
            with self.subTest(digit=digit):
                self.check_data(('0000010003' + str(digit)).encode(), 'error bad-check')

    def test_stderr_empty_on_reject(self):
        for data in (b'0' * 65, b'!', b'', b'00000000000', b'86011117948'):
            self.assertEqual(self.run_main(['file'], data)[2], '')
        self.assertEqual(self.run_main(['missing'], reader=cli.read_path)[2], '')

    def test_module_no_account_check(self):
        result = subprocess.run([sys.executable, '-B', '-m', 'no_account_check', 'samples/clean.txt'], capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, CLEAN.encode(), b''))

    def test_module_cli(self):
        result = subprocess.run([sys.executable, '-B', '-m', 'no_account_check.cli', 'samples/clean.txt'], capture_output=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, CLEAN.encode(), b''))

    def test_samples(self):
        for name, status, output in [('dotted', 0, CLEAN), ('spaced', 0, CLEAN),
                                     ('bad-check', 1, 'error bad-check\n'), ('bad-type', 1, 'error bad-type\n')]:
            with self.subTest(name=name):
                result = subprocess.run([sys.executable, '-B', '-m', 'no_account_check', 'samples/' + name + '.txt'], capture_output=True)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (status, output.encode(), b''))

    def test_main_guard(self):
        with mock.patch.object(cli, 'main', side_effect=AssertionError('main called')):
            importlib.import_module('no_account_check.__main__')
        with mock.patch.object(sys, 'exit', side_effect=AssertionError('main called')):
            importlib.reload(cli)
        self.test_module_cli()


CASES = {
    'too_large_65_zeros': (b'0' * 65, 'error too-large', 1),
    'too_large_before_bad_char': (b'!' + b'0' * 64, 'error too-large', 1),
    'sixty_four_padded_pass': (b'86011117947' + b' ' * 53, CLEAN.rstrip('\n'), 0),
    'trailing_lf': (b'86011117947\n', CLEAN.rstrip('\n'), 0),
    'second_lf': (b'86011117947\n\n', 'error bad-char', 1),
    'crlf': (b'86011117947\r\n', 'error bad-char', 1),
    'empty': (b'', 'error bad-length', 1),
    'lone_lf': (b'\n', 'error bad-length', 1),
    'only_dots': (b'...', 'error bad-length', 1),
    'only_spaces': (b'   ', 'error bad-length', 1),
    'hyphen': (b'8601-11-17947', 'error bad-char', 1),
    'lowercase': (b'8601111794a', 'error bad-char', 1),
    'tab': (b'\t', 'error bad-char', 1),
    'non_ascii': (b'\xc3', 'error bad-char', 1),
    'nul': (b'\x00', 'error bad-char', 1),
    'bang_before_length': (b'!', 'error bad-char', 1),
    'electronic_pass': (b'86011117947', CLEAN.rstrip('\n'), 0),
    'dotted_pass': (b'8601.11.17947', CLEAN.rstrip('\n'), 0),
    'spaced_pass': (b'8601 11 17947', CLEAN.rstrip('\n'), 0),
    'mixed_separators_pass': (b'8601.11 17947', CLEAN.rstrip('\n'), 0),
    'repeated_dot_pass': (b'8601..11.17947', CLEAN.rstrip('\n'), 0),
    'surrounding_spaces_pass': (b' 86011117947 ', CLEAN.rstrip('\n'), 0),
    'per_digit_dots_pass': (b'8.6.0.1.1.1.1.7.9.4.7', CLEAN.rstrip('\n'), 0),
    'bad_last_digit': (b'86011117948', 'error bad-check', 1),
    'remainder_zero': (b'00000100080', 'no-account-check 00000100080', 0),
    'remainder_eight': (b'00000100013', 'no-account-check 00000100013', 0),
    'only_fifth_zero': (b'86010117943', 'no-account-check 86010117943', 0),
    'only_sixth_zero': (b'86011017942', 'no-account-check 86011017942', 0),
    'zero_pair_goal': (b'86010017947', 'error bad-type', 1),
    'zero_pair_dotted': (b'8601.00.17947', 'error bad-type', 1),
    'zero_pair_all_zeros': (b'00000000000', 'error bad-type', 1),
    'zero_pair_would_pass_nine': (b'00000000019', 'error bad-type', 1),
    'zero_pair_before_bad_check': (b'00000000010', 'error bad-type', 1),
    'compact_10': (b'8601111794', 'error bad-length', 1),
    'compact_12': (b'860111179477', 'error bad-length', 1),
}


def make_test(data, expected, status):
    def test(self):
        self.check_data(data, expected, status)
    return test


for name, case in CASES.items():
    setattr(CliTests, 'test_' + name, make_test(*case))
