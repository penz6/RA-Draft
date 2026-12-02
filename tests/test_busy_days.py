import unittest
from datetime import date
from unittest.mock import patch

import test_admin_management as fixtures


class BusyDaysTests(unittest.TestCase):
    setUp = fixtures.AdminManagementTestCase.setUp
    request = fixtures.AdminManagementTestCase.request
    add_building = fixtures.AdminManagementTestCase.add_building
    add_user = fixtures.AdminManagementTestCase.add_user
    login_as = fixtures.AdminManagementTestCase.login_as

    def test_busy_date_is_private_editable_and_banner_dismissal_is_independent(self):
        building = self.add_building()
        users = [self.add_user(sub=name, email=name+"@rwu.edu", name=name,
                               building_id=building) for name in ("Alex", "Sam")]
        csrf = self.login_as(users[0])
        path = "/settings/busy-days"
        january = f"{path}?month=2027-01"
        data = {"action": "add", "day": "2027-01-04"}
        self.assertEqual(self.request("post", path, data=data).status_code, 400)
        data["csrf"] = csrf
        for _ in range(2):
            added = self.request("post", path, data=data)
            self.assertEqual(added.status_code, 302)
            self.assertEqual(added.location, january)
        self.assertIn(b'aria-label="Mon, Jan 4, 2027" aria-pressed="true"', self.request("get", january).data)
        self.assertIn(b'Busy days announcement', self.request("get", "/dashboard").data)
        self.request("post", path, data={"action": "dismiss", "csrf": csrf})
        page = self.request("get", "/dashboard").data
        self.assertNotIn(b'Busy days announcement', page)
        self.assertIn(b'My busy days', page)
        self.login_as(users[1])
        self.assertIn(b'aria-label="Mon, Jan 4, 2027" aria-pressed="false"', self.request("get", january).data)
        self.assertIn(b'Busy days announcement', self.request("get", "/dashboard").data)
        self.login_as(users[0])
        data["action"] = "remove"
        removed = self.request("post", path, data=data, follow_redirects=True)
        self.assertIn(b'aria-label="Mon, Jan 4, 2027" aria-pressed="false"', removed.data)

    def test_calendar_opens_to_current_month_and_saves_day_clicks(self):
        user = self.add_user(sub="alex", email="alex@rwu.edu", name="Alex")
        csrf = self.login_as(user)
        path = "/settings/busy-days"
        with patch("busy_days.school_today", return_value=date(2026, 12, 16)):
            page = self.request("get", path).data
        self.assertIn(b"December 2026", page)
        self.assertIn(b'href="/settings/busy-days?month=2027-01"', page)
        self.assertIn(b'aria-label="Wed, Dec 16, 2026" aria-pressed="false" aria-current="date"', page)

        january = f"{path}?month=2027-01"
        headers = {"X-RA-Draft-Async": "1"}
        data = {"csrf": csrf, "day": "2027-01-01"}
        for action, busy in (("add", True), ("remove", False)):
            with self.subTest(action=action):
                response = self.request("post", path, data=dict(data, action=action), headers=headers)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json["busy"], busy)
                page = self.request("get", january).get_data(as_text=True)
                self.assertIn('href="/settings/busy-days?month=2026-12"', page)
                self.assertIn(f'aria-label="Fri, Jan 1, 2027" aria-pressed="{str(busy).lower()}"', page)
