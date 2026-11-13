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
from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestMailActivity(TransactionCase):
    """Test cases for mail.activity, mail.activity.plan, mail.activity.plan.template, and wizard."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Employee = cls.env['hr.employee']
        cls.Checklist = cls.env['employee.checklist']
        cls.Activity = cls.env['mail.activity']
        cls.ActivityPlan = cls.env['mail.activity.plan']
        cls.PlanTemplate = cls.env['mail.activity.plan.template']
        cls.ScheduleWizard = cls.env['mail.activity.schedule']

        cls.employee_model_id = cls.env['ir.model']._get('hr.employee').id
        cls.activity_type = cls.env['mail.activity.type'].search([], limit=1)

        # Create users for employee and manager
        cls.user_employee = cls.env['res.users'].create({
            'name': 'Test Employee User',
            'login': 'test_employee_act_user@example.com',
            'group_ids': [Command.set([cls.env.ref('base.group_user').id])],
        })
        cls.user_manager = cls.env['res.users'].create({
            'name': 'Test Manager User',
            'login': 'test_manager_act_user@example.com',
            'group_ids': [Command.set([cls.env.ref('base.group_user').id, cls.env.ref('hr.group_hr_manager').id])],
        })

        # Create manager employee
        cls.manager = cls.Employee.create({
            'name': 'Test Manager Employee',
            'user_id': cls.user_manager.id,
        })

        # Create test employee with user_id, manager, and coach set
        cls.employee = cls.Employee.create({
            'name': 'Test Activity Employee',
            'user_id': cls.user_employee.id,
            'parent_id': cls.manager.id,
            'coach_id': cls.manager.id,
        })

        # Create checklists
        cls.entry_checklist = cls.Checklist.create({
            'name': 'Test Work Permit',
            'document_type': 'entry',
        })
        cls.exit_checklist = cls.Checklist.create({
            'name': 'Test Resignation Letter',
            'document_type': 'exit',
        })

    def test_01_activity_action_close_dialog_writes_checklists(self):
        """Test action_close_dialog on mail.activity updates employee checklists."""
        self.assertNotIn(self.entry_checklist, self.employee.entry_checklist_ids)
        self.assertNotIn(self.exit_checklist, self.employee.exit_checklist_ids)

        activity = self.Activity.create({
            'activity_type_id': self.activity_type.id,
            'res_model_id': self.employee_model_id,
            'res_id': self.employee.id,
            'entry_checklist_plan_ids': [Command.link(self.entry_checklist.id)],
            'exit_checklist_plan_ids': [Command.link(self.exit_checklist.id)],
        })

        self.assertIn(self.entry_checklist, activity.entry_checklist_plan_ids)
        self.assertIn(self.exit_checklist, activity.exit_checklist_plan_ids)

        # Close dialog
        activity.action_close_dialog()

        # Check that checklists are transferred to the employee
        self.assertIn(self.entry_checklist, self.employee.entry_checklist_ids)
        self.assertIn(self.exit_checklist, self.employee.exit_checklist_ids)

    def test_02_activity_action_close_dialog_preserves_existing_when_empty(self):
        """Test action_close_dialog does not clear existing employee checklists when plan fields are empty."""
        # Pre-assign checklist to employee
        self.employee.write({
            'entry_checklist_ids': [Command.link(self.entry_checklist.id)],
        })

        activity = self.Activity.create({
            'activity_type_id': self.activity_type.id,
            'res_model_id': self.employee_model_id,
            'res_id': self.employee.id,
            'entry_checklist_plan_ids': False,
            'exit_checklist_plan_ids': False,
        })

        activity.action_close_dialog()
        self.assertIn(self.entry_checklist, self.employee.entry_checklist_ids)

    def test_03_unlink_protected_plans(self):
        """Test that onboarding and offboarding plans cannot be deleted."""
        onboarding_plan = self.env.ref('hr.onboarding_plan', raise_if_not_found=False)
        if onboarding_plan:
            with self.assertRaises(UserError):
                onboarding_plan.unlink()

        offboarding_plan = self.env.ref('hr.offboarding_plan', raise_if_not_found=False)
        if offboarding_plan:
            with self.assertRaises(UserError):
                offboarding_plan.unlink()

        # Custom plan can be unlinked safely
        custom_plan = self.ActivityPlan.create({
            'name': 'Custom Non-Protected Plan',
            'res_model': 'hr.employee',
        })
        custom_plan.unlink()
        self.assertFalse(custom_plan.exists())

    def test_04_unlink_protected_plan_template(self):
        """Test that checklist_activity_type plan template cannot be deleted."""
        checklist_template = self.env.ref(
            'ent_employee_check_list.checklist_activity_type',
            raise_if_not_found=False
        )
        if checklist_template:
            with self.assertRaises(UserError):
                checklist_template.unlink()

        # Custom template can be unlinked safely
        plan = self.ActivityPlan.create({
            'name': 'Test Plan For Template',
            'res_model': 'hr.employee',
        })
        custom_template = self.PlanTemplate.create({
            'summary': 'Test Template Summary',
            'plan_id': plan.id,
            'activity_type_id': self.activity_type.id,
            'entry_checklist_plan_ids': [Command.link(self.entry_checklist.id)],
            'exit_checklist_plan_ids': [Command.link(self.exit_checklist.id)],
        })
        self.assertIn(self.entry_checklist, custom_template.entry_checklist_plan_ids)
        self.assertIn(self.exit_checklist, custom_template.exit_checklist_plan_ids)

        custom_template.unlink()
        self.assertFalse(custom_template.exists())

    def test_05_schedule_plan_wizard(self):
        """Test the wizard copies the template checklists to the activities."""
        onboarding_plan = self.env.ref('hr.onboarding_plan')
        checklist_template = self.env.ref(
            'ent_employee_check_list.checklist_activity_type')
        checklist_template.write({
            'entry_checklist_plan_ids': [Command.link(self.entry_checklist.id)],
        })

        wizard = self.ScheduleWizard.with_context(
            active_id=self.employee.id,
            active_model='hr.employee',
        ).create({
            'res_model': 'hr.employee',
            'res_ids': str([self.employee.id]),
            'plan_id': onboarding_plan.id,
            'plan_on_demand_user_id': self.env.user.id,
        })
        wizard.action_schedule_plan()

        activities = self.Activity.search([
            ('res_model', '=', 'hr.employee'),
            ('res_id', '=', self.employee.id),
        ])
        checklist_activity = activities.filtered(
            lambda act: act.summary == checklist_template.summary
            and self.entry_checklist in act.entry_checklist_plan_ids)
        self.assertTrue(checklist_activity)
        self.assertFalse(checklist_activity.off_board_type_check)

    def test_06_core_plans_are_not_rewritten(self):
        """The checklist template must be added to the core plans without
        removing or moving the core templates."""
        onboarding_plan = self.env.ref('hr.onboarding_plan')
        offboarding_plan = self.env.ref('hr.offboarding_plan')
        self.assertIn(
            self.env.ref('ent_employee_check_list.checklist_activity_type'),
            onboarding_plan.template_ids)
        self.assertIn(
            self.env.ref('ent_employee_check_list.checklist_activity_type1'),
            offboarding_plan.template_ids)
        self.assertNotIn(
            self.env.ref('hr.onboarding_setup_it_materials'),
            offboarding_plan.template_ids)
