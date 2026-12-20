import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.security import hash_password, verify_password
class SecurityTests(unittest.TestCase):
    def test_password_hash_and_verify(self):
        h=hash_password("CorrectHorseBatteryStaple!")
        self.assertNotEqual(h,"CorrectHorseBatteryStaple!")
        self.assertTrue(verify_password("CorrectHorseBatteryStaple!",h))
        self.assertFalse(verify_password("wrong",h))
if __name__=="__main__": unittest.main()
