# -*- coding: utf-8 -*-
import odoo.tests
from odoo.addons.point_of_sale.tests.common import TestPoSCommon


@odoo.tests.tagged('post_install', '-at_install')
class TestPosOrderNoteLimitTour(TestPoSCommon):
    """Runs the QUnit-style tour defined in
    static/tests/tours/pos_order_note_limit_tour.js against a live POS
    session in a headless browser."""

    def setUp(self):
        super().setUp()
        self.config = self.basic_config
        self.create_product('Test Product', self.categ_basic, 10.0, tax_ids=[])
        self.config.open_ui()

    def test_customer_reference_tour(self):
        self.start_tour(
            "/pos/ui?config_id=%d" % self.config.id,
            "pos_order_note_limit_tour",
            login="pos_user",
        )
