# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models


class PayOnDelivery(models.TransientModel):
    _name = 'pay.on.delivery'

    picking_id = fields.Many2one('stock.picking', required=True)
    amount_on_delivery = fields.Monetary(related='picking_id.amount_on_delivery')
    currency_id = fields.Many2one(related='picking_id.sale_id.currency_id')

    def action_confirm_payment_and_validate_pickings(self):
        res = None
        if picking_ids_to_validate := self.env.context.get('button_validate_picking_ids'):
            res = self.env['stock.picking'].browse(picking_ids_to_validate).button_validate()
        self.picking_id.action_confirm_payment_on_delivery()

        return res
