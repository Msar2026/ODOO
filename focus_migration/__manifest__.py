# -*- coding: utf-8 -*-

{
    'name': 'Focus Migration 1',
    'version': '18.0.1.4.1',
    'category': 'Tools',
    'author': 'Adil Akbar',
    'summary': 'Focus Migration',
    'description': """
        This module allows importing data from Focus to Odoo.
        It provides wizards to import customers and products from Excel files.
        It provides Invoices/Sales/Purchases Approval Matrix.
    """,
    'depends': ['hr', 'base', 'contacts', 'product', 'purchase', 'account', 'sale', 'uom', 'sale_management', 'stock',
                'l10n_sa_edi', 'l10n_gcc_invoice'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/res_partner.xml',
        'views/product_template.xml',
        'views/res_company.xml',
        'views/account_move.xml',
        'views/sale_order.xml',
        'views/purchase_order.xml',
        'views/chart_account.xml',
        'wizards/import_focus_customers_view.xml',
        'wizards/import_focus_products_view.xml',
        'report/external_layout_boxed.xml',
        'report/report_invoice_2.xml',
        'report/report_sale_order.xml',
        'report/report_delivery_order.xml',
        'report/report_invoice.xml',
        'report/invoice_report_action.xml',
    ],
    'assets': {
        'web.report_assets_common': [
            'focus_migration/static/src/css/focus_invoice_style.css',
            'focus_migration/static/src/css/tajawal_font.css',
            'focus_migration/static/src/css/font_weight_fix.css',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
