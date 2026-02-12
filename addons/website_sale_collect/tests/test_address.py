# Part of Odoo. See LICENSE file for full copyright and licensing details.

import json

from odoo.tests import tagged

from odoo.addons.website_sale_collect.tests.common import ClickAndCollectCommon


@tagged('post_install', '-at_install')
class TestAddress(ClickAndCollectCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.wh_partner = cls.warehouse.partner_id
        cls.so = cls._create_in_store_delivery_order(self=cls)
        cls.so._set_pickup_location(json.dumps({
            'id': cls.warehouse.id,
            'name': cls.wh_partner.name,
            'street': cls.wh_partner.street,
            'zip_code': cls.wh_partner.zip,
            'city': cls.wh_partner.city,
            'state': cls.wh_partner.state_id.code,
            'country_code': cls.wh_partner.country_code,
        }))

        cls.partner = cls.so.env['res.partner'].with_context(active_test=False).search([
            ('street', '=', cls.wh_partner.street),
            ('city', '=', cls.wh_partner.city),
            ('state_id', '=', cls.wh_partner.state_id.id),
            ('country_code', '=', cls.wh_partner.country_code),
            ('parent_id', '=', cls.so.partner_shipping_id.id),
            ('type', '=', 'delivery'),
        ], limit=1)

    def test_archive_pick_up_location_address_after_ecommerce_creation(self):
        """Store pickup location address should be archived if created on during eCommerce flow."""
        self.assertFalse(self.partner)

        self.so._action_confirm()
        self.assertTrue(self.so.partner_shipping_id)
        self.assertFalse(self.so.partner_shipping_id.active)
