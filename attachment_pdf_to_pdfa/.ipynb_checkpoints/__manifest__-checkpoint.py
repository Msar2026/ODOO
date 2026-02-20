# -*- coding: utf-8 -*-
# Copyright 2021 RL Software Development ApS. See LICENSE file for full copyright and licensing details.
{
    'name': "Attachment - HEIC convert",

    'summary': """
       Converts HEIC files to JPG""",

    'description': """
        
    """,

    'author': "RL Software Development ApS",
    'website': "https://www.rlsd.dk/",

    'category': 'Account/Account',
    'version': '15.0.1.0.3',

    'depends': [
        
        'base'

        ],

    'data': [

        'views/ir_attachment.xml',
                
    ],
    'assets': {
       
    },
    'price': 10.0,
    'currency': 'EUR',
    'support': 'support@rlsd.dk',
    # 'live_test_url': '',
    "images":[
               
    ],
    'external_dependencies': {

        'python' : ['pillow_heif', 'imghdr'],

    },
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'OPL-1',
    
}