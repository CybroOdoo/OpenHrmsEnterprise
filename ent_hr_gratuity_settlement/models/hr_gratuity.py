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
from datetime import date
from odoo import api, fields, models
from odoo.exceptions import UserError


class HRGratuity(models.Model):
    """hr_gratuity records.
    In Odoo 19, hr.contract is removed. Joining date, wage, wage_type,
    date_end and contract_state are read directly from hr.employee."""
    _name = 'hr.gratuity'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Employee Gratuity"

    state = fields.Selection([
        ('draft', 'Draft'),
        ('submit', 'Submitted'),
        ('approve', 'Approved'),
        ('cancel', 'Cancelled')],
        default='draft', tracking=True, help="Record state")
    name = fields.Char(string='Reference', required=True, copy=False,
                       readonly=True,
                       default=lambda self: self.env._('New'), help="Name")
    employee_id = fields.Many2one('hr.employee',
                                  required=True, help="Employee")
    employee_contract_type = fields.Selection([
        ('limited', 'Limited'),
        ('unlimited', 'Unlimited')], string='Contract Type', readonly=True,
        store=True, help="Choose the contract type. "
                         "If the contract type is Limited, then during gratuity "
                         "settlement, if you have not specified the end date for "
                         "the contract, gratuity configuration of Limited type will "
                         "be taken. If the contract type is Unlimited, then "
                         "during gratuity settlement, if you have specified the "
                         "end date for the contract, gratuity configuration of "
                         "Unlimited type will be taken.")
    employee_joining_date = fields.Date(string='Joining Date', readonly=True,
                                        store=True,
                                        help="Employee joining date")
    wage_type = fields.Selection([('monthly', 'Monthly Fixed Wage'),
                                  ('hourly', 'Hourly Wage')],
                                 help="Select the wage type monthly or hourly")
    total_working_years = fields.Float(string='Total Years Worked',
                                       readonly=True, store=True,
                                       help="Total working years")
    employee_probation_years = fields.Float(string='Leaves Taken (Years)',
                                            readonly=True, store=True,
                                            help="Employee probation years")
    employee_gratuity_years = fields.Float(string='Gratuity Calculation Years',
                                           readonly=True, store=True,
                                           help="Employee gratuity years")
    employee_basic_salary = fields.Float(string='Basic Salary',
                                         readonly=True,
                                         help="Employee's basic salary.")
    employee_gratuity_duration_id = fields.Many2one('gratuity.configuration',
                                                    readonly=True,
                                                    string='Configuration Line',
                                                    help="Choose valid "
                                                         "gratuity configuration")
    employee_gratuity_configuration_id = fields.Many2one(
        'hr.gratuity.accounting.configuration',
        readonly=True,
        string='Gratuity Configuration',
        help="Choose valid gratuity accounting configuration")
    employee_gratuity_amount = fields.Float(
        string='Gratuity Payment', readonly=True, store=True,
        help="Gratuity amount for the employee.\n\n"
             "- If the wage type is **hourly**, the gratuity payment is calculated as:\n"
             " Employee Basic Salary * Employee Daily Wage Days * Gratuity Configuration Rule Percentage * Gratuity Calculation Years.\n\n"
             "- If the wage type is **monthly**, the gratuity payment is calculated as:\n"
             " Employee Basic Salary * (Working Days / Employee Daily Wage Days) * Gratuity Configuration Rule Percentage * Gratuity Calculation Years.")
    hr_gratuity_credit_account_id = fields.Many2one('account.account',
                                                    string="Gratuity Credit Account",
                                                    help="Gratuity credit account")
    hr_gratuity_debit_account_id = fields.Many2one('account.account',
                                                   string="Gratuity Debit Account",
                                                   help="Gratuity debit account")
    hr_gratuity_journal_id = fields.Many2one('account.journal',
                                             string="Gratuity Journal",
                                             help="Gratuity journal")
    company_id = fields.Many2one('res.company',  
                                 required=True,
                                 default=lambda self: self.env.company,
                                 help="Company")
    currency_id = fields.Many2one(related="company_id.currency_id",
                                    readonly=True,
                                  help="Currency")

    @api.model_create_multi
    def create(self, vals_list):
        """Assigning the sequence for the record."""
        for vals in vals_list:
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.gratuity')
        return super().create(vals_list)

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Calculate the gratuity pay based on the employee record and gratuity
        configurations. In Odoo 19, hr.contract is removed — all employment
        data (wage, wage_type, date_start, date_end, contract_state) now lives
        directly on hr.employee."""
        if not self.employee_id.id:
            return

        current_date = date.today()
        employee = self.employee_id

        # ── Joining date ─────────────────────────────────────────────────────
        if not employee.date_start:
            raise UserError(
                self.env._('No start date found for the selected employee!\n'
                  'Please set the employee start date before computing '
                  'gratuity settlement.'))
        self.employee_joining_date = joining_date = employee.date_start

        # ── Probation / training days ─────────────────────────────────────────
        probation_ids = self.env['hr.training'].search(
            [('employee_id', '=', employee.id)])
        employee_probation_days = sum(
            (p.end_date - p.start_date).days for p in probation_ids)

        # ── Running employment check ──────────────────────────────────────────
        # In Odoo 19, the employee record itself carries contract_state.
        if employee.contract_state != 'open':
            raise UserError(
                self.env._('Selected employee does not have a Running employment '
                  'status. Please set the Contract Status to "Running" on '
                  'the employee form before computing gratuity.'))

        self.wage_type = employee.wage_type
        if self.wage_type == 'hourly':
            self.employee_basic_salary = employee.hourly_wage
        else:
            self.employee_basic_salary = employee.wage

        # ── Working years calculation ─────────────────────────────────────────
        if employee.date_end:
            self.employee_contract_type = 'limited'
            employee_working_days = (employee.date_end - joining_date).days
            self.total_working_years = employee_working_days / 365
            self.employee_probation_years = employee_probation_days / 365
            employee_gratuity_years = (
                (employee_working_days - employee_probation_days) / 365)
            self.employee_gratuity_years = employee_gratuity_years
        else:
            self.employee_contract_type = 'unlimited'
            employee_working_days = (current_date - joining_date).days
            self.total_working_years = employee_working_days / 365
            self.employee_probation_years = employee_probation_days / 365
            employee_gratuity_years = (
                (employee_working_days - employee_probation_days) / 365)
            self.employee_gratuity_years = round(employee_gratuity_years, 2)

        # ── Gratuity accounting configuration ────────────────────────────────
        gratuity_duration_id = False
        hr_accounting_configuration_id = self.env[
            'hr.gratuity.accounting.configuration'].search(
            [('active', '=', True),
             ('config_contract_type', '=', self.employee_contract_type),
             '|', ('gratuity_end_date', '>=', current_date),
             ('gratuity_end_date', '=', False),
             '|', ('gratuity_start_date', '<=', current_date),
             ('gratuity_start_date', '=', False)])
        if len(hr_accounting_configuration_id) > 1:
            raise UserError(
                self.env._("There is a date conflict in the gratuity accounting "
                           "configuration. Please resolve the conflict and try again."))
        elif not hr_accounting_configuration_id:
            raise UserError(
                self.env._('No gratuity accounting configuration found. '
                           'Please set a valid start date and end date for the '
                           'gratuity configuration.'))

        self.employee_gratuity_configuration_id = (
            hr_accounting_configuration_id.id)
        conf_ids = (hr_accounting_configuration_id
                    .gratuity_configuration_table_ids.mapped('id'))
        hr_duration_config_ids = self.env['gratuity.configuration'].browse(
            conf_ids)

        for duration in hr_duration_config_ids:
            if (duration.from_year and duration.to_year and
                    duration.from_year <= self.total_working_years
                    <= duration.to_year):
                gratuity_duration_id = duration
                break
            elif (duration.from_year and not duration.to_year and
                  duration.from_year <= self.total_working_years):
                gratuity_duration_id = duration
                break
            elif (duration.to_year and not duration.from_year and
                  self.total_working_years <= duration.to_year):
                gratuity_duration_id = duration
                break

        if gratuity_duration_id:
            self.employee_gratuity_duration_id = gratuity_duration_id.id
        else:
            raise UserError(self.env._('No suitable gratuity durations found!'))

        if self.total_working_years < 1:
            raise UserError(
                self.env._('Selected employee is not eligible for gratuity settlement.'))

        self.hr_gratuity_journal_id = (
            hr_accounting_configuration_id.gratuity_journal_id.id)
        self.hr_gratuity_credit_account_id = (
            hr_accounting_configuration_id.gratuity_credit_account_id.id)
        self.hr_gratuity_debit_account_id = (
            hr_accounting_configuration_id.gratuity_debit_account_id.id)

        # ── Gratuity amount calculation ───────────────────────────────────────
        if self.employee_gratuity_duration_id and self.wage_type == 'hourly':
            if self.employee_gratuity_duration_id.employee_working_days != 0:
                hours_per_day = (
                    employee.resource_calendar_id.hours_per_day
                    if employee.resource_calendar_id
                    and employee.resource_calendar_id.hours_per_day
                    else 8)
                daily_wage = self.employee_basic_salary * hours_per_day
                working_days_salary = (
                    daily_wage
                    * self.employee_gratuity_duration_id.employee_working_days)
                gratuity_pay_per_year = (
                    working_days_salary
                    * self.employee_gratuity_duration_id.percentage)
                self.employee_gratuity_amount = round(
                    gratuity_pay_per_year * self.employee_gratuity_years, 2)
            else:
                raise UserError(
                    self.env._("Employee working days are not configured in the "
                               "gratuity configuration."))

        elif (self.employee_gratuity_duration_id
              and self.wage_type == 'monthly'):
            if self.employee_gratuity_duration_id.employee_daily_wage_days != 0:
                daily_wage = (
                    self.employee_basic_salary
                    / self.employee_gratuity_duration_id.employee_daily_wage_days)
                working_days_salary = (
                    daily_wage
                    * self.employee_gratuity_duration_id.employee_working_days)
                gratuity_pay_per_year = (
                    working_days_salary
                    * self.employee_gratuity_duration_id.percentage)
                self.employee_gratuity_amount = round(
                    gratuity_pay_per_year * self.employee_gratuity_years, 2)
            else:
                raise UserError(
                    self.env._("Employee wage days are not configured in the "
                               "gratuity configuration."))

    def action_submit_request(self):
        self.write({'state': 'submit'})

    def action_cancel_request(self):
        self.write({'state': 'cancel'})

    def action_set_to_draft(self):
        self.write({'state': 'draft'})

    def action_approve_request(self):
        for hr_gratuity_id in self:
            debit_vals = {
                'name': hr_gratuity_id.employee_id.name,
                'account_id': hr_gratuity_id.hr_gratuity_debit_account_id.id,
                'partner_id': (hr_gratuity_id.employee_id.work_contact_id.id
                               or False),
                'journal_id': hr_gratuity_id.hr_gratuity_journal_id.id,
                'date': date.today(),
                'debit': (hr_gratuity_id.employee_gratuity_amount > 0.0
                          and hr_gratuity_id.employee_gratuity_amount or 0.0),
                'credit': (hr_gratuity_id.employee_gratuity_amount < 0.0
                           and -hr_gratuity_id.employee_gratuity_amount or 0.0),
            }
            credit_vals = {
                'name': hr_gratuity_id.employee_id.name,
                'account_id': hr_gratuity_id.hr_gratuity_credit_account_id.id,
                'partner_id': (hr_gratuity_id.employee_id.work_contact_id.id
                               or False),
                'journal_id': hr_gratuity_id.hr_gratuity_journal_id.id,
                'date': date.today(),
                'debit': (hr_gratuity_id.employee_gratuity_amount < 0.0
                          and -hr_gratuity_id.employee_gratuity_amount or 0.0),
                'credit': (hr_gratuity_id.employee_gratuity_amount > 0.0
                           and hr_gratuity_id.employee_gratuity_amount or 0.0),
            }
            vals = {
                'name': (hr_gratuity_id.name + " - Gratuity for "
                         + hr_gratuity_id.employee_id.name),
                'narration': hr_gratuity_id.employee_id.name,
                'ref': hr_gratuity_id.name,
                'partner_id': (hr_gratuity_id.employee_id.work_contact_id.id
                               or False),
                'journal_id': hr_gratuity_id.hr_gratuity_journal_id.id,
                'date': date.today(),
                'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)],
            }
            move = hr_gratuity_id.env['account.move'].create(vals)
            move.action_post()
        self.write({'state': 'approve'})