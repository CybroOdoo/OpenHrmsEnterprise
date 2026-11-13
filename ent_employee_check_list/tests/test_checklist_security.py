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
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestChecklistSecurity(TransactionCase):
    """Test access rights and security permissions for employee.checklist."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Users = cls.env['res.users']
        cls.Checklist = cls.env['employee.checklist']

        # Group refs
        cls.group_hr_user = cls.env.ref('hr.group_hr_user')
        cls.group_internal_user = cls.env.ref('base.group_user')

        # HR Officer User
        cls.hr_officer = cls.Users.create({
            'name': 'Test HR Officer',
            'login': 'test_hr_officer@example.com',
            'group_ids': [
                Command.set([cls.group_internal_user.id, cls.group_hr_user.id])
            ],
        })

        # Regular Internal Employee User (without HR Officer rights)
        cls.regular_employee = cls.Users.create({
            'name': 'Test Regular Employee',
            'login': 'test_regular_employee@example.com',
            'group_ids': [
                Command.set([cls.group_internal_user.id])
            ],
        })

        # Create a base checklist item for testing
        cls.test_checklist = cls.Checklist.create({
            'name': 'Base Test Checklist Item',
            'document_type': 'entry',
        })

    def test_01_hr_officer_full_crud_access(self):
        """Test HR Officer has full CRUD rights on employee.checklist."""
        # Create
        checklist = self.Checklist.with_user(self.hr_officer).create({
            'name': 'HR Officer Created Checklist',
            'document_type': 'entry',
        })
        self.assertTrue(checklist.id)

        # Read
        checklist_read = self.Checklist.with_user(self.hr_officer).browse(checklist.id)
        self.assertEqual(checklist_read.name, 'HR Officer Created Checklist')

        # Write
        checklist_read.write({'name': 'HR Officer Updated Checklist'})
        self.assertEqual(checklist.name, 'HR Officer Updated Checklist')

        # Unlink
        checklist_read.unlink()
        self.assertFalse(checklist.exists())

    def test_02_employee_user_read_access_granted(self):
        """Test regular internal employee can read employee.checklist records."""
        checklist_read = self.Checklist.with_user(self.regular_employee).browse(self.test_checklist.id)
        self.assertEqual(checklist_read.name, self.test_checklist.name)

    def test_03_employee_user_create_access_denied(self):
        """Test regular internal employee cannot create employee.checklist records."""
        with self.assertRaises(AccessError):
            self.Checklist.with_user(self.regular_employee).create({
                'name': 'Unauthorized Checklist Item',
                'document_type': 'entry',
            })

    def test_04_employee_user_write_access_denied(self):
        """Test regular internal employee cannot edit employee.checklist records."""
        checklist = self.Checklist.with_user(self.regular_employee).browse(self.test_checklist.id)
        with self.assertRaises(AccessError):
            checklist.write({'name': 'Unauthorized Change'})

    def test_05_employee_user_unlink_access_denied(self):
        """Test regular internal employee cannot delete employee.checklist records."""
        checklist = self.Checklist.with_user(self.regular_employee).browse(self.test_checklist.id)
        with self.assertRaises(AccessError):
            checklist.unlink()
