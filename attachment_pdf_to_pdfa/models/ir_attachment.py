# -*- coding: utf-8 -*-

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .tools import convert_pdf_to_pdfa

class IrAttachmentInherit(models.Model):
    
    _inherit = 'ir.attachment'

    # def create(self, vals_list):

    #     for val in vals_list:

    #         if val.get('name', False):
    #             name = str(val.get('name', False)).lower()
    #             type = name.split('.')[-1]

    #             if type == 'heic' and val.get('datas', False):               
    #                 try:
    #                     format = "PNG"
    #                     file_data = convert_file_from_heic(datas=val.get('datas', False),format=format)
    #                     val.update({                
    #                         'name':f"{''.join(name.split('.')[:-1])}.{format.lower()}",
    #                         'datas': file_data,
    #                         'mimetype':f'image/{format.lower()}',
    #                     })
                        
    #                 except Exception as e:
    #                     console.log(f"Error converting HEIC to PNG: {e}")
               # 
        # return super().create(vals_list)

    def action_convert_file_from_pdf_to_pdfa(self,format="2b"):
        self.ensure_one()
              
        file_data = convert_pdf_to_pdfa(datas=self.datas, format=format)                       
    
        self.write({                
            'name':f"{''.join(self.name.split('.')[:-1])}.{format.lower()}",
            'datas': file_data,
            'mimetype': 'application/pdf',
        })

    

