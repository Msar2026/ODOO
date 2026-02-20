{
    'name': 'Invoice Sequence Numbers Only',
    'version': '18.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Remove slashes from invoice sequence and keep numbers only',
    'depends': ['account','sale','purchase','focus_migration','purchase_stock','stock'],
    "data": [
        "views/sale_report_search.xml",
        "views/purchase_report.xml",
        "views/sale_order.xml",
        "views/menus.xml",
        "views/purchase_order.xml",
        "views/purchase_order_search.xml",
        "views/purchase_order_not_rec_action.xml",
        "views/stock_picking.xml",
    ],
    # 'post_init_hook': 'post_init_hook',
    'installable': True,
}
