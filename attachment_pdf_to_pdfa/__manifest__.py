# -*- coding: utf-8 -*-
# Copyright 2021 RL Software Development ApS. See LICENSE file for full copyright and licensing details.
{
    'name': "Attachment - PDF to PDDF/A convert",

    'summary': """

       Converts PDF files to PDDF/A
    
    """,

    'description': """
        
    """,

    'author': "RL Software Development ApS",
    'website': "https://www.rlsd.dk/",

    'category': 'Account/Account',
    'version': '18.0.1.0.1',
    
    'depends': [        
        'base'
    ],
    
    'data': [
        'views/ir_attachment.xml',                
    ],
    
    'assets': {
       
    },
    
    'price': 0.0,
    'currency': 'EUR',
    'support': 'support@rlsd.dk',
    # 'live_test_url': '',
    "images":[
               
    ],
    'external_dependencies': {
        'python' : [
            'ghostscript'
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'OPL-1',    
}