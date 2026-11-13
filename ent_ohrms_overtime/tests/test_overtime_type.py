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
from odoo.tests import tagged

from odoo.addons.hr.tests.common import TestHrCommon


@tagged('post_install', '-at_install')
class TestOvertimeType(TestHrCommon):

    def test_compute_leave_type_ids_for_hours_and_days(self):
        hour_leave = self.env['hr.leave.type'].create({
            'name': 'Hour Leave',
            'request_unit': 'hour',
        })
        day_leave = self.env['hr.leave.type'].create({
            'name': 'Day Leave',
            'request_unit': 'day',
        })

        overtime_type = self.env['overtime.type'].create({
            'name': 'Cash Overtime',
            'type': 'cash',
            'duration_type': 'hours',
        })
        overtime_type._compute_leave_type_ids()
        self.assertIn(hour_leave, overtime_type.leave_type_ids)
        self.assertNotIn(day_leave, overtime_type.leave_type_ids)

        overtime_type.duration_type = 'days'
        overtime_type._compute_leave_type_ids()
        self.assertIn(day_leave, overtime_type.leave_type_ids)
