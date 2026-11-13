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
from odoo import Command, fields, models


class HrPayrollStructure(models.Model):
    """Extend payroll structures with overtime calculation configuration."""
    _inherit = 'hr.payroll.structure'

    use_overtime = fields.Boolean(string="Use Overtime", default=True, help="Enable this to automatically compute overtime on payslips.")


class HrPayslip(models.Model):
    """Inherited to add fields and functions"""
    _inherit = 'hr.payslip'

    overtime_ids = fields.Many2many('hr.overtime',
                                    string='Overtime', help='Overtime corresponding to the payslip')
    use_overtime = fields.Boolean(related='struct_id.use_overtime', string="Use Overtime")

    def _compute_input_line_ids(self):
        """
        function used for writing overtime record in payslip
        input tree.

        """
        res = super()._compute_input_line_ids()
        overtime_input_type = self.env.ref('ent_ohrms_overtime.hr_payslip_input_type_overtime', raise_if_not_found=False)
        if not overtime_input_type:
            overtime_input_type = self.env['hr.payslip.input.type'].search([('code', '=', 'OT100')], limit=1)
        if not overtime_input_type:
            return res

        overtime_rule = self.env.ref('ent_ohrms_overtime.hr_salary_rule_overtime', raise_if_not_found=False)
        rule_name = overtime_rule.name if overtime_rule else 'Overtime'

        for slip in self:
            input_data = []
            overtime_id = self.env['hr.overtime'].search([('employee_id', '=', slip.employee_id.id),
                                                          ('version_id', '=', slip.version_id.id),
                                                          ('state', '=', 'approved'), ('payslip_paid', '=', False)])
            cash_amount = sum(overtime_id.mapped('cash_hrs_amount')) + sum(overtime_id.mapped('cash_day_amount'))
            old_input_rec = slip.input_line_ids.filtered(lambda r: r.input_type_id.id == overtime_input_type.id)
            if old_input_rec:
                for rec in old_input_rec:
                    slip.input_line_ids = [(2, rec.id, 0)]
            if overtime_id and slip.struct_id and (slip.use_overtime or overtime_input_type in slip.struct_id.input_line_type_ids):
                slip.overtime_ids = overtime_id
                input_data.append(Command.create({
                    'name': rule_name,
                    'amount': cash_amount,
                    'input_type_id': overtime_input_type.id
                }))
                slip.update({'input_line_ids': input_data})
        return res

    def action_payslip_done(self):
        """
        function used for marking paid overtime
        request.

        """
        cash_overtimes = self.overtime_ids.filtered(lambda r: r.type == 'cash')
        res = super().action_payslip_done()
        cash_overtimes.write({'payslip_paid': True})
        return res

    def _get_payslip_lines(self, *args, **kwargs):
        line_vals = super()._get_payslip_lines(*args, **kwargs)
        overtime_rule = self.env.ref('ent_ohrms_overtime.hr_salary_rule_overtime', raise_if_not_found=False)
        if not overtime_rule:
            overtime_rule = self.env['hr.salary.rule'].search([('code', '=', 'OT100')], limit=1)
        if not overtime_rule:
            return line_vals

        for slip in self:
            if not (slip.use_overtime or any(t.code == 'OT100' for t in slip.struct_id.input_line_type_ids)):
                continue
            if any(line.get('slip_id') == slip.id and line.get('code') == overtime_rule.code for line in line_vals):
                continue
            ot_input = slip.input_line_ids.filtered(lambda r: r.input_type_id.code == overtime_rule.code or r.code == overtime_rule.code)
            if not ot_input:
                continue
            amount = sum(ot_input.mapped('amount'))
            if not amount:
                continue
            tot_rule = slip._get_payslip_line_total(amount, 1.0, 100.0, overtime_rule) if hasattr(slip, '_get_payslip_line_total') else amount
            line_vals.append({
                'sequence': overtime_rule.sequence,
                'code': overtime_rule.code,
                'name': ot_input[0].name or overtime_rule.name,
                'salary_rule_id': overtime_rule.id,
                'version_id': slip.version_id.id if slip.version_id else False,
                'employee_id': slip.employee_id.id if slip.employee_id else False,
                'amount': amount,
                'quantity': 1.0,
                'rate': 100.0,
                'total': tot_rule,
                'slip_id': slip.id,
                'ytd': 0.0,
            })
        return line_vals


