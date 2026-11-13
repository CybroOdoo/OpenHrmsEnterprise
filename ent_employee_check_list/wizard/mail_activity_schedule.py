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
from odoo import Command, models


class MailActivitySchedule(models.TransientModel):
    _inherit = 'mail.activity.schedule'

    def action_schedule_plan(self):
        """Let the core code schedule the plan, then copy the checklists of
        each plan template to the activities it created."""
        if self.res_model != 'hr.employee':
            return super().action_schedule_plan()
        activity_domain = [
            ('res_model', '=', 'hr.employee'),
            ('res_id', 'in', self._get_applied_on_records().ids),
        ]
        existing_activities = self.env['mail.activity'].search(activity_domain)
        action = super().action_schedule_plan()
        new_activities = (
            self.env['mail.activity'].search(activity_domain)
            - existing_activities)
        offboarding_plan_id = self.env['ir.model.data']._xmlid_to_res_id(
            'hr.offboarding_plan', raise_if_not_found=False)
        new_activities.write(
            {'off_board_type_check': self.plan_id.id == offboarding_plan_id})
        for template in self.plan_id.template_ids:
            activities = new_activities.filtered(
                lambda act, tmpl=template:
                act.summary == tmpl.summary
                and act.activity_type_id == tmpl.activity_type_id)
            activities.write({
                'entry_checklist_plan_ids': [
                    Command.set(template.entry_checklist_plan_ids.ids)],
                'exit_checklist_plan_ids': [
                    Command.set(template.exit_checklist_plan_ids.ids)],
            })
        return action
