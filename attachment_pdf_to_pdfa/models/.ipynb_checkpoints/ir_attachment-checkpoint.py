# -*- coding: utf-8 -*-

from odoo import api, fields, models
from datetime import datetime, timedelta, date
from odoo.exceptions import AccessError, UserError, ValidationError
from base64 import b64decode
import json
from PIL import Image
from io import BytesIO
import sys
import pillow_heif
import imghdr
import base64


class IrAttachmentInherit(models.Model):
    
    _inherit = 'ir.attachment'


    def action_convert_heic_to_jpg(self,format="PNG"):
        
        self.ensure_one()
        
#         self.write({                
#                 'name':f"{''.join(self.name.split('.')[:-1])}.{format.lower()}",
#                 'mimetype':f'image/{format.lower()}',
#             })

        
        for record in self:
            file = BytesIO(record.datas)
            image_data = Image.open(file, mode='r', formats=None)

            if pillow_heif.is_supported(record.datas):
                if record.name.split('.')[-1].lower() == 'heic':
                    # Open the HEIC image using pyheif
                    heif_image = pillow_heif.open_heif(record.datas, convert_hdr_to_8bit=False)

                    # Extract the metadata and pixel data from the HEIC image
                    image_data = heif_image.data
                    image_mode = heif_image.mode
                    image_size = heif_image.size

                    # Create a Pillow image object from the HEIC image data
                    pil_image = Image.frombytes(mode=image_mode, size=image_size, data=image_data)           

                    # Save the Pillow image object as a PNG file
                    img_bytes = io.BytesIO()

                    pil_image.save(img_bytes, format=format)

                    record.write({
                        'db_datas':img_bytes.datas(),
                        'name':f"{''.join(record.name.split('.')[:-1])}.{format.lower()}",
                        'mimetype':f'image/{format.lower()}',
                    })
                    
                
            else:
                
                record.write({
                    # 'db_datas':img_bytes.datas(),
                    'name':f"{''.join(record.name.split('.')[:-1])}.{format.lower()}",
                    'mimetype':f'image/{format.lower()}',
                })
                
#                 if record.name.split('.')[-1].lower() == 'heic':

#                     # Create a Pillow image object from the HEIC image data
#                     pil_image = Image.open(BytesIO(base64.b64decode(record.datas)))           

#                     # Save the Pillow image object as a PNG file
#                     img_bytes = io.BytesIO()

#                     pil_image.save(img_bytes, format=format)

#                     record.write({
#                         'db_datas':img_bytes.datas(),
#                         'name':f"{''.join(record.name.split('.')[:-1])}.{format.lower()}",
#                         'mimetype':f'image/{format.lower()}',
#                     })

    def action_what_image_type(self):
        
        self.ensure_one()
        
        for record in self:
            file = BytesIO(record.datas)
            
            raise UserError(str(file))
            raise UserError(str(imghdr.what(file)))