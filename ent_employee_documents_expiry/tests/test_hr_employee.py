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
Tests for hr_employee.py
Model: hr.employee  (extended with document_count + action_document_view)
"""
from datetime import timedelta
from odoo import fields
from odoo.tests.common import TransactionCase


class TestHrEmployee(TransactionCase):
    """Test cases for the HrEmployee model extension (hr.employee)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Alice Smith',
            'work_email': 'alice@example.com',
        })
        cls.doc_type = cls.env['document.type'].create({'name': 'Passport'})

    def test_01_document_count_initially_zero(self):
        """Test that a new employee starts with 0 documents."""
        self.employee._compute_document_count()
        self.assertEqual(self.employee.document_count, 0,
                         "New employee should have 0 documents.")

    def test_02_document_count_increments(self):
        """Test that document_count increases when a document is added."""
        self.env['hr.employee.document'].create({
            'name': 'DOC-001',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=60),
        })
        self.employee._compute_document_count()
        self.assertEqual(self.employee.document_count, 1,
                         "Employee should now have 1 document.")

    def test_03_document_count_multiple(self):
        """Test that document_count is correct when multiple documents are added."""
        self.env['hr.employee.document'].create({
            'name': 'DOC-002',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=90),
        })
        self.env['hr.employee.document'].create({
            'name': 'DOC-003',
            'employee_ref_id': self.employee.id,
            'expiry_date': fields.Date.today() + timedelta(days=120),
        })
        self.employee._compute_document_count()
        self.assertGreaterEqual(self.employee.document_count, 2,
                                "Employee should have at least 2 documents.")

    def test_04_action_document_view_structure(self):
        """Test that action_document_view returns a properly structured action dict."""
        action = self.employee.action_document_view()
        self.assertEqual(action['type'], 'ir.actions.act_window',
                         "Action type should be ir.actions.act_window.")
        self.assertEqual(action['res_model'], 'hr.employee.document',
                         "Action model should be hr.employee.document.")
        self.assertIn('list', action['view_mode'],
                      "Action view_mode should include list.")
        self.assertIn(str(self.employee.id), action['context'],
                      "Action context should include employee ID.")

    def test_05_action_document_view_domain(self):
        """Test that the domain in action_document_view filters by employee."""
        action = self.employee.action_document_view()
        domain = action['domain']
        self.assertIn(('employee_ref_id', '=', self.employee.id), domain,
                      "Domain should filter by the current employee's ID.")
