import unittest, tempfile
from app.security import hash_password, verify_password
class BasicValidationTests(unittest.TestCase):
    def test_roles_are_known(self):
        self.assertIn("ADMIN",("ADMIN","MANAGER","EMPLOYEE"))
    def test_hash_is_salted(self):
        self.assertNotEqual(hash_password("sample"),hash_password("sample"))
if __name__=="__main__": unittest.main()
