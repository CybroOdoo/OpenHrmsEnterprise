# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies (<https://www.cybrosys.com>).
#    Author: Cybrosys Techno Solutions (<https://www.cybrosys.com>)
#
#    This program is under the terms of the Odoo Proprietary License v1.0
#    (OPL-1). It is forbidden to publish, distribute, sublicense, or sell
#    copies of the Software or modified copies of the Software.
#
#    The above copyright notice and this permission notice must be included in
#    all copies or substantial portions of the Software.
#
#############################################################################

"""
Tests for hr_employee_document.py
Model: hr.employee.document
Covers: document creation, expiry constraint, all 4 mail reminder types, default reminder.
"""
from datetime import timedelta
from odoo import fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestHrEmployeeDocument(TransactionCase):
    """Test cases for the HrEmployeeDocuments model (hr.employee.document)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Bob Jones',
            'work_email': 'bob@example.com',
        })
        cls.doc_type = cls.env['document.type'].create({'name': 'Visa'})

    # ─── Creation Tests ─────────────────────────────────────────────────────

    def test_01_employee_document_create(self):
        """Test creating a valid employee document record."""
        doc = self.env['hr.employee.document'].create({
            'name': 'VISA-001',
            'employee_ref_id': self.employee.id,
            'document_type_id': self.doc_type.id,
            'expiry_date': fields.Date.today() + timedelta(days=30),
        })
        self.assertTrue(doc.id, "Employee document should have a valid ID.")
        self.assertEqual(doc.name, 'VISA-001')
        self.assertEqual(doc.employee_ref_id.id, self.employee.id)

    def test_02_document_without_expiry(self):
        """Test that a document without expiry_date can be created."""
        doc = self.env['hr.employee.document'].create({
            'name': 'NO-EXPIRY-DOC',
            'employee_ref_id': self.employee.id,
        })
        self.assertTrue(doc.id)
        self.assertFalse(doc.expiry_date,
                         "Expiry date should be empty if not provided.")

    # ─── Constraint Tests ────────────────────────────────────────────────────

    def test_03_expiry_date_past_raises_user_error(self):
        """Test that setting an expiry date in the past raises ValidationError."""
        past_date = fields.Date.today() - timedelta(days=1)
        with self.assertRaises(ValidationError):
            self.env['hr.employee.document'].create({
                'name': 'EXPIRED-DOC',
                'employee_ref_id': self.employee.id,
                'expiry_date': past_date,
            })

    def test_04_expiry_date_today_is_allowed(self):
        """Test that setting expiry_date = today does NOT raise an error."""
        doc = self.env['hr.employee.document'].create({
            'name': 'EXPIRES-TODAY',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today(),
        })
        self.assertTrue(doc.id)

    # ─── Mail Reminder Tests ─────────────────────────────────────────────────

    def _mail_count(self):
        """Helper: count all mails sent to the employee's work email."""
        return self.env['mail.mail'].search_count(
            [('email_to', '=', self.employee.work_email)]
        )

    def test_05_mail_reminder_single(self):
        """'single' type: mail is sent exactly on the expiry date (today)."""
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-SINGLE',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today(),
            'notification_type': 'single',
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before + 1,
                         "Should send 1 mail on expiry date for 'single' type.")

    def test_06_mail_reminder_multi(self):
        """'multi' type: mail is sent before_days before the expiry date."""
        before_days = 5
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-MULTI',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=before_days),
            'notification_type': 'multi',
            'before_days': before_days,
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before + 1,
                         "Should send 1 mail when today == expiry_date - before_days.")

    def test_07_mail_reminder_everyday(self):
        """'everyday' type: mail is sent every day from (expiry - before_days) to expiry."""
        before_days = 10
        # expiry_date = today + 3 → today is within the range [today - 10, today + 3]
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-EVERYDAY',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=3),
            'notification_type': 'everyday',
            'before_days': before_days,
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before + 1,
                         "Should send mail when today is within the reminding range.")

    def test_08_mail_reminder_everyday_after(self):
        """'everyday_after' type: mail is sent from expiry_date up to before_days after."""
        before_days = 5
        # expiry_date = today → today is in [today, today + 5]
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-EVERYDAY-AFTER',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today(),
            'notification_type': 'everyday_after',
            'before_days': before_days,
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before + 1,
                         "Should send mail when today is in [expiry, expiry + before_days].")

    def test_09_mail_reminder_default(self):
        """Default (no notification_type): mail is sent exactly 7 days before expiry."""
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-DEFAULT',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=7),
            'notification_type': False,
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before + 1,
                         "Should send mail when 7 days remain before expiry.")

    def test_10_mail_reminder_no_trigger(self):
        """Test that no mail is sent when the condition is not met."""
        doc = self.env['hr.employee.document'].create({
            'name': 'MAIL-NO-TRIGGER',
            'employee_ref_id': self.employee.id,
            # expiry_date is 30 days away, 'single' only fires on exact expiry date
            'expiry_date': fields.Date.today() + timedelta(days=30),
            'notification_type': 'single',
        })
        before = self._mail_count()
        doc.mail_reminder()
        self.assertEqual(self._mail_count(), before,
                         "Should NOT send mail when today != expiry_date for 'single' type.")
