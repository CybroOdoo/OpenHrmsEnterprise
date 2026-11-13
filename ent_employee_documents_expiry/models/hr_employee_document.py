# -*- coding: utf-8 -*-
################################################################################
#
#    A part of OpenHRMS Project <https://www.openhrms.com>
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Cybrosys Techno Solutions (odoo@cybrosys.com)
#
#    This program is under the terms of the Odoo Proprietary License v1.0
#    (OPL-1)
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
from datetime import timedelta
from markupsafe import Markup, escape
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrEmployeeDocuments(models.Model):
    """Set reminder of employee document expiry"""
    _name = 'hr.employee.document'
    _description = 'HR Employee Documents'

    name = fields.Char(string='Document Number', required=True, copy=False,
                       help='You can give your Document number.')
    description = fields.Text(copy=False,
                              help="Description about the document")
    expiry_date = fields.Date(copy=False,
                              help="Date of expiry of documents")
    employee_ref_id = fields.Many2one(comodel_name='hr.employee',
                                      copy=False)
    doc_attachment_ids = fields.Many2many(
        comodel_name='ir.attachment',
        relation='hr_employee_document_ir_attachment_rel',
        column1='doc_id', column2='attach_id3', string="Attachment",
        help='You can attach the copy of your document.', copy=False)
    issue_date = fields.Date(default=fields.Date.today,
                             help="Date of issue of employee documents",
                             copy=False)
    document_type_id = fields.Many2one(
        comodel_name='document.type',
        help="Document type of employee")
    before_days = fields.Integer(string="Days",
                                 help="How many number of days before to get "
                                      "the notification email")
    notification_type = fields.Selection([
        ('single', 'Notification on expiry date'),
        ('multi', 'Notification a few days before expiry'),
        ('everyday', 'Everyday till expiry date'),
        ('everyday_after', 'Notification on and after expiry')
    ], help="Notification on expiry date: you will get a notification only "
            "on the expiry date.\n"
            "Notification a few days before expiry: you will get a "
            "notification on the number of days set before the expiry date "
            "and on the expiry date.\n"
            "Everyday till expiry date: you will get a notification every "
            "day, starting from the number of days set before the expiry "
            "date until the expiry date.\n"
            "Notification on and after expiry: you will get a notification "
            "on the expiry date and every day after it, up to the number of "
            "days set.\n"
            "If you do not select any, you will get a notification 7 days "
            "before the document expires.")

    @api.constrains('expiry_date')
    def check_expr_date(self):
        """Do not allow an expiry date in the past."""
        for each in self:
            if each.expiry_date and each.expiry_date < fields.Date.today():
                raise ValidationError(
                    self.env._('Your document is expired.'))

    def _send_expiry_mail(self, subject, body):
        """Send a reminder mail to the employee of the document."""
        self.ensure_one()
        self.env['mail.mail'].create({
            'subject': subject,
            'author_id': self.env.user.partner_id.id,
            'body_html': body,
            'email_to': self.employee_ref_id.work_email,
        }).send()

    def mail_reminder(self):
        """Sending document expiry notification to employees."""
        date_now = fields.Date.today()
        for record in self.search([('expiry_date', '!=', False)]):
            employee = escape(record.employee_ref_id.name or '')
            document = escape(record.name)
            expiry = record.expiry_date
            expiring_subject = self.env._(
                'Document-%(document)s Expiry on %(date)s',
                document=record.name, date=expiry)
            expired_subject = self.env._(
                'Document-%(document)s Expired On %(date)s',
                document=record.name, date=expiry)
            expiring_body = Markup(self.env._(
                'Hello %(employee)s,<br/>Your document %(document)s is going '
                'to expire on %(date)s. Please renew it before the expiry '
                'date.', employee=employee, document=document, date=expiry))
            if record.notification_type == 'single':
                if date_now == expiry:
                    record._send_expiry_mail(expired_subject, Markup(
                        self.env._(
                            'Hello %(employee)s,<br/>Your document '
                            '%(document)s is expiring today. Please renew '
                            'it.', employee=employee, document=document)))
            elif record.notification_type == 'multi':
                exp_date = expiry - timedelta(days=record.before_days)
                if date_now in (exp_date, expiry):
                    record._send_expiry_mail(expiring_subject, expiring_body)
            elif record.notification_type == 'everyday':
                exp_date = expiry - timedelta(days=record.before_days)
                if exp_date <= date_now <= expiry:
                    record._send_expiry_mail(expiring_subject, expiring_body)
            elif record.notification_type == 'everyday_after':
                exp_date = expiry + timedelta(days=record.before_days)
                if expiry <= date_now <= exp_date:
                    record._send_expiry_mail(expired_subject, Markup(
                        self.env._(
                            'Hello %(employee)s,<br/>Your document '
                            '%(document)s expired on %(date)s. Please renew '
                            'it.', employee=employee, document=document,
                            date=expiry)))
            else:
                exp_date = expiry - timedelta(days=7)
                if date_now == exp_date:
                    record._send_expiry_mail(expiring_subject, expiring_body)
