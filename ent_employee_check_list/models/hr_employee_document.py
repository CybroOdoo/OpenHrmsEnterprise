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
from odoo import Command, api, fields, models

CHECKLIST_FIELD_BY_TYPE = {
    'entry': 'entry_checklist_ids',
    'exit': 'exit_checklist_ids',
}


class HrEmployeeDocument(models.Model):
    _inherit = 'hr.employee.document'

    checklist_document_id = fields.Many2one(
        'employee.checklist',
        help="Choose the document in the checklist here. The checklist "
             "box is then ticked automatically.")

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for document in records:
            checklist = document.checklist_document_id
            field_name = CHECKLIST_FIELD_BY_TYPE.get(checklist.document_type)
            if field_name and document.employee_ref_id:
                document.employee_ref_id.write(
                    {field_name: [Command.link(checklist.id)]})
        return records

    def unlink(self):
        """Untick the linked checklist only when no other document of the
        same employee still uses it."""
        for document in self:
            checklist = document.checklist_document_id
            employee = document.employee_ref_id
            field_name = CHECKLIST_FIELD_BY_TYPE.get(checklist.document_type)
            if not (field_name and employee):
                continue
            still_used = self.search_count([
                ('id', 'not in', self.ids),
                ('employee_ref_id', '=', employee.id),
                ('checklist_document_id', '=', checklist.id),
            ])
            if not still_used:
                employee.write({field_name: [Command.unlink(checklist.id)]})
        return super().unlink()
