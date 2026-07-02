{
    'name': 'POS Order Customer Reference',
    'version': '18.0.1.0.0',
    'category': 'Sales/Point of Sale',
    'summary': 'Add a mandatory Customer Reference field to POS orders',
    'description': """
POS Order Customer Reference
=============================
Adds a mandatory "Customer Reference" field on the POS Payment Screen.

Features
--------
* Mandatory Customer Reference field (max 30 chars) before order validation.
* Value is stored on pos.order and synced to the backend.
* Visible on the backend POS Order form and tree/list view.
* Printed on the customer receipt.
* Friendly popup blocks validation if the field is left empty.
* New security group "POS Manager Advanced": only members can edit the
  field from the backend after the order has synced from the POS.
""",
    'author': 'Your Name',
    'license': 'LGPL-3',
    'depends': ['point_of_sale'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/pos_order_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_order_note_limit/static/src/overrides/**/*',
        ],
        'web.assets_tests': [
            'pos_order_note_limit/static/tests/tours/**/*',
        ],
    },
    'installable': True,
    'application': False,
}
