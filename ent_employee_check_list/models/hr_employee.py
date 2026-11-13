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


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    entry_checklist_ids = fields.Many2many(
        'employee.checklist', 'hr_employee_entry_checklist_rel',
        'employee_id', 'checklist_id',
        string='Entry Process',
        domain=[('document_type', '=', 'entry')],
        help="Entry checklists completed by the employee")
    exit_checklist_ids = fields.Many2many(
        'employee.checklist', 'hr_employee_exit_checklist_rel',
        'employee_id', 'checklist_id',
        string='Exit Process',
        domain=[('document_type', '=', 'exit')],
        help="Exit checklists completed by the employee")
    entry_progress = fields.Float(
        compute='_compute_entry_progress', store=True,
        help="Percentage of the entry checklists completed")
    exit_progress = fields.Float(
        compute='_compute_exit_progress', store=True,
        help="Percentage of the exit checklists completed")

    @api.depends('entry_checklist_ids')
    def _compute_entry_progress(self):
        """Compute the entry progress of the employee."""
        total = self.env['employee.checklist'].search_count(
            [('document_type', '=', 'entry')])
        for employee in self:
            employee.entry_progress = (
                len(employee.entry_checklist_ids) * 100 / total
                if total else 0.0)

    @api.depends('exit_checklist_ids')
    def _compute_exit_progress(self):
        """Compute the exit progress of the employee."""
        total = self.env['employee.checklist'].search_count(
            [('document_type', '=', 'exit')])
        for employee in self:
            employee.exit_progress = (
                len(employee.exit_checklist_ids) * 100 / total
                if total else 0.0)
