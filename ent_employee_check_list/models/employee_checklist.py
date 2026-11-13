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


class EmployeeChecklist(models.Model):
    _name = 'employee.checklist'
    _description = "Employee Checklist"
    _order = 'sequence'

    name = fields.Char(copy=False, required=True,
                       help="Checklist name")
    document_type = fields.Selection([('entry', 'Entry Process'),
                                      ('exit', 'Exit Process'),
                                      ('other', 'Other')],
                                     string='Checklist Type',
                                     help='Type of checklist',
                                     required=True)
    sequence = fields.Integer(help="Sequence of the checklist")

    def _recompute_employee_progress(self):
        """Trigger the recomputation of the progress of every employee,
        because the progress depends on the number of checklist records."""
        employees = self.env['hr.employee'].with_context(
            active_test=False).search([])
        for field_name in ('entry_progress', 'exit_progress'):
            self.env.add_to_compute(employees._fields[field_name], employees)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._recompute_employee_progress()
        return records

    def write(self, vals):
        result = super().write(vals)
        if 'document_type' in vals:
            self._recompute_employee_progress()
        return result

    def unlink(self):
        result = super().unlink()
        self._recompute_employee_progress()
        return result
