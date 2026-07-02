# -*- coding: utf-8 -*-
from odoo.exceptions import ValidationError
from odoo.tests import tagged
from odoo.addons.point_of_sale.tests.common import TestPoSCommon


@tagged('post_install', '-at_install')
class TestPosOrderCustomerReference(TestPoSCommon):
    """Backend/model-level tests for the customer_reference field.

    Uses point_of_sale's own TestPoSCommon helper, which sets up a usable
    pos.config / pos.session / products for us so we don't have to
    hand-build a full POS environment from scratch.
    """

    def setUp(self):
        super().setUp()
        self.config = self.basic_config
        self.product = self.create_product(
            'Test Product', self.categ_basic, 10.0, tax_ids=[]
        )
        self.config.open_ui()
        self.session = self.config.current_session_id

    def _create_order(self, reference=None):
        order_data = self.create_ui_order_data([(self.product, 1)])
        if reference is not None:
            order_data['customer_reference'] = reference
        order = self.env['pos.order'].sync_from_ui([order_data])
        return self.env['pos.order'].browse(order['pos.order'][0]['id'])

    def test_field_exists_and_stores_value(self):
        """The field should be saved on the order like any other field."""
        order = self._create_order(reference='REF-0001')
        self.assertEqual(order.customer_reference, 'REF-0001')

    def test_constraint_blocks_over_30_chars(self):
        """Server-side safety net: reject values over 30 characters."""
        order = self._create_order(reference='short-ref')
        with self.assertRaises(ValidationError):
            order.write({'customer_reference': 'x' * 31})

    def test_exactly_30_chars_is_allowed(self):
        order = self._create_order(reference='x' * 30)
        self.assertEqual(len(order.customer_reference), 30)

    def test_field_is_loaded_for_pos_frontend(self):
        """customer_reference must be part of the fields sent to the POS UI,
        otherwise the frontend Order model would never see it."""
        loaded_fields = self.env['pos.order']._load_pos_data_fields(
            self.config.id
        )
        self.assertIn('customer_reference', loaded_fields)

    def test_security_group_exists_and_implies_pos_manager(self):
        group = self.env.ref(
            'pos_order_note_limit.group_pos_manager_advanced'
        )
        pos_manager = self.env.ref('point_of_sale.group_pos_manager')
        self.assertIn(pos_manager, group.implied_ids)
