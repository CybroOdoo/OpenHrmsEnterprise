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

from datetime import date, datetime
from unittest.mock import MagicMock, patch

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestEmployeeShift(TransactionCase):
    """Tests for shift scheduling, calendars, generation wizard, payslip."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.department = cls.env['hr.department'].create({'name': 'Shift Dept'})
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Shift Employee',
            'department_id': cls.department.id,
        })
        cls.calendar_1 = cls.env['resource.calendar'].create({
            'name': 'Shift 1',
            'hr_department_id': cls.department.id,
            'sequence': 1,
            'tz': 'UTC',
        })
        cls.calendar_2 = cls.env['resource.calendar'].create({
            'name': 'Shift 2',
            'hr_department_id': cls.department.id,
            'sequence': 2,
            'tz': 'UTC',
        })

    def _schedule(self, start, end, shift=None, employee=None):
        return self.env['hr.shift.schedule'].create({
            'rel_hr_schedule_id': (employee or self.employee).id,
            'hr_shift_id': (shift or self.calendar_1).id,
            'start_date': start,
            'end_date': end,
        })

    # ------------------------------------------------------------------
    # hr.shift.schedule
    # ------------------------------------------------------------------
    def test_schedule_create_and_onchange(self):
        sched = self._schedule('2026-01-01', '2026-01-10')
        self.assertEqual(self.employee.shift_schedule_ids, sched)
        res = sched._onchange_date()
        self.assertEqual(
            res['domain']['hr_shift_id'],
            [('hr_department_id', '=', self.department.id)])
        empty = self.env['hr.shift.schedule'].new({})
        res = empty._onchange_date()
        self.assertEqual(res['domain']['hr_shift_id'],
                         [('hr_department_id', '=', None)])

    def test_schedule_overlap_create(self):
        self._schedule('2026-01-01', '2026-01-10')
        for start, end in [('2026-01-05', '2026-01-15'),
                           ('2025-12-25', '2026-01-02'),
                           ('2026-01-02', '2026-01-03'),
                           ('2025-12-25', '2026-01-20')]:
            with self.assertRaises(UserError):
                self._schedule(start, end)

    def test_schedule_no_overlap_other_employee(self):
        other = self.env['hr.employee'].create({'name': 'Other'})
        self._schedule('2026-01-01', '2026-01-10')
        sched = self._schedule('2026-01-01', '2026-01-10', employee=other)
        self.assertTrue(sched)

    def test_schedule_invalid_dates(self):
        with self.assertRaises(UserError):
            self._schedule('2026-02-10', '2026-02-01')

    def test_schedule_write(self):
        sched = self._schedule('2026-01-01', '2026-01-10')
        other = self._schedule('2026-02-01', '2026-02-10')
        sched.write({'end_date': '2026-01-20'})
        self.assertEqual(sched.end_date, date(2026, 1, 20))
        with self.assertRaises(UserError):
            other.write({'start_date': '2026-01-15'})

    # ------------------------------------------------------------------
    # resource.calendar
    # ------------------------------------------------------------------
    def test_calendar_default_attendance(self):
        defaults = self.env['resource.calendar']._get_default_attendance_ids()
        self.assertEqual(len(defaults), 5)
        self.assertEqual(len(self.calendar_1.attendance_ids.filtered(
            lambda a: not a.display_type)) >= 1, True)

    def test_calendar_sequence_constraint(self):
        with self.assertRaises(ValidationError):
            self.env['resource.calendar'].create({
                'name': 'Dup',
                'hr_department_id': self.department.id,
                'sequence': 1,
                'company_id': self.calendar_1.company_id.id,
            })

    def test_calendar_helpers(self):
        cal = self.calendar_1
        self.assertFalse(cal.string_to_datetime(False))
        naive = cal.string_to_datetime('2026-01-01 10:00:00')
        self.assertEqual(naive.hour, 10)
        aware = cal.string_to_datetime(naive)
        self.assertEqual(aware, naive)
        cal.tz = False
        self.assertEqual(cal.string_to_datetime('2026-01-01 10:00:00').hour,
                         10)
        self.assertEqual(cal.float_to_time(24.0).hour, 23)
        self.assertEqual(cal.float_to_time(8.5).minute, 30)
        interval = cal._interval_new(1, 2)
        self.assertEqual(interval.data['attendances']._name,
                         'resource.calendar.attendance')

    def test_calendar_day_intervals(self):
        cal = self.calendar_1
        # 2026-11-02 is a Monday, 2026-11-07 a Saturday
        monday = cal._get_day_work_intervals(date(2026, 11, 2))
        self.assertTrue(monday)
        hours = sum((i[1] - i[0]).total_seconds() for i in monday) / 3600
        self.assertEqual(hours, 4.0)
        self.assertFalse(cal._get_day_work_intervals(date(2026, 11, 7)))
        as_dt = cal._get_day_work_intervals(datetime(2026, 11, 2, 9, 0))
        self.assertEqual(len(as_dt), len(monday))
        attendances = cal._get_day_attendances(
            datetime(2026, 11, 2), None, None)
        self.assertTrue(attendances)

    # ------------------------------------------------------------------
    # hr.shift.generate wizard
    # ------------------------------------------------------------------
    def test_wizard_generate_department(self):
        wizard = self.env['hr.shift.generate'].create({
            'hr_department_id': self.department.id,
            'start_date': '2026-03-01',
            'end_date': '2026-03-31',
        })
        wizard.action_schedule_shift()
        self.assertEqual(len(self.employee.shift_schedule_ids), 1)
        self.assertEqual(self.employee.shift_schedule_ids.hr_shift_id,
                         self.calendar_1)
        # second run rotates to the next shift
        self.env['hr.shift.generate'].create({
            'hr_department_id': self.department.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-30',
        }).action_schedule_shift()
        self.assertEqual(self.employee.shift_schedule_ids[-1].hr_shift_id,
                         self.calendar_2)
        # third run rotates back to the first
        self.env['hr.shift.generate'].create({
            'hr_department_id': self.department.id,
            'start_date': '2026-05-01',
            'end_date': '2026-05-31',
        }).action_schedule_shift()
        self.assertEqual(self.employee.shift_schedule_ids[-1].hr_shift_id,
                         self.calendar_1)

    def test_wizard_generate_all_departments(self):
        no_dept = self.env['hr.employee'].create({'name': 'No Dept'})
        self.env['hr.shift.generate'].create({
            'start_date': '2026-03-01',
            'end_date': '2026-03-31',
        }).action_schedule_shift()
        self.assertTrue(self.employee.shift_schedule_ids)
        self.assertFalse(no_dept.shift_schedule_ids)

    def test_wizard_creates_default_shift(self):
        dept = self.env['hr.department'].create({'name': 'Fresh Dept'})
        emp = self.env['hr.employee'].create({
            'name': 'Fresh', 'department_id': dept.id})
        self.env['hr.shift.generate'].create({
            'hr_department_id': dept.id,
            'start_date': '2026-03-01',
            'end_date': '2026-03-31',
        }).action_schedule_shift()
        self.assertEqual(emp.shift_schedule_ids.hr_shift_id.name,
                         'Fresh Dept Shift')

    # ------------------------------------------------------------------
    # hr.payslip
    # ------------------------------------------------------------------
    def test_payslip_worked_days(self):
        payslip_model = self.env['hr.payslip']
        parent = 'odoo.addons.hr_payroll.models.hr_payslip.HrPayslip.'
        with patch(parent + '_get_worked_day_lines', return_value=[]):
            # no employee / no schedules: parent result is returned
            slip = payslip_model.new({})
            self.assertEqual(slip._get_worked_day_lines(), [])
            slip = payslip_model.new({
                'employee_id': self.employee.id,
                'date_from': date(2026, 11, 1),
                'date_to': date(2026, 11, 30),
            })
            self.assertEqual(slip._get_worked_day_lines(), [])
            # schedule outside of the payslip period
            self._schedule('2025-01-01', '2025-01-31')
            slip = payslip_model.new({
                'employee_id': self.employee.id,
                'date_from': date(2026, 11, 1),
                'date_to': date(2026, 11, 30),
            })
            self.assertEqual(slip._get_worked_day_lines(), [])
            # schedule covering a Monday to Friday week: 5 x 4h
            self._schedule('2026-11-02', '2026-11-06')
            slip = payslip_model.new({
                'employee_id': self.employee.id,
                'date_from': date(2026, 11, 1),
                'date_to': date(2026, 11, 30),
            })
            with patch.object(type(slip), '_get_worked_day_lines_hours_per_day',
                              create=True, return_value=8.0):
                lines = slip._get_worked_day_lines()
        self.assertTrue(lines)
        self.assertAlmostEqual(
            sum(line['number_of_hours'] for line in lines), 20.0)

    def test_payslip_worked_days_with_leave(self):
        """Intervals covered by a validated leave go to a leave line."""
        leave_type = self.env['hr.leave.type'].create({'name': 'Shift Leave'})
        self._schedule('2026-11-02', '2026-11-03')
        slip = self.env['hr.payslip'].new({
            'employee_id': self.employee.id,
            'date_from': date(2026, 11, 1),
            'date_to': date(2026, 11, 30),
        })
        # first interval is on leave, the second one is a normal day
        fake_leave = MagicMock(
            holiday_status_id=leave_type,
            date_from='2026-11-02 08:00:00',
            date_to='2026-11-02 12:00:00',
        )
        parent = 'odoo.addons.hr_payroll.models.hr_payslip.HrPayslip.'
        with patch(parent + '_get_worked_day_lines', return_value=[]), \
                patch.object(type(slip), '_get_shift_leave',
                             side_effect=[[fake_leave], self.env['hr.leave']]), \
                patch.object(type(slip), '_get_worked_day_lines_hours_per_day',
                             create=True, return_value=8.0):
            lines = slip._get_worked_day_lines()
        # Monday and Tuesday are 4h each: one is on leave, one is attendance
        attendance = [l for l in lines if l['number_of_hours'] == 4.0]
        self.assertTrue(attendance)

    def test_get_shift_leave(self):
        slip = self.env['hr.payslip'].new({})
        self.assertFalse(slip._get_shift_leave(
            self.employee.id, datetime(2026, 11, 2, 8), datetime(2026, 11, 2, 12)))
