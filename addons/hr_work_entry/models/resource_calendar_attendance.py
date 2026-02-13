# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields
from odoo.tools import format_time
from odoo.tools.date_utils import float_to_time


class ResourceCalendarAttendance(models.Model):
    _inherit = 'resource.calendar.attendance'

    def _default_work_entry_type_id(self):
        return self.env.ref('hr_work_entry.work_entry_type_attendance', raise_if_not_found=False)

    work_entry_type_id = fields.Many2one(
        'hr.work.entry.type', 'Work Entry Type', default=_default_work_entry_type_id,
        groups="hr.group_hr_user")
    display_code = fields.Char(related='work_entry_type_id.display_code')
    color = fields.Integer(related='work_entry_type_id.color')

    def _compute_display_name(self):
        for attendance in self:
            if not attendance.work_entry_type_id:
                super()._compute_display_name()
            else:
                if attendance.duration_based:
                    attendance.display_name = self.env._("%(duration)s hours %(work_entry_type)s",
                                                        duration=format_time(self.env, float_to_time(attendance.duration_hours), time_format="HH:mm"),
                                                        work_entry_type=attendance.work_entry_type_id.display_name)
                else:
                    attendance.display_name = self.env._("%(hour_from)s - %(hour_to)s %(work_entry_type)s",
                                                        hour_from=format_time(self.env, float_to_time(attendance.hour_from), time_format="short"),
                                                        hour_to=format_time(self.env, float_to_time(attendance.hour_to), time_format="short"),
                                                        work_entry_type=attendance.work_entry_type_id.display_name)

    def _copy_attendance_vals(self):
        res = super()._copy_attendance_vals()
        res['work_entry_type_id'] = self.work_entry_type_id.id
        return res

    def _is_work_period(self):
        return self.work_entry_type_id.category == 'working_time' and super()._is_work_period()
