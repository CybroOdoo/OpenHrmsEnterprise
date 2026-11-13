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
from odoo import api, fields, models
from odoo.exceptions import UserError


class HREmployee(models.Model):
    """Inherited hr_employee to add gratuity and probation related fields
    and methods. In Odoo 19, hr.contract is removed so all contract-related
    logic is handled directly on hr.employee."""
    _inherit = 'hr.employee'

    # ── Fields migrated from hr.contract ────────────────────────────────────
    training_info = fields.Text(
        string='Probationary Info',
        help="Probationary or training notes for the employee")
    is_approve = fields.Boolean(
        help="Indicates whether the probation period has been approved")
    contract_state = fields.Selection(
        selection=[
            ('draft', 'New'),
            ('probation', 'Probation'),
            ('open', 'Running'),
            ('close', 'Expired'),
            ('cancel', 'Cancelled'),
        ],
        string='Contract Status',
        default='draft',
        help="Employment / contract status of the employee")
    probation_id = fields.Many2one(
        'hr.training',
        help="Probation/training record linked to this employee")
    half_leave_ids = fields.Many2many(
        'hr.leave',
        help="Half-day time-off records during probation")
    training_amount = fields.Float(
        string='Training Amount',
        help="Amount paid to the employee during training/probation")

    # ── Onchange ────────────────────────────────────────────────────────────

    @api.onchange('trial_date_end')
    def _onchange_trial_date_end(self):
        """Set contract_state to 'probation' when a trial end date is defined."""
        if self.trial_date_end:
            self.contract_state = 'probation'

    # ── Actions ─────────────────────────────────────────────────────────────

    def action_approve(self):
        """Approve the employee's probation period and move state to Running."""
        self.write({'is_approve': True})
        if self.contract_state == 'probation':
            self.write({'contract_state': 'open', 'is_approve': False})

    # ── ORM overrides ────────────────────────────────────────────────────────

    @api.model_create_multi
    def create(self, vals_list):
        """Create an hr.training (probation) record automatically when the
        employee is created with a trial end date in probation state."""
        employees = super().create(vals_list)
        for res in employees:
            if res.trial_date_end and res.contract_state == 'probation':
                dtl = self.env['hr.training'].create({
                    'employee_id': res.id,
                    'start_date': res.date_start,
                    'end_date': res.trial_date_end,
                })
                res.probation_id = dtl.id
        return employees

    def write(self, vals):
        """Enforce approval rules when changing contract_state and
        auto-create an hr.training record if one does not yet exist."""
        for employee in self:
            if employee.contract_state == 'probation':
                new_state = vals.get('contract_state')
                if new_state == 'open' and not employee.is_approve:
                    raise UserError(
                        self.env._("You cannot change the status of a non-approved "
                                   "employee record."))
                if new_state in ('cancel', 'close', 'draft'):
                    raise UserError(
                        self.env._("You cannot change the status of a non-approved "
                                   "employee record."))
        result = super().write(vals)
        for employee in self:
            training_dtl = self.env['hr.training'].search(
                [('employee_id', '=', employee.id)], limit=1)
            if not training_dtl and employee.trial_date_end \
                    and employee.contract_state == 'probation':
                self.env['hr.training'].create({
                    'employee_id': employee.id,
                    'start_date': employee.date_start,
                    'end_date': employee.trial_date_end,
                })
        return result
