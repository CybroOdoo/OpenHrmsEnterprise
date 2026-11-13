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
from datetime import datetime

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.addons.mail.tests.common import mail_new_test_user

from odoo.addons.hr.tests.common import TestHrCommon


@tagged('post_install', '-at_install')
class TestHrOvertime(TestHrCommon):

    def test_domain_employee_limits_to_current_employee_for_non_hr_user(self):
        demo_user = mail_new_test_user(
            self.env,
            name='Overtime Demo',
            login='overtime_demo',
            groups='base.group_user',
            email='overtime.demo@example.com',
        )
        officer_employee = self.env['hr.employee'].create({
            'name': 'Demo Employee',
            'user_id': demo_user.id,
        })
        overtime = self.env['hr.overtime'].with_user(demo_user)
        domain = overtime._domain_employee()
        self.assertEqual(domain, [('id', '=', officer_employee.id)])

    def test_domain_employee_is_open_for_hr_user(self):
        overtime = self.env['hr.overtime'].with_user(self.res_users_hr_manager)
        self.assertEqual(overtime._domain_employee(), [])

    def test_create_assigns_sequence_name(self):
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        self.assertTrue(overtime.name)
        self.assertNotEqual(overtime.name, '/')

    def test_compute_days_no_tmp_for_hours_and_days(self):
        overtime_hours = self.env['hr.overtime'].new({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 13, 0, 0),
            'duration_type': 'hours',
        })
        overtime_hours._compute_days_no_tmp()
        self.assertEqual(overtime_hours.days_no_tmp, 4.0)

        overtime_days = self.env['hr.overtime'].new({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 7, 1, 9, 0, 0),
            'duration_type': 'days',
        })
        overtime_days._compute_days_no_tmp()
        self.assertEqual(overtime_days.days_no_tmp, 1.0)

    def test_check_date_blocks_overlapping_request(self):
        self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 11, 0, 0),
        })
        with self.assertRaises(ValidationError):
            self.env['hr.overtime'].create({
                'employee_id': self.employee.id,
                'date_from': datetime(2026, 6, 30, 10, 0, 0),
                'date_to': datetime(2026, 6, 30, 12, 0, 0),
            })

    def test_action_submit_and_reject(self):
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        overtime.action_submit()
        self.assertEqual(overtime.state, 'f_approve')
        overtime.with_user(self.res_users_hr_manager).action_reject()
        self.assertEqual(overtime.state, 'refused')

    def test_action_approve_creates_leave_allocation(self):
        leave_type = self.env['hr.leave.type'].create({
            'name': 'Overtime Test Leave',
            'request_unit': 'day',
        })
        ot_type = self.env['overtime.type'].create({
            'name': 'Overtime Leave Test',
            'type': 'leave',
            'duration_type': 'days',
            'leave_type_id': leave_type.id,
        })
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'type': 'leave',
            'duration_type': 'days',
            'overtime_type_id': ot_type.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 7, 1, 9, 0, 0),
        })
        overtime.action_submit()
        self.assertEqual(overtime.state, 'f_approve')
        overtime.with_user(self.res_users_hr_manager).action_approve()
        self.assertEqual(overtime.state, 'approved')
        self.assertTrue(overtime.leave_id)
        self.assertEqual(overtime.leave_id.employee_id, self.employee)
        self.assertEqual(overtime.leave_id.number_of_days, 1.0)

    def test_action_approve_unauthorized_user_raises_error(self):
        demo_user = mail_new_test_user(
            self.env,
            name='Regular User',
            login='regular_user',
            groups='base.group_user',
            email='regular.user@example.com',
        )
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        overtime.action_submit()
        with self.assertRaises(UserError):
            overtime.with_user(demo_user).action_approve()

    def test_cash_amount_computation(self):
        self.employee.version_id.over_hour = 20.0
        self.employee.version_id.over_day = 160.0
        ot_type = self.env['overtime.type'].create({
            'name': 'Test Cash OT',
            'type': 'cash',
            'duration_type': 'hours',
        })
        self.env['overtime.type.rule'].create({
            'name': 'OT Rule 1',
            'type_line_id': ot_type.id,
            'from_hrs': 0.0,
            'to_hrs': 10.0,
            'hrs_amount': 1.5,
        })
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'type': 'cash',
            'duration_type': 'hours',
            'overtime_type_id': ot_type.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 13, 0, 0),
        })
        overtime._compute_days_no_tmp()
        self.assertEqual(overtime.days_no_tmp, 4.0)
        overtime._onchange_overtime_type_id()
        self.assertEqual(overtime.cash_hrs_amount, 4.0 * 20.0 * 1.5)

        ot_type_days = self.env['overtime.type'].create({
            'name': 'Test Cash OT Days',
            'type': 'cash',
            'duration_type': 'days',
        })
        self.env['overtime.type.rule'].create({
            'name': 'OT Rule Days',
            'type_line_id': ot_type_days.id,
            'from_hrs': 0.0,
            'to_hrs': 5.0,
            'hrs_amount': 2.0,
        })
        overtime_days = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'type': 'cash',
            'duration_type': 'days',
            'overtime_type_id': ot_type_days.id,
            'date_from': datetime(2026, 7, 2, 9, 0, 0),
            'date_to': datetime(2026, 7, 4, 9, 0, 0),
        })
        overtime_days._compute_days_no_tmp()
        self.assertEqual(overtime_days.days_no_tmp, 2.0)
        overtime_days._onchange_overtime_type_id()
        self.assertEqual(overtime_days.cash_day_amount, 2.0 * 160.0 * 2.0)

    def test_compute_version_id_uses_hr_version_lookup_without_employee_field_read(self):
        overtime = self.env['hr.overtime'].create({
            'employee_id': self.employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        overtime._compute_version_id()
        self.assertEqual(overtime.version_id, self.employee.version_id)

    def test_is_current_user_computation(self):
        demo_user = mail_new_test_user(
            self.env,
            name='Current User Test',
            login='current_user_test',
            groups='base.group_user',
            email='current.user.test@example.com',
        )
        emp = self.env['hr.employee'].create({
            'name': 'Current User Employee',
            'user_id': demo_user.id,
        })
        overtime = self.env['hr.overtime'].create({
            'employee_id': emp.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        self.assertTrue(overtime.with_user(demo_user).is_current_user)
        self.assertFalse(overtime.with_user(self.res_users_hr_manager).is_current_user)

    def test_approver_cannot_act_on_own_request(self):
        approver_employee = self.env['hr.employee'].create({
            'name': 'Approver Employee',
            'user_id': self.res_users_hr_manager.id,
        })
        overtime = self.env['hr.overtime'].with_user(self.res_users_hr_manager).create({
            'employee_id': approver_employee.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        overtime.with_user(self.res_users_hr_manager).action_submit()
        self.assertEqual(overtime.state, 'f_approve')

        with self.assertRaises(UserError):
            overtime.with_user(self.res_users_hr_manager).action_approve()

        with self.assertRaises(UserError):
            overtime.with_user(self.res_users_hr_manager).action_reject()

    def test_regular_user_cannot_write_protected_fields(self):
        demo_user = mail_new_test_user(
            self.env,
            name='Normal Employee',
            login='normal_emp',
            groups='base.group_user',
            email='normal.emp@example.com',
        )
        emp = self.env['hr.employee'].create({
            'name': 'Normal Employee Record',
            'user_id': demo_user.id,
        })
        overtime = self.env['hr.overtime'].with_user(demo_user).create({
            'employee_id': emp.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        with self.assertRaises(UserError):
            overtime.with_user(demo_user).write({'state': 'approved'})

        with self.assertRaises(UserError):
            overtime.with_user(demo_user).write({'cash_hrs_amount': 500.0})

        with self.assertRaises(UserError):
            overtime.with_user(demo_user).write({'payslip_paid': True})

    def test_regular_user_cannot_write_or_create_non_draft(self):
        demo_user = mail_new_test_user(
            self.env,
            name='Normal Employee 2',
            login='normal_emp2',
            groups='base.group_user',
            email='normal.emp2@example.com',
        )
        emp = self.env['hr.employee'].create({
            'name': 'Normal Employee 2 Record',
            'user_id': demo_user.id,
        })
        with self.assertRaises(UserError):
            self.env['hr.overtime'].with_user(demo_user).create({
                'employee_id': emp.id,
                'state': 'approved',
                'date_from': datetime(2026, 6, 30, 9, 0, 0),
                'date_to': datetime(2026, 6, 30, 10, 0, 0),
            })

        overtime = self.env['hr.overtime'].with_user(demo_user).create({
            'employee_id': emp.id,
            'date_from': datetime(2026, 6, 30, 9, 0, 0),
            'date_to': datetime(2026, 6, 30, 10, 0, 0),
        })
        overtime.with_user(demo_user).action_submit()
        self.assertEqual(overtime.state, 'f_approve')

        with self.assertRaises(UserError):
            overtime.with_user(demo_user).write({'desc': 'Modified after submit'})
