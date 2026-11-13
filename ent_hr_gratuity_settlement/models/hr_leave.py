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
import datetime
from datetime import date
from odoo import models


class HRLeave(models.Model):
    """Inherited hr_leave to customize existing function.
    In Odoo 19, hr.contract is removed. All contract-related fields
    (contract_state, probation_id, half_leave_ids, trial_date_end) now live
    directly on hr.employee."""
    _inherit = 'hr.leave'

    def action_validate(self):
        """Deprecated alias kept for backwards compatibility."""
        return self._action_validate()

    def _action_validate(self, check_state=True):
        """Calculate leaves and update probation period upon leave days.
        References hr.employee directly instead of the removed hr.contract."""
        res = super()._action_validate(check_state=check_state)
        for holiday in self:
            employee = holiday.employee_id
            if not (employee and employee.contract_state == 'probation'
                    and employee.probation_id):
                continue

            training_dtl = employee.probation_id
            leave_type = (
                holiday.env.ref('hr_holidays.leave_type_unpaid', raise_if_not_found=False)
                or holiday.env.ref('hr_holidays.holiday_status_unpaid', raise_if_not_found=False)
                or holiday.env['hr.leave.type'].search([('unpaid', '=', True)], limit=1)
                or holiday.env['hr.leave.type'].search([('name', 'ilike', 'unpaid')], limit=1)
            )

            is_unpaid = (
                (leave_type and holiday.holiday_status_id.id == leave_type.id)
                or getattr(holiday.holiday_status_id, 'unpaid', False)
            )
            no_of_days = 0

            # ── Half-day leave handling ──────────────────────────────────────
            if holiday.request_unit_half:
                leave_info = list(employee.half_leave_ids.ids)
                if holiday.id not in leave_info:
                    leave_info.append(holiday.id)
                    employee.write({'half_leave_ids': [(6, 0, leave_info)]})
                if len(employee.half_leave_ids) == 2:
                    no_of_days = 1
                    employee.half_leave_ids = [(5, 0, 0)]  # clear the list

            # ── Full-day unpaid leave: extend probation period ───────────────
            if (is_unpaid
                    and employee.contract_state == 'probation'
                    and training_dtl
                    and not holiday.request_unit_half
                    and not holiday.request_unit_hours):
                from_date = date(holiday.request_date_from.year,
                                 holiday.request_date_from.month,
                                 holiday.request_date_from.day)
                to_date = date(holiday.request_date_to.year,
                               holiday.request_date_to.month,
                               holiday.request_date_to.day)
                if (from_date >= training_dtl.start_date
                        and to_date <= training_dtl.end_date):
                    updated_date = (training_dtl.end_date
                                    + datetime.timedelta(days=holiday.number_of_days))
                    leave_info = list(training_dtl.leave_ids.ids)
                    if holiday.id not in leave_info:
                        leave_info.append(holiday.id)
                    training_dtl.write({
                        'end_date': updated_date,
                        'state': 'extended',
                        'leave_ids': [(6, 0, leave_info)],
                    })
                    employee.write({'trial_date_end': updated_date})

            # ── Half-day unpaid leave: extend probation period ───────────────
            elif (is_unpaid
                  and employee.contract_state == 'probation'
                  and training_dtl
                  and holiday.request_unit_half
                  and no_of_days > 0):
                from_date = date(holiday.request_date_from.year,
                                 holiday.request_date_from.month,
                                 holiday.request_date_from.day)
                if training_dtl.end_date >= from_date >= training_dtl.start_date:
                    updated_date = (training_dtl.end_date
                                    + datetime.timedelta(days=no_of_days))
                    leave_info = list(training_dtl.leave_ids.ids)
                    if holiday.id not in leave_info:
                        leave_info.append(holiday.id)
                    training_dtl.write({
                        'end_date': updated_date,
                        'state': 'extended',
                        'leave_ids': [(6, 0, leave_info)],
                    })
                    employee.write({'trial_date_end': updated_date})

        return res
