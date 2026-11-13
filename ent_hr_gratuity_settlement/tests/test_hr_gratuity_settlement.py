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
from datetime import date, timedelta

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestGratuityCommon(TransactionCase):
    """Common fixtures: accounting configuration + duration brackets are
    created once at class level (static, no drift risk). The eligible
    employee is (re)created per-test in setUp()."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Deactivate pre-existing active configs to ensure clean isolation
        cls.env['hr.gratuity.accounting.configuration'].search([]).write({'active': False})
        cls.company = cls.env.company

        cls.journal = cls.env['account.journal'].create({
            'name': 'Gratuity Journal',
            'code': 'GRTJ',
            'type': 'general',
            'company_id': cls.company.id,
        })
        cls.credit_account = cls.env['account.account'].create({
            'name': 'Gratuity Credit Account',
            'code': 'GRT100',
            'account_type': 'liability_current',
        })
        cls.debit_account = cls.env['account.account'].create({
            'name': 'Gratuity Debit Account',
            'code': 'GRT200',
            'account_type': 'expense',
        })

        cls.accounting_conf = cls.env['hr.gratuity.accounting.configuration'].create({
            'name': 'Unlimited Contract Gratuity',
            'config_contract_type': 'unlimited',
            'gratuity_journal_id': cls.journal.id,
            'gratuity_credit_account_id': cls.credit_account.id,
            'gratuity_debit_account_id': cls.debit_account.id,
        })

        cls.env['gratuity.configuration'].create([
            {
                'gratuity_accounting_configuration_id': cls.accounting_conf.id,
                'name': '0-5 Years',
                'from_year': 0,
                'to_year': 5,
                'percentage': 0.5,
                'employee_daily_wage_days': 30,
                'employee_working_days': 21,
            },
            {
                'gratuity_accounting_configuration_id': cls.accounting_conf.id,
                'name': '5+ Years',
                'from_year': 5,
                'percentage': 1,
                'employee_daily_wage_days': 30,
                'employee_working_days': 30,
            },
        ])

    def setUp(self):
        super().setUp()
        self.employee = self.env['hr.employee'].create({
            'name': 'Gratuity Test Employee',
            'contract_state': 'open',
            'wage_type': 'monthly',
            'wage': 3000,
        })
        self.employee.write({'date_start': date.today() - timedelta(days=365 * 6)})
        self.employee.invalidate_recordset(['date_start'])


@tagged('post_install', '-at_install')
class TestGratuityConfiguration(TransactionCase):

    def test_onchange_year_invalid(self):
        config = self.env['gratuity.configuration'].new({
            'name': 'Invalid Range',
            'from_year': 5,
            'to_year': 2,
        })
        res = config._onchange_year()
        self.assertIn('warning', res)

    def test_constrains_year_invalid(self):
        with self.assertRaises(ValidationError):
            self.env['gratuity.configuration'].create({
                'name': 'Invalid Year Range Constrain',
                'from_year': 5,
                'to_year': 2,
            })

    def test_onchange_year_valid(self):
        config = self.env['gratuity.configuration'].new({
            'name': 'Valid Range',
            'from_year': 0,
            'to_year': 5,
        })
        res = config._onchange_year()
        self.assertIsNone(res)

    def test_compute_yr_field_required(self):
        config_from_only = self.env['gratuity.configuration'].create({
            'name': 'Only From',
            'from_year': 5,
        })
        self.assertTrue(config_from_only.yr_from_flag)
        self.assertFalse(config_from_only.yr_to_flag)

        config_to_only = self.env['gratuity.configuration'].create({
            'name': 'Only To',
            'to_year': 5,
        })
        self.assertFalse(config_to_only.yr_from_flag)
        self.assertTrue(config_to_only.yr_to_flag)


@tagged('post_install', '-at_install')
class TestGratuityAccountingConfiguration(TransactionCase):

    def test_name_unique_constraint(self):
        self.env['hr.gratuity.accounting.configuration'].create({'name': 'Unique Test Config A'})
        with self.assertRaises(Exception):
            with self.env.cr.savepoint():
                self.env['hr.gratuity.accounting.configuration'].create({'name': 'Unique Test Config A'})

    def test_onchange_date_invalid(self):
        config = self.env['hr.gratuity.accounting.configuration'].new({
            'name': 'Date Check Invalid',
            'gratuity_start_date': date.today(),
            'gratuity_end_date': date.today() - timedelta(days=1),
        })
        res = config._onchange_date()
        self.assertIn('warning', res)

    def test_constrains_date_invalid(self):
        with self.assertRaises(ValidationError):
            self.env['hr.gratuity.accounting.configuration'].create({
                'name': 'Invalid Date Range Constrain',
                'gratuity_start_date': date.today(),
                'gratuity_end_date': date.today() - timedelta(days=1),
            })

    def test_onchange_date_valid(self):
        config = self.env['hr.gratuity.accounting.configuration'].new({
            'name': 'Date Check Valid',
            'gratuity_start_date': date.today() - timedelta(days=1),
            'gratuity_end_date': date.today() + timedelta(days=30),
        })
        res = config._onchange_date()
        self.assertIsNone(res)

    def test_gratuity_configuration_table_relation(self):
        config = self.env['hr.gratuity.accounting.configuration'].create({
            'name': 'With Lines',
        })
        self.env['gratuity.configuration'].create({
            'gratuity_accounting_configuration_id': config.id,
            'name': 'Line 1',
            'from_year': 0,
            'to_year': 5,
        })
        self.assertEqual(len(config.gratuity_configuration_table_ids), 1)


@tagged('post_install', '-at_install')
class TestHrTraining(TransactionCase):

    def test_default_state(self):
        employee = self.env['hr.employee'].create({'name': 'Training Employee'})
        training = self.env['hr.training'].create({
            'employee_id': employee.id,
            'start_date': date.today(),
            'end_date': date.today() + timedelta(days=90),
        })
        self.assertEqual(training.state, 'new')
        self.assertEqual(training.employee_id, employee)


@tagged('post_install', '-at_install')
class TestHrEmployee(TransactionCase):

    def test_create_auto_creates_training(self):
        employee = self.env['hr.employee'].create({
            'name': 'Probation Employee',
            'date_start': date.today(),
            'trial_date_end': date.today() + timedelta(days=90),
            'contract_state': 'probation',
        })
        self.assertTrue(employee.probation_id)
        self.assertEqual(employee.probation_id.employee_id, employee)

    def test_action_approve(self):
        employee = self.env['hr.employee'].create({
            'name': 'Approve Employee',
            'date_start': date.today(),
            'trial_date_end': date.today() + timedelta(days=90),
            'contract_state': 'probation',
        })
        employee.action_approve()
        self.assertEqual(employee.contract_state, 'open')
        self.assertFalse(employee.is_approve)

    def test_write_blocks_unapproved_open_transition(self):
        employee = self.env['hr.employee'].create({
            'name': 'Blocked Employee',
            'date_start': date.today(),
            'trial_date_end': date.today() + timedelta(days=90),
            'contract_state': 'probation',
        })
        with self.assertRaises(UserError):
            employee.write({'contract_state': 'open'})

    def test_write_blocks_cancel_close_draft(self):
        employee = self.env['hr.employee'].create({
            'name': 'Blocked Employee 2',
            'date_start': date.today(),
            'trial_date_end': date.today() + timedelta(days=90),
            'contract_state': 'probation',
        })
        for target_state in ('cancel', 'close', 'draft'):
            with self.assertRaises(UserError):
                employee.write({'contract_state': target_state})

    def test_write_auto_creates_missing_training(self):
        employee = self.env['hr.employee'].create({'name': 'Late Probation Employee'})
        employee.write({
            'date_start': date.today(),
            'trial_date_end': date.today() + timedelta(days=60),
        })
        employee.write({'contract_state': 'probation'})
        training = self.env['hr.training'].search(
            [('employee_id', '=', employee.id)])
        self.assertTrue(training)


@tagged('post_install', '-at_install')
class TestHrLeave(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.leave_type_day = cls.env['hr.leave.type'].create({
            'name': 'Unpaid Day Test Type',
            'requires_allocation': False,
            'request_unit': 'day',
            'leave_validation_type': 'no_validation',
            'unpaid': True,
        })
        cls.leave_type_half = cls.env['hr.leave.type'].create({
            'name': 'Unpaid Half-Day Test Type',
            'requires_allocation': False,
            'request_unit': 'half_day',
            'leave_validation_type': 'no_validation',
            'unpaid': True,
        })

        cls.employee = cls.env['hr.employee'].create({
            'name': 'Leave Test Employee',
            'contract_state': 'probation',
            'date_start': date.today() - timedelta(days=30),
            'trial_date_end': date.today() + timedelta(days=180),
        })
        if not cls.employee.probation_id:
            training = cls.env['hr.training'].create({
                'employee_id': cls.employee.id,
                'start_date': cls.employee.date_start,
                'end_date': cls.employee.trial_date_end,
            })
            cls.employee.probation_id = training.id

    @staticmethod
    def _get_next_weekdays(start_date, n):
        days = []
        cur = start_date + timedelta(days=1)
        while len(days) < n:
            if cur.weekday() < 5:
                days.append(cur)
            cur += timedelta(days=1)
        return days

    def test_full_day_leave_extends_probation(self):
        training = self.employee.probation_id
        old_end = training.end_date
        weekdays = self._get_next_weekdays(date.today(), 2)
        leave = self.env['hr.leave'].create({
            'employee_id': self.employee.id,
            'holiday_status_id': self.leave_type_day.id,
            'request_date_from': weekdays[0],
            'request_date_to': weekdays[1],
        })
        if leave.state != 'validate':
            leave.sudo().action_approve()

        training = self.employee.probation_id
        self.assertEqual(training.state, 'extended')
        self.assertGreater(training.end_date, old_end)
        self.assertIn(leave.id, training.leave_ids.ids)

    def test_half_day_leave_increments_counter_and_resets(self):
        training = self.employee.probation_id
        old_end = training.end_date
        self.employee.half_leave_ids = [(5, 0, 0)]
        weekdays = self._get_next_weekdays(date.today(), 2)
        leave1 = self.env['hr.leave'].create({
            'employee_id': self.employee.id,
            'holiday_status_id': self.leave_type_half.id,
            'request_date_from': weekdays[0],
            'request_date_to': weekdays[0],
        })
        if leave1.state != 'validate':
            leave1.sudo().action_approve()
        self.assertIn(leave1.id, self.employee.half_leave_ids.ids)

        leave2 = self.env['hr.leave'].create({
            'employee_id': self.employee.id,
            'holiday_status_id': self.leave_type_half.id,
            'request_date_from': weekdays[1],
            'request_date_to': weekdays[1],
        })
        if leave2.state != 'validate':
            leave2.sudo().action_approve()
        self.assertFalse(self.employee.half_leave_ids)
        self.assertGreater(training.end_date, old_end)


@tagged('post_install', '-at_install')
class TestHrGratuity(TestGratuityCommon):

    def test_sequence_on_create(self):
        gratuity = self.env['hr.gratuity'].create({'employee_id': self.employee.id})
        self.assertNotEqual(gratuity.name, 'New')
        self.assertTrue(gratuity.name.startswith('GRT'))

    def test_onchange_no_start_date_raises(self):
        employee = self.env['hr.employee'].create({'name': 'No Start Date Employee'})
        gratuity = self.env['hr.gratuity'].new({'employee_id': employee.id})
        with self.assertRaises(UserError):
            gratuity._onchange_employee_id()

    def test_onchange_not_running_raises(self):
        employee = self.env['hr.employee'].create({
            'name': 'Draft Employee',
            'contract_state': 'draft',
        })
        employee.write({'date_start': date.today() - timedelta(days=365)})
        gratuity = self.env['hr.gratuity'].new({'employee_id': employee.id})
        with self.assertRaises(UserError):
            gratuity._onchange_employee_id()

    def test_onchange_under_one_year_not_eligible(self):
        employee = self.env['hr.employee'].create({
            'name': 'New Joiner',
            'contract_state': 'open',
            'wage_type': 'monthly',
            'wage': 2000,
        })
        employee.write({'date_start': date.today() - timedelta(days=100)})
        gratuity = self.env['hr.gratuity'].new({'employee_id': employee.id})
        with self.assertRaises(UserError):
            gratuity._onchange_employee_id()

    def test_onchange_computation_monthly(self):
        gratuity = self.env['hr.gratuity'].new({'employee_id': self.employee.id})
        gratuity._onchange_employee_id()
        self.assertEqual(gratuity.wage_type, 'monthly')
        self.assertEqual(gratuity.employee_contract_type, 'unlimited')
        self.assertTrue(gratuity.employee_gratuity_duration_id)
        self.assertGreater(gratuity.employee_gratuity_amount, 0)

    def test_state_transitions(self):
        gratuity = self.env['hr.gratuity'].create({'employee_id': self.employee.id})
        gratuity.action_submit_request()
        self.assertEqual(gratuity.state, 'submit')
        gratuity.action_cancel_request()
        self.assertEqual(gratuity.state, 'cancel')
        gratuity.action_set_to_draft()
        self.assertEqual(gratuity.state, 'draft')

    def test_action_approve_request_creates_posted_move(self):
        gratuity = self.env['hr.gratuity'].create({'employee_id': self.employee.id})
        gratuity._onchange_employee_id()
        gratuity.action_submit_request()

        gratuity.action_approve_request()

        self.assertEqual(gratuity.state, 'approve')
        move = self.env['account.move'].search([('ref', '=', gratuity.name)], limit=1)
        self.assertTrue(move)
        self.assertEqual(move.state, 'posted')
        self.assertEqual(len(move.line_ids), 2)
        self.assertAlmostEqual(
            sum(move.line_ids.mapped('debit')),
            sum(move.line_ids.mapped('credit')),
        )
