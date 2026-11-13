# -*- coding: utf-8 -*-
################################################################################
#
#    A part of OpenHRMS Project <https://www.openhrms.com>
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions (odoo@cybrosys.com)
#
#    This program is under the terms of the Odoo Proprietary License v1.0(OPL-1)
#    It is forbidden to publish, distribute, sublicense, or sell copies of the
#    Software or modified copies of the Software.
#
#    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
#    IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
#    DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
#    OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE
#    USE OR OTHER DEALINGS IN THE SOFTWARE.
#
################################################################################
from datetime import date

from odoo.tests import tagged

from odoo.addons.hr_payroll.tests.common import TestPayslipBase


@tagged('post_install', '-at_install')
class TestHrPayslip(TestPayslipBase):

    def test_compute_input_line_ids_and_action_payslip_done(self):
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.richard_emp.id,
            'version_id': self.richard_emp.version_id.id,
            'type': 'cash',
            'duration_type': 'hours',
            'cash_hrs_amount': 150.0,
            'state': 'approved',
            'payslip_paid': False,
        })
        struct = self.structure_type.default_struct_id
        if not struct:
            struct = self.env['hr.payroll.structure'].create({
                'name': 'Test OT Structure',
                'type_id': self.structure_type.id,
                'use_overtime': True,
            })
        else:
            struct.use_overtime = True

        slip = self.env['hr.payslip'].create({
            'employee_id': self.richard_emp.id,
            'struct_id': struct.id,
            'date_from': date(2026, 6, 1),
            'date_to': date(2026, 6, 30),
            'name': 'Test Payslip',
        })
        slip._compute_input_line_ids()
        self.assertIn(overtime, slip.overtime_ids)
        ot_input = slip.input_line_ids.filtered(lambda i: i.input_type_id.code == 'OT100')
        self.assertTrue(ot_input)
        self.assertEqual(ot_input.amount, 150.0)

        lines = slip._get_payslip_lines()
        ot_lines = [l for l in lines if l.get('code') == 'OT100']
        self.assertTrue(ot_lines)
        self.assertEqual(ot_lines[0]['amount'], 150.0)

        slip.compute_sheet()
        slip.action_payslip_done()
        self.assertTrue(overtime.payslip_paid)
