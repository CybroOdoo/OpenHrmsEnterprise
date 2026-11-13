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


class HrGratuityAccountingConfiguration(models.Model):
    """Model to record different gratuity configuration"""
    _name = 'hr.gratuity.accounting.configuration'
    _description = "Gratuity Accounting Configuration"

    name = fields.Char(help='Name of the gratuity accounting configuration')
    active = fields.Boolean(default=True, help='Whether the configuration is active')
    gratuity_start_date = fields.Date(string='Start Date',
                                      help="Starting date of the gratuity")
    gratuity_end_date = fields.Date(string='End Date',
                                    help="Ending date of the gratuity")
    gratuity_credit_account_id = fields.Many2one('account.account',
                                                 string="Gratuity Credit Account",
                                                 help="Credit account for the"
                                                      " gratuity")
    gratuity_debit_account_id = fields.Many2one('account.account',
                                                string="Gratuity Debit Account",
                                                help="Debit account for the "
                                                     "gratuity")
    gratuity_journal_id = fields.Many2one('account.journal',
                                          help="Journal for the gratuity")
    config_contract_type = fields.Selection(
        [('limited', 'Limited'),
         ('unlimited', 'Unlimited')], default="limited", required=True,
        string='Contract Type')
    gratuity_configuration_table_ids = fields.One2many(
        'gratuity.configuration',
        'gratuity_accounting_configuration_id',
        string="Gratuity Configuration Table",
        help="Gratuity configuration table")

    _name_uniq = models.Constraint(
        'unique (name)',
        'Gratuity configuration name should be unique!'
    )

    @api.onchange('gratuity_start_date', 'gratuity_end_date')
    def _onchange_date(self):
        """Display warning in UI if dates are invalid."""
        if self.gratuity_start_date and self.gratuity_end_date:
            if not self.gratuity_start_date < self.gratuity_end_date:
                return {
                    'warning': {
                        'title': self.env._("Invalid Date"),
                        'message': self.env._("Start date must be earlier than end date!"),
                    }
                }

    @api.constrains('gratuity_start_date', 'gratuity_end_date')
    def _check_gratuity_dates(self):
        """Validate date range upon record creation or modification."""
        for rec in self:
            if rec.gratuity_start_date and rec.gratuity_end_date:
                if not rec.gratuity_start_date < rec.gratuity_end_date:
                    raise ValidationError(self.env._("Invalid date configuration!"))
