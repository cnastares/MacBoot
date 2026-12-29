import unittest
from unittest.mock import patch
from uefi import journal

@patch('uefi.time.sleep')
@patch('uefi.subprocess.check_output')
class TestJournal(unittest.TestCase):
    def test_sigsegv(self, read, sleep):
        read.return_value = 'qemu-system-x86[123]: segfault at 0 ip 0000'
        with self.assertRaises(RuntimeError):
            journal(1)

    def test_oom(self, read, sleep):
        read.return_value = 'Out of memory: Killed process 123 (qemu-system-x86)'
        with self.assertRaises(RuntimeError):
            journal(1)

    def test_ajeno(self, read, sleep):
        read.return_value = 'another-process: segfault at 0'
        journal(1)

    def test_no_registro(self, read, sleep):
        read.side_effect = PermissionError()
        with self.assertRaises(PermissionError):
            journal(1)

if __name__ == '__main__':
    unittest.main()
