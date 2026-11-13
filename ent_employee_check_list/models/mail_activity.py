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
from odoo import Command, fields, models


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    entry_checklist_plan_ids = fields.Many2many(
        'employee.checklist', 'mail_activity_entry_checklist_rel',
        'activity_id', 'checklist_id',
        string='Entry Process',
        domain=[('document_type', '=', 'entry')],
        help="Entry checklists of the activity")
    exit_checklist_plan_ids = fields.Many2many(
        'employee.checklist', 'mail_activity_exit_checklist_rel',
        'activity_id', 'checklist_id',
        string='Exit Process',
        domain=[('document_type', '=', 'exit')],
        help="Exit checklists of the activity")
    off_board_type_check = fields.Boolean(string="Off-boarding")

    def action_close_dialog(self):
        """Write the checklist values of the activity on the employee."""
        self.ensure_one()
        if self.res_model == 'hr.employee' and self.res_id:
            employee = self.env['hr.employee'].browse(self.res_id).exists()
            vals = {}
            if self.entry_checklist_plan_ids:
                vals['entry_checklist_ids'] = [
                    Command.set(self.entry_checklist_plan_ids.ids)]
            if self.exit_checklist_plan_ids:
                vals['exit_checklist_ids'] = [
                    Command.set(self.exit_checklist_plan_ids.ids)]
            if employee and vals:
                employee.write(vals)
        return super().action_close_dialog()
