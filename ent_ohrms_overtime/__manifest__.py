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
{
    'name': 'Enterprise OpenHRMS Overtime',
    'version': '19.0.1.0.0',
    'category': 'Generic Modules/Human Resources',
    'summary': """This module effectively oversees employee overtime 
     management.""",
    'description': """This module effectively oversees employee overtime 
     management, including tracking overtime hours, facilitating approval 
     workflows, and calculating compensation. It ensures compliance with labor 
     regulations and enhances overall operational efficiency.""",
    'author': 'Cybrosys Techno Solutions, Open HRMS',
    'company': 'Cybrosys Techno Solutions',
    'maintainer': 'Cybrosys Techno Solutions',
    'website': "https://www.openhrms.com",
    'depends': [
        'hr', 'hr_attendance', 'hr_holidays', 'project', 'hr_payroll',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/hr_overtime_security.xml',
        'data/ir_sequence_data.xml',
        'data/overtime_type_data.xml',
        'data/hr_payroll_structure_type_data.xml',
        'data/hr_payslip_input_type_data.xml',
        'data/hr_payroll_structure_data.xml',
        'data/hr_salary_rule_data.xml',
        'views/hr_version_views.xml',
        'views/hr_overtime_views.xml',
        'views/hr_payroll_views.xml',
        'views/overtime_type_views.xml',
    ],
    'demo': [
        'demo/overtime_type_rule_demo.xml',
    ],
    'external_dependencies': {
        'python': ['pandas'],
    },
    'live_test_url': 'https://youtu.be/lOQCTCxrUKs',
    'images': ['static/description/banner.png'],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': True,
}
