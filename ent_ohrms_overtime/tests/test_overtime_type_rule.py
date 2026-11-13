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
class TestOvertimeTypeRule(TestHrCommon):

    def test_create_rule(self):
        overtime_type = self.env['overtime.type'].create({
            'name': 'Cash Overtime',
            'type': 'cash',
            'duration_type': 'hours',
        })
        rule = self.env['overtime.type.rule'].create({
            'type_line_id': overtime_type.id,
            'name': 'Default band',
            'from_hrs': 1.0,
            'to_hrs': 8.0,
            'hrs_amount': 1.5,
        })
        self.assertEqual(rule.type_line_id, overtime_type)
        self.assertEqual(rule.hrs_amount, 1.5)
