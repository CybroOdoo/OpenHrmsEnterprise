# -*- coding: utf-8 -*-
######################################################################################
#
#    A part of Open HRMS Project <https://www.openhrms.com>
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Cybrosys Techno Solutions (odoo@cybrosys.com)
#
#    This program is under the terms of the Odoo Proprietary License v1.0 (OPL-1)
#    It is forbidden to publish, distribute, sublicense, or sell copies of the Software
#    or modified copies of the Software.
#
#    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
#    IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
#    DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,
#    ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
#    DEALINGS IN THE SOFTWARE.
#
########################################################################################
from odoo import Command
from odoo.tools import mute_logger
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestEmployeeChecklist(TransactionCase):
    """Test cases for employee.checklist model and hr.employee checklist progress calculation."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Checklist = cls.env['employee.checklist']
        cls.Employee = cls.env['hr.employee']

        # Create entry checklist records
        cls.entry_check_1 = cls.Checklist.create({
            'name': 'Test Degree Certificate',
            'document_type': 'entry',
            'sequence': 10,
        })
        cls.entry_check_2 = cls.Checklist.create({
            'name': 'Test ID Proof',
            'document_type': 'entry',
            'sequence': 20,
        })

        # Create exit checklist records
        cls.exit_check_1 = cls.Checklist.create({
            'name': 'Test Handover Company Laptop',
            'document_type': 'exit',
            'sequence': 10,
        })
        cls.exit_check_2 = cls.Checklist.create({
            'name': 'Test Revoke Access Credentials',
            'document_type': 'exit',
            'sequence': 20,
        })

        # Create other checklist record
        cls.other_check = cls.Checklist.create({
            'name': 'Test Medical Clearance',
            'document_type': 'other',
            'sequence': 30,
        })

        # Create a test employee
        cls.employee = cls.Employee.create({
            'name': 'Test Employee Checklist User',
        })

    def test_01_checklist_creation_and_ordering(self):
        """Test checklist record creation, attributes, and sequence ordering."""
        self.assertEqual(self.entry_check_1.name, 'Test Degree Certificate')
        self.assertEqual(self.entry_check_1.document_type, 'entry')
        self.assertEqual(self.entry_check_1.sequence, 10)

        self.assertEqual(self.exit_check_1.name, 'Test Handover Company Laptop')
        self.assertEqual(self.exit_check_1.document_type, 'exit')

        self.assertEqual(self.other_check.name, 'Test Medical Clearance')
        self.assertEqual(self.other_check.document_type, 'other')

        # Check sequence ordering
        checklists = self.Checklist.search([
            ('id', 'in', [self.entry_check_1.id, self.entry_check_2.id])
        ])
        self.assertEqual(checklists[0], self.entry_check_1)
        self.assertEqual(checklists[1], self.entry_check_2)

    def test_02_checklist_copy_behavior(self):
        """Test copy behavior on employee.checklist (name has copy=False and required=True)."""
        # Copy with explicit name succeeds
        copied_checklist = self.entry_check_1.copy(default={'name': 'Copy of Test Degree Certificate'})
        self.assertEqual(copied_checklist.name, 'Copy of Test Degree Certificate')
        self.assertEqual(copied_checklist.document_type, self.entry_check_1.document_type)

        # Copy without name raises an exception because name is required and copy=False
        with mute_logger('odoo.sql_db'), self.assertRaises(Exception):
            self.entry_check_1.copy()

    def test_03_entry_progress_computation(self):
        """Test entry_progress calculation on hr.employee."""
        total_entry = self.Checklist.search_count([('document_type', '=', 'entry')])
        self.assertGreater(total_entry, 0)

        # Initial progress should be 0.0
        self.assertEqual(self.employee.entry_progress, 0.0)

        # Link 1 entry checklist item
        self.employee.write({
            'entry_checklist_ids': [Command.link(self.entry_check_1.id)]
        })
        expected_progress = (1 * 100.0) / total_entry
        self.assertAlmostEqual(self.employee.entry_progress, expected_progress, places=2)

        # Link another entry checklist item
        self.employee.write({
            'entry_checklist_ids': [Command.link(self.entry_check_2.id)]
        })
        expected_progress_2 = (2 * 100.0) / total_entry
        self.assertAlmostEqual(self.employee.entry_progress, expected_progress_2, places=2)

        # Link all entry checklist items
        all_entry_checklists = self.Checklist.search([('document_type', '=', 'entry')])
        self.employee.write({
            'entry_checklist_ids': [Command.set(all_entry_checklists.ids)]
        })
        self.assertEqual(self.employee.entry_progress, 100.0)

        # Clear entry checklist items
        self.employee.write({
            'entry_checklist_ids': [Command.clear()]
        })
        self.assertEqual(self.employee.entry_progress, 0.0)

    def test_04_exit_progress_computation(self):
        """Test exit_progress calculation on hr.employee."""
        total_exit = self.Checklist.search_count([('document_type', '=', 'exit')])
        self.assertGreater(total_exit, 0)

        # Initial exit progress should be 0.0
        self.assertEqual(self.employee.exit_progress, 0.0)

        # Link 1 exit checklist item
        self.employee.write({
            'exit_checklist_ids': [Command.link(self.exit_check_1.id)]
        })
        expected_progress = (1 * 100.0) / total_exit
        self.assertAlmostEqual(self.employee.exit_progress, expected_progress, places=2)

        # Link all exit checklist items
        all_exit_checklists = self.Checklist.search([('document_type', '=', 'exit')])
        self.employee.write({
            'exit_checklist_ids': [Command.set(all_exit_checklists.ids)]
        })
        self.assertEqual(self.employee.exit_progress, 100.0)

        # Clear exit checklist items
        self.employee.write({
            'exit_checklist_ids': [Command.clear()]
        })
        self.assertEqual(self.employee.exit_progress, 0.0)

    def test_05_progress_independence_and_defaults(self):
        """Test that entry and exit progress are independent, and default fields are set."""
        # Link only entry checklist
        self.employee.write({
            'entry_checklist_ids': [Command.link(self.entry_check_1.id)]
        })
        self.assertGreater(self.employee.entry_progress, 0.0)
        self.assertEqual(self.employee.exit_progress, 0.0)

        # Link only exit checklist
        self.employee.write({
            'entry_checklist_ids': [Command.clear()],
            'exit_checklist_ids': [Command.link(self.exit_check_1.id)],
        })
        self.assertEqual(self.employee.entry_progress, 0.0)
        self.assertGreater(self.employee.exit_progress, 0.0)

    def test_06_progress_recomputed_when_checklists_change(self):
        """Progress follows the number of checklist records."""
        self.employee.write({
            'entry_checklist_ids': [Command.set(self.entry_check_1.ids)],
        })
        total_entry = self.Checklist.search_count([('document_type', '=', 'entry')])
        self.assertAlmostEqual(
            self.employee.entry_progress, 100.0 / total_entry, places=2)

        new_check = self.Checklist.create({
            'name': 'Test Police Clearance',
            'document_type': 'entry',
        })
        self.assertAlmostEqual(
            self.employee.entry_progress, 100.0 / (total_entry + 1), places=2)

        new_check.unlink()
        self.assertAlmostEqual(
            self.employee.entry_progress, 100.0 / total_entry, places=2)

    def test_07_progress_is_zero_without_checklists(self):
        """The progress is assigned even when no checklist exists."""
        self.Checklist.search([('document_type', '=', 'exit')]).unlink()
        employee = self.Employee.create({'name': 'Test Progress Employee'})
        self.assertEqual(employee.exit_progress, 0.0)
