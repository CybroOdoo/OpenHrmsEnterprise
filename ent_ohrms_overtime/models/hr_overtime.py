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
import pandas as pd
from dateutil import relativedelta
from odoo import api, fields, models, _
from odoo.addons.resource.models.utils import HOURS_PER_DAY
from odoo.exceptions import UserError, ValidationError


class HrOvertime(models.Model):
    """Model holding overtime data"""
    _name = 'hr.overtime'
    _description = "HR Overtime"
    _inherit = ['mail.thread']

    def _domain_employee(self):
        """Returns employee domain"""
        employee = self.env['hr.employee'].search(
            [('user_id', '=', self.env.user.id)], limit=1)
        domain = [('id', '=', employee.id)]
        if self.env.user.has_group('hr.group_hr_user'):
            domain = []
        return domain

    name = fields.Char(string='Name', help='Name of the record', readonly=True)
    employee_id = fields.Many2one('hr.employee', string='Employee',
                                  help='Employee corresponding to the overtime',
                                  domain=_domain_employee,
                                  default=lambda self: self.env.user.employee_id.id,
                                  required=True)
    department_id = fields.Many2one('hr.department', string="Department",
                                    help='Department of employee',
                                    related="employee_id.department_id")
    job_id = fields.Many2one('hr.job', string="Job",
                             help='Job of employee',
                             related="employee_id.job_id")
    manager_id = fields.Many2one('res.users', string="Manager",
                                 related="employee_id.parent_id.user_id",
                                 help='Manager of employee',
                                 store=True)
    current_user_id = fields.Many2one('res.users', string="Current User",
                                      related='employee_id.user_id',
                                      help='User corresponding to the employee',
                                      store=True)
    is_current_user = fields.Boolean(
        string='Is Current User',
        compute='_compute_is_current_user',
        help='True if current user is the requested employee')
    company_id = fields.Many2one('res.company', string='Company',
                                 related='employee_id.company_id',
                                 store=True, readonly=True)
    project_id = fields.Many2one('project.project', string="Project",
                                 help='Choose the project')
    project_manager_id = fields.Many2one('res.users', string="Project Manager",
                                         compute='_compute_project_manager_id',
                                         store=True, readonly=False,
                                         help='Manager of project')
    version_id = fields.Many2one('hr.version', string="Version",
                                 compute='_compute_version_id',
                                 store=True, readonly=False,
                                 compute_sudo=True,
                                 help='Version/Record of employee')
    date_from = fields.Datetime(string='From', help='Overtime starting time')
    date_to = fields.Datetime(string='To', help='Overtime ending time')
    days_no = fields.Float(string='No. of Days', compute='_compute_days_no',
                           help='Number of days', store=True)
    days_no_tmp = fields.Float(string='Hours', compute="_compute_days_no_tmp",
                               help='Total hours', store=True)
    desc = fields.Text(string='Description',
                       help='Description regarding the overtime')
    state = fields.Selection([('draft', 'Draft'),
                              ('f_approve', 'Waiting'),
                              ('approved', 'Approved'),
                              ('refused', 'Refused')], string="State",
                             help='State of the record',
                             default="draft")
    cancel_reason = fields.Text(string='Refuse Reason',
                                help='Reason for cancellation')
    leave_id = fields.Many2one('hr.leave.allocation',
                               string="Leave ID",
                               help='Leave allocation for overtime')
    attchd_copy = fields.Binary(string='Attach A File',
                                help='Attach the file here')
    attchd_copy_name = fields.Char(string='File Name', help='Name of the file')
    type = fields.Selection([('cash', 'Cash'), ('leave', 'Leave')],
                            default="leave",
                            required=True, string="Type",
                            help='Choose how to redeem the overtime')
    overtime_type_id = fields.Many2one('overtime.type',
                                       domain="[('type','=',type),"
                                              "('duration_type','=', "
                                              "duration_type)]",
                                       string='Overtime Type',
                                       help='Type of overtime')
    public_holiday = fields.Char(string='Public Holiday',
                                 help='Public holiday details', readonly=True)
    attendance_ids = fields.Many2many('hr.attendance', string='Attendance',
                                      help='Attendance details')
    work_schedule_ids = fields.One2many(
        related='employee_id.resource_calendar_id.attendance_ids',
        string='Work Schedule', help='Work schedule corresponding to the overtime')
    global_leave_ids = fields.One2many(
        related='employee_id.resource_calendar_id.global_leave_ids',
        string='Global Leaves', help='Global leave details corresponding to the overtime')
    duration_type = fields.Selection([('hours', 'Hour'),
                                      ('days', 'Days')], string="Duration Type",
                                     default="hours",
                                     required=True,
                                     help='Type of Duration')
    cash_hrs_amount = fields.Float(string='Overtime Hours Amount',
                                   help='Amount for overtime hours', readonly=True)
    cash_day_amount = fields.Float(string='Overtime Days Amount',
                                   help='Amount for overtime days', readonly=True)
    payslip_paid = fields.Boolean('Paid in Payslip',
                                  help='True if paid in payslip', readonly=True)

    @api.depends_context('uid')
    @api.depends('employee_id.user_id')
    def _compute_is_current_user(self):
        """Compute whether the current logged-in user is the employee on the request."""
        for rec in self:
            rec.is_current_user = bool(
                rec.employee_id.user_id and rec.employee_id.user_id == self.env.user
            )

    @api.depends('employee_id', 'date_from')
    def _compute_version_id(self):
        """Compute the employee version based on the employee and allocation start date."""
        for rec in self:
            employee = rec.employee_id.sudo()
            if employee and rec.date_from:
                rec.version_id = employee._get_version(rec.date_from.date())
            elif employee:
                rec.version_id = self.env['hr.version'].sudo().search([
                    ('employee_id', '=', employee.id)
                ], limit=1)
            else:
                rec.version_id = False

    @api.depends('project_id.user_id')
    def _compute_project_manager_id(self):
        """Compute project manager based on project selection."""
        for sheet in self:
            sheet.project_manager_id = sheet.project_id.user_id if sheet.project_id else False

    @api.depends('days_no_tmp')
    def _compute_days_no(self):
        """Method for computing days_no"""
        for rec in self:
            rec.days_no = rec.days_no_tmp

    @api.depends('date_from', 'date_to', 'duration_type')
    def _compute_days_no_tmp(self):
        """Method to compute days_no_tmp"""
        for sheet in self:
            if sheet.date_from and sheet.date_to:
                if sheet.date_from > sheet.date_to:
                    raise ValidationError(
                        _('Start Date must be less than End Date'))
                start_dt = fields.Datetime.from_string(sheet.date_from)
                finish_dt = fields.Datetime.from_string(sheet.date_to)
                s = finish_dt - start_dt
                difference = relativedelta.relativedelta(finish_dt, start_dt)
                hours = difference.hours
                minutes = difference.minutes
                days_in_mins = s.days * 24 * 60
                hours_in_mins = hours * 60
                days_no = ((days_in_mins + hours_in_mins + minutes) / (24 * 60))
                diff = sheet.date_to - sheet.date_from
                days, seconds = diff.days, diff.seconds
                hours_total = days * 24 + seconds // 3600
                sheet.days_no_tmp = hours_total if sheet.duration_type == 'hours' else days_no
            else:
                sheet.days_no_tmp = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        """Sequence generation and security validation"""
        is_officer = self.env.user.has_group('hr.group_hr_user') or self.env.is_superuser()
        is_manager = self.env.user.has_group('hr.group_hr_manager') or self.env.is_superuser()
        for vals in vals_list:
            if not is_officer:
                if vals.get('state') and vals.get('state') != 'draft':
                    raise UserError(_("You cannot create an overtime request in this state."))
                protected_fields = {'cash_hrs_amount', 'cash_day_amount', 'payslip_paid'}
                if any(vals.get(field) for field in protected_fields):
                    raise UserError(_("You are not authorized to set protected fields during creation."))
            if vals.get('payslip_paid') and not is_manager:
                raise UserError(_("Only HR Managers can set the 'Paid in Payslip' field."))
            if not vals.get('name') or vals.get('name') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('hr.overtime') or '/'
        return super().create(vals_list)

    def write(self, vals):
        """Security validation on write to prevent unauthorized updates via RPC"""
        is_officer = self.env.user.has_group('hr.group_hr_user') or self.env.is_superuser()
        if not is_officer:
            if any(rec.state != 'draft' for rec in self):
                raise UserError(_("You cannot modify an overtime request that is not in draft state."))
            protected_fields = {'state', 'cash_hrs_amount', 'cash_day_amount', 'payslip_paid'}
            if any(field in vals for field in protected_fields):
                raise UserError(_("You are not authorized to modify protected fields directly."))
        if 'payslip_paid' in vals and not (self.env.user.has_group('hr.group_hr_manager') or self.env.is_superuser()):
            raise UserError(_("Only HR Managers can modify the 'Paid in Payslip' field."))
        return super().write(vals)

    def unlink(self):
        """Method for unlinking"""
        for overtime in self:
            if overtime.state != 'draft':
                raise UserError(
                    _('You cannot delete an overtime request which is not in draft state.'))
            if not (self.env.user.has_group('hr.group_hr_user') or self.env.is_superuser()):
                if overtime.employee_id.user_id != self.env.user:
                    raise UserError(_("You can only delete your own overtime requests."))
        return super().unlink()

    @api.constrains('date_from', 'date_to')
    def _check_date(self):
        """Method for checking the dates"""
        for req in self:
            domain = [
                ('date_from', '<=', req.date_to),
                ('date_to', '>=', req.date_from),
                ('employee_id', '=', req.employee_id.id),
                ('id', '!=', req.id),
                ('state', 'not in', ['refused']),
            ]
            holidays = self.search_count(domain)
            if holidays:
                raise ValidationError(_(
                    'You can not have 2 Overtime requests that '
                    'overlap on same day!'))

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        """Method for updating the sheet while changing the employee"""
        for sheet in self:
            if sheet.employee_id:
                sheet.department_id = sheet.employee_id.department_id.id
                sheet.job_id = sheet.employee_id.job_id.id
                sheet.manager_id = sheet.sudo().employee_id.parent_id.user_id.id

    @api.onchange('overtime_type_id', 'days_no_tmp', 'duration_type', 'version_id', 'type', 'date_from', 'date_to')
    def _onchange_overtime_type_id(self):
        """Method executing while updating the overtime type"""
        self.cash_hrs_amount = 0.0
        self.cash_day_amount = 0.0
        if not self.overtime_type_id or not self.version_id or self.type != 'cash':
            return

        rate = 1.0
        if self.overtime_type_id.rule_line_ids:
            for recd in self.overtime_type_id.rule_line_ids:
                if recd.from_hrs < self.days_no_tmp <= recd.to_hrs:
                    rate = recd.hrs_amount
                    break

        if self.duration_type == 'hours':
            if self.version_id.over_hour:
                self.cash_hrs_amount = self.days_no_tmp * self.version_id.over_hour * rate
            else:
                raise UserError(
                    _("Hour Overtime Needs Hour Wage in Employee Contract/Version."))
        elif self.duration_type == 'days':
            if self.version_id.over_day:
                self.cash_day_amount = self.days_no_tmp * self.version_id.over_day * rate
            else:
                raise UserError(
                    _("Day Overtime Needs Day Wage in Employee Contract/Version."))

    @api.onchange('date_from', 'date_to', 'employee_id')
    def _onchange_date_from(self):
        """Method executing on changing the dates and employee"""
        holiday = False
        if self.version_id and self.date_from and self.date_to:
            for leaves in self.version_id.resource_calendar_id.global_leave_ids:
                leave_dates = pd.date_range(leaves.date_from,
                                            leaves.date_to).date
                overtime_dates = pd.date_range(self.date_from,
                                               self.date_to).date
                for over_time in overtime_dates:
                    for leave_date in leave_dates:
                        if leave_date == over_time:
                            holiday = True
                            break
                    if holiday:
                        break
            if holiday:
                self.public_holiday = _('You have Public Holidays in your Overtime request.')
            else:
                self.public_holiday = False
            hr_attendance = self.env['hr.attendance'].search(
                [('check_in', '>=', self.date_from),
                 ('check_in', '<=', self.date_to),
                 ('employee_id', '=', self.employee_id.id)])
            self.attendance_ids = [(6, 0, hr_attendance.ids)]

    def action_submit(self):
        """Method for submitting the request"""
        self.ensure_one()
        return self.sudo().write({
            'state': 'f_approve'
        })

    def action_approve(self):
        """Method for approving the request"""
        self.ensure_one()
        if not self.env.user.has_group(
                'hr_holidays.group_hr_holidays_user') and not self.env.user.has_group(
                'hr.group_hr_user'):
            raise UserError(_("You are not authorized to approve this overtime request."))
        if self.employee_id.user_id == self.env.user and not self.env.is_superuser():
            raise UserError(_("You cannot approve your own overtime request."))

        if self.overtime_type_id.type == 'leave':
            if not self.overtime_type_id.leave_type_id:
                raise UserError(_("Please configure a Leave Type on the selected Overtime Type."))
            if self.duration_type == 'days':
                holiday_vals = {
                    'name': 'Overtime',
                    'holiday_status_id': self.overtime_type_id.leave_type_id.id,
                    'number_of_days': self.days_no_tmp,
                    'notes': self.desc,
                    'employee_id': self.employee_id.id,
                }
            else:
                day_hour = self.days_no_tmp / HOURS_PER_DAY
                holiday_vals = {
                    'name': 'Overtime',
                    'holiday_status_id': self.overtime_type_id.leave_type_id.id,
                    'number_of_days': day_hour,
                    'notes': self.desc,
                    'employee_id': self.employee_id.id,
                }
            holiday = self.env['hr.leave.allocation'].with_context(bypass_overtime_check=True).sudo().create(
                holiday_vals)
            holiday.with_context(bypass_overtime_check=True).sudo().action_approve()
            self.leave_id = holiday.id
        return self.sudo().write({
            'state': 'approved',
        })

    def action_reject(self):
        """Method for rejecting the request"""
        self.ensure_one()
        if not self.env.user.has_group(
                'hr_holidays.group_hr_holidays_user') and not self.env.user.has_group(
                'hr.group_hr_user'):
            raise UserError(_("You are not authorized to refuse this overtime request."))
        if self.employee_id.user_id == self.env.user and not self.env.is_superuser():
            raise UserError(_("You cannot refuse your own overtime request."))
        return self.sudo().write({
            'state': 'refused',
        })


class HrLeaveAllocation(models.Model):
    """Extend leave allocations to handle overtime deduction settings."""
    _inherit = 'hr.leave.allocation'

    @api.depends('holiday_status_id')
    def _compute_overtime_deductible(self):
        """Compute overtime deductibility and disable it when bypassing the check."""
        super()._compute_overtime_deductible()
        if self.env.context.get('bypass_overtime_check'):
            for allocation in self:
                allocation.overtime_deductible = False
