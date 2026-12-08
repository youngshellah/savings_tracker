import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

import app


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_data_file = app.DATA_FILE
        app.DATA_FILE = os.path.join(self.temp_dir.name, "Savings_data.json")
        app.app.config.update(TESTING=True)

    def tearDown(self):
        app.DATA_FILE = self.original_data_file
        self.temp_dir.cleanup()

    def login(self, client):
        with client.session_transaction() as session:
            session["logged_in"] = True

    def test_login_page_is_public_and_password_logs_in(self):
        client = app.app.test_client()

        response = client.get("/login")
        self.assertEqual(response.status_code, 200)

        response = client.post("/login", data={"password": app.GROUP_PASSWORD})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_home_requires_login(self):
        client = app.app.test_client()
        response = client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login")

    def test_add_and_contribution(self):
        client = app.app.test_client()
        self.login(client)

        response = client.post("/add", data={"name": "Amina", "member_id": "101"})
        self.assertEqual(response.status_code, 302)

        response = client.post(
            "/transaction",
            data={"id": "101", "action": "contribution", "amount": "500"},
        )
        self.assertEqual(response.status_code, 302)

        members = app.load_members()
        self.assertEqual(members[0]["contributions"], 500.0)

    def test_invalid_transaction_amount_is_rejected(self):
        client = app.app.test_client()
        self.login(client)
        app.save_members([
            {"id": "101", "name": "Amina", "contributions": 0.0, "loan": 0.0}
        ])

        response = client.post(
            "/transaction",
            data={"id": "101", "action": "contribution", "amount": "nan"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(app.load_members()[0]["contributions"], 0.0)

    def test_repayment_reduces_loan(self):
        client = app.app.test_client()
        self.login(client)
        app.save_members([
            {"id": "101", "name": "Amina", "contributions": 0.0, "loan": 500.0}
        ])

        response = client.post(
            "/transaction",
            data={"id": "101", "action": "repay", "amount": "200"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(app.load_members()[0]["loan"], 300.0)

    def test_overpayment_does_not_change_loan(self):
        client = app.app.test_client()
        self.login(client)
        app.save_members([
            {"id": "101", "name": "Amina", "contributions": 0.0, "loan": 100.0}
        ])

        client.post(
            "/transaction",
            data={"id": "101", "action": "repay", "amount": "200"},
        )

        self.assertEqual(app.load_members()[0]["loan"], 100.0)

    def test_missing_transaction_fields_are_rejected(self):
        client = app.app.test_client()
        self.login(client)

        response = client.post("/transaction", data={})

        self.assertEqual(response.status_code, 302)


if __name__ == "__main__":
    unittest.main()
