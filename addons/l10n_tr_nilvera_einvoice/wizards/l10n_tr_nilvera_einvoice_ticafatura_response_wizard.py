from odoo import api, fields, models


class AccountMoveTicafaturaResponseWizard(models.TransientModel):
    _name = 'l10n_tr.ticafatura.response.wizard'
    _description = 'Response Wizard for Bills of type Ticafatura E-Invoice'

    move_ids = fields.Many2many('account.move')
    response_code = fields.Selection([
        ('approved', 'Approve'),
        ('rejected', 'Reject'),
    ], string='Response Code', required=True)
    response_note = fields.Text(string='Response Note')
    is_bulk_response = fields.Boolean(compute='_compute_move_details')
    bill_count = fields.Integer(string='Number of Bills', compute='_compute_move_details')
    invoice_count = fields.Integer(string='Number of Invoices', compute='_compute_move_details')

    def action_proceed(self):
        self.ensure_one()
        for move in self.move_ids:
            if self.response_code == 'approved':
                move.l10n_tr_action_send_ticarifatura_response('approved')
            else:
                self.move_ids.l10n_tr_action_send_ticarifatura_response('rejected', self.response_note)
        if self.response_code == 'approved':
            self.move_ids.with_context(skip_ticarifatura_response_wizard=True).action_post()
        if self.response_code == 'rejected':
            self.move_ids.with_context(skip_ticarifatura_response_wizard=True).button_cancel()
        return {'type': 'ir.actions.act_window_close'}

    @api.depends("move_ids")
    def _compute_move_details(self):
        self.ensure_one()
        self.is_bulk_response = len(self.move_ids) > 1
        self.bill_count = len(self.move_ids.filtered(lambda m: m.move_type == 'in_invoice'))
        self.invoice_count = len(self.move_ids.filtered(lambda m: m.move_type == 'in_refund'))
