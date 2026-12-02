import os
import tempfile
import unittest
from cms import create_app
from cms.models import db

class AppSmokeTest(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        os.environ["DATABASE_URL"] = "sqlite:///" + self.db_path
        os.environ["SECRET_KEY"] = "test-secret"
        os.environ.pop("ADMIN_EMAIL", None)
        os.environ.pop("ADMIN_PASSWORD", None)
        os.environ.pop("SEED_DEMO_ADMIN", None)
        self.app = create_app()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        os.unlink(self.db_path)

    def test_home_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

    def test_register_page_loads(self):
        response = self.client.get("/register")
        self.assertEqual(response.status_code, 200)

if __name__ == "__main__":
    unittest.main()
