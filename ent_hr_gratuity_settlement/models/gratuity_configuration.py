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
from odoo.exceptions import ValidationError


class GratuityConfiguration(models.Model):
    """ Model for gratuity duration configuration details """
    _name = 'gratuity.configuration'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Gratuity Configuration"

    gratuity_accounting_configuration_id = fields.Many2one(
        'hr.gratuity.accounting.configuration', string="Gratuity",
        help="Linked gratuity accounting configuration")
    name = fields.Char(required=True, help="Name of the gratuity configuration rule")
    active = fields.Boolean(default=True, help="Activate or deactivate the record")
    from_year = fields.Float(string="From Year", help="Starting year/period")
    to_year = fields.Float(string="To Year", help="Ending year/period")
    yr_from_flag = fields.Boolean(compute="_compute_yr_field_required",
                                  store=True, string="From Date Ensure",
                                  help="Indicates if the From Year field is required")
    yr_to_flag = fields.Boolean(compute="_compute_yr_field_required",
                                store=True, string="End Date Ensure",
                                help="Indicates if the To Year field is required")
    company_id = fields.Many2one('res.company',
                                 required=True, help="Company",
                                 index=True,
                                 default=lambda self: self.env.company)
    employee_daily_wage_days = fields.Integer(
        default=30,
        string="Daily Wage Days",
        help="Number of days used to compute daily wage")
    employee_working_days = fields.Integer(string='Working Days', default=21,
                                           help='Number of working days per '
                                                'month')
    percentage = fields.Float(default=1,
                              help="Gratuity payment percentage")

    @api.onchange('from_year', 'to_year')
    def _onchange_year(self):
        """Display warning in UI if year range is invalid."""
        if self.from_year and self.to_year:
            if not self.from_year < self.to_year:
                return {
                    'warning': {
                        'title': self.env._("Invalid Year"),
                        'message': self.env._("From Year must be less than To Year!"),
                    }
                }

    @api.constrains('from_year', 'to_year')
    def _check_years(self):
        """Validate year range upon record creation or modification."""
        for rec in self:
            if rec.from_year and rec.to_year:
                if not rec.from_year < rec.to_year:
                    raise ValidationError(self.env._("Invalid year configuration!"))

    @api.depends('from_year', 'to_year')
    def _compute_yr_field_required(self):
        """ Compute year from and to required """
        for rec in self:
            rec.yr_from_flag = True if not rec.to_year else False
            rec.yr_to_flag = True if not rec.from_year else False
