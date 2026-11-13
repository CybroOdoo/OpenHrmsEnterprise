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
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestHrEmployeeDocument(TransactionCase):
    """Test cases for hr.employee.document integration with employee.checklist."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Employee = cls.env['hr.employee']
        cls.Checklist = cls.env['employee.checklist']
        cls.Document = cls.env['hr.employee.document']

        cls.employee = cls.Employee.create({
            'name': 'Test Document Employee',
        })

        cls.entry_checklist = cls.Checklist.create({
            'name': 'Passport Copy',
            'document_type': 'entry',
        })

        cls.exit_checklist = cls.Checklist.create({
            'name': 'No Objection Certificate',
            'document_type': 'exit',
        })

        cls.other_checklist = cls.Checklist.create({
            'name': 'Course Certificate',
            'document_type': 'other',
        })

    def _create_employee_document(self, name, checklist):
        """Helper to create an employee document handling any optional or required fields."""
        vals = {
            'name': name,
            'employee_ref_id': self.employee.id,
            'checklist_document_id': checklist.id if checklist else False,
        }
        if 'document_type_id' in self.Document._fields and 'document.type' in self.env:
            doc_type = self.env['document.type'].search([], limit=1)
            if not doc_type:
                doc_type = self.env['document.type'].create({'name': 'Test Document Type'})
            vals['document_type_id'] = doc_type.id
        return self.Document.create(vals)

    def test_01_create_document_entry_checklist(self):
        """Test creating an employee document with entry checklist auto-links to employee."""
        self.assertNotIn(self.entry_checklist, self.employee.entry_checklist_ids)

        self._create_employee_document('Employee Passport Document', self.entry_checklist)

        self.assertIn(self.entry_checklist, self.employee.entry_checklist_ids)

    def test_02_create_document_exit_checklist(self):
        """Test creating an employee document with exit checklist auto-links to employee."""
        self.assertNotIn(self.exit_checklist, self.employee.exit_checklist_ids)

        self._create_employee_document('Employee NOC Document', self.exit_checklist)

        self.assertIn(self.exit_checklist, self.employee.exit_checklist_ids)

    def test_03_create_document_other_checklist(self):
        """Test creating an employee document with other checklist does not affect entry/exit."""
        initial_entry = len(self.employee.entry_checklist_ids)
        initial_exit = len(self.employee.exit_checklist_ids)

        self._create_employee_document('Employee Other Certificate', self.other_checklist)

        self.assertEqual(len(self.employee.entry_checklist_ids), initial_entry)
        self.assertEqual(len(self.employee.exit_checklist_ids), initial_exit)

    def test_04_unlink_document_entry_checklist(self):
        """Test unlinking an entry checklist document unlinks checklist from employee."""
        doc = self._create_employee_document('Employee Passport to Unlink', self.entry_checklist)
        self.assertIn(self.entry_checklist, self.employee.entry_checklist_ids)

        doc.unlink()
        self.assertNotIn(self.entry_checklist, self.employee.entry_checklist_ids)

    def test_05_unlink_document_exit_checklist(self):
        """Test unlinking an exit checklist document unlinks checklist from employee."""
        doc = self._create_employee_document('Employee NOC to Unlink', self.exit_checklist)
        self.assertIn(self.exit_checklist, self.employee.exit_checklist_ids)

        doc.unlink()
        self.assertNotIn(self.exit_checklist, self.employee.exit_checklist_ids)

    def test_06_unlink_keeps_other_checklist_lines(self):
        """Unlinking a document must only untick its own checklist line."""
        other_entry = self.Checklist.create({
            'name': 'Address Proof',
            'document_type': 'entry',
        })
        passport = self._create_employee_document(
            'Employee Passport', self.entry_checklist)
        self._create_employee_document('Employee Address', other_entry)

        passport.unlink()
        self.assertNotIn(self.entry_checklist, self.employee.entry_checklist_ids)
        self.assertIn(other_entry, self.employee.entry_checklist_ids)

    def test_07_unlink_keeps_checklist_used_by_another_document(self):
        """The checklist stays ticked while another document still uses it."""
        first = self._create_employee_document(
            'Passport page 1', self.entry_checklist)
        self._create_employee_document('Passport page 2', self.entry_checklist)

        first.unlink()
        self.assertIn(self.entry_checklist, self.employee.entry_checklist_ids)
