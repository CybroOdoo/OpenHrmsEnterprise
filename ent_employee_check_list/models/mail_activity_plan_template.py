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


class MailActivityPlanTemplate(models.Model):
    _inherit = 'mail.activity.plan.template'

    entry_checklist_plan_ids = fields.Many2many(
        'employee.checklist', 'plan_template_entry_checklist_rel',
        'template_id', 'checklist_id',
        string='Entry Process',
        domain=[('document_type', '=', 'entry')])
    exit_checklist_plan_ids = fields.Many2many(
        'employee.checklist', 'plan_template_exit_checklist_rel',
        'template_id', 'checklist_id',
        string='Exit Process',
        domain=[('document_type', '=', 'exit')])

    @api.ondelete(at_uninstall=False)
    def _unlink_except_checklist_activity_type(self):
        """Prevent the deletion of the checklist activity templates."""
        protected_ids = {
            self.env['ir.model.data']._xmlid_to_res_id(
                xmlid, raise_if_not_found=False)
            for xmlid in (
                'ent_employee_check_list.checklist_activity_type',
                'ent_employee_check_list.checklist_activity_type1')}
        if protected_ids & set(self.ids):
            raise UserError(self.env._(
                "The checklist activity templates cannot be deleted."))
