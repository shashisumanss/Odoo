from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged

from .test_timesheet import TestCommonTimesheet


@tagged('at_install', '-post_install')
class TestTimesheetNoProject(TestCommonTimesheet):

    def setUp(self):
        super().setUp()
        # Crappy hack to disable the rule from timesheet grid, if it exists
        # The registry doesn't contain the field timesheet_manager_id.
        # but there is an ir.rule about it, crashing during its evaluation
        rule = self.env.ref('timesheet_grid.timesheet_line_rule_user_update-unlink', raise_if_not_found=False)
        if rule:
            rule.active = False

    def test_create_no_project_timesheet_allowed(self):
        """ Test creating a timesheet without a project when the context key is active. """
        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'Work without project',
            'unit_amount': 2,
        })

        self.assertTrue(timesheet)
        self.assertFalse(timesheet.project_id)
        self.assertFalse(timesheet.task_id)
        self.assertEqual(timesheet.employee_id, self.empl_employee)
        self.assertEqual(timesheet.company_id, self.env.company)

    def test_create_no_project_timesheet_forbidden(self):
        """ Test that creating a timesheet without a project fails without the context key. """
        with self.assertRaises(AccessError):
            self.env['account.analytic.line'].with_user(self.user_employee).create([{
                'name': 'Illegal No Project',
                'unit_amount': 2,
            }])

    def test_add_project_to_no_project_timesheet(self):
        """ Test assigning a project to a 'no project' timesheet. """
        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'No Project to Project',
            'unit_amount': 1,
        })
        timesheet.write({'project_id': self.project_customer.id})

        self.assertEqual(timesheet.project_id, self.project_customer)
        self.assertEqual(timesheet.account_id, self.project_customer.account_id)

    def test_remove_project_from_timesheet(self):
        """ Test removing a project from a timesheet (converting it back to 'no project'). """
        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).create({
            'project_id': self.project_customer.id,
            'task_id': self.task1.id,
            'name': 'Project to No Project',
            'unit_amount': 4,
        })

        timesheet.write({'project_id': False})

        self.assertFalse(timesheet.project_id)
        self.assertFalse(timesheet.task_id)
        timesheet.write({'unit_amount': 5})
        self.assertEqual(timesheet.unit_amount, 5)

    def test_edit_no_project_timesheet(self):
        """ Users can edit a timesheet without a project. """
        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'Editable No Project',
            'unit_amount': 1,
        })

        timesheet.write({'name': 'Edited No Project', 'unit_amount': 3})
        self.assertEqual(timesheet.name, 'Edited No Project')
        self.assertEqual(timesheet.unit_amount, 3)

    def test_delete_no_project_timesheet(self):
        """ Users can delete their own 'no project' timesheets, but not others. """
        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'My No Project',
            'unit_amount': 1,
        })

        with self.assertRaises(AccessError):
            timesheet.with_user(self.user_employee2).unlink()

        timesheet.with_user(self.user_employee).unlink()
        self.assertFalse(timesheet.exists())

    def test_manager_visibility_of_no_project_timesheets(self):
        """ Managers can only see their own 'no project' timesheets, not those of other employees. """
        Timesheet = self.env['account.analytic.line']
        employee_ts = Timesheet.with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'Secret Employee Work',
            'unit_amount': 1,
        })

        manager_ts = Timesheet.with_user(self.user_manager).with_context(timesheet_allow_no_project=True).create({
            'name': 'Manager Work',
            'unit_amount': 1,
        })

        visible_to_manager = Timesheet.with_user(self.user_manager).search([('id', 'in', [employee_ts.id, manager_ts.id])])

        self.assertIn(manager_ts, visible_to_manager)
        self.assertNotIn(employee_ts, visible_to_manager)

    def test_regular_aal_access_rights(self):
        """ Test that users can't read/edit/delete a regular account.analytic.line (not a timesheet) without analytic rights. """
        financial_line = self.env['account.analytic.line'].sudo().create({
            'name': 'Financial Move',
            'account_id': self.analytic_account.id,
            'amount': -100,
            'employee_id': False,
        })

        with self.assertRaises(AccessError):
            financial_line.with_user(self.user_employee).read(['name'])

        with self.assertRaises(AccessError):
            financial_line.with_user(self.user_employee).write({'name': 'Hacked'})

        with self.assertRaises(AccessError):
            financial_line.with_user(self.user_employee).unlink()

    def test_convert_no_project_to_project_with_mandatory_plans(self):
        """ Test that project specific constraints (like mandatory plans) are enforced when assigning a project to a 'no project' timesheet. """
        self.env['account.analytic.applicability'].create({
            'business_domain': 'timesheet',
            'applicability': 'mandatory',
            'analytic_plan_id': self.analytic_plan.id,
        })

        timesheet = self.env['account.analytic.line'].with_user(self.user_employee).with_context(timesheet_allow_no_project=True).create({
            'name': 'No Project',
            'unit_amount': 1,
        })

        with self.assertRaises(ValidationError):
            timesheet.write({'project_id': self.project_customer.id})
