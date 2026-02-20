# -*- coding: utf-8 -*-
# from odoo import http


# class AttachmentHeicConvert(http.Controller):
#     @http.route('/attachment_heic_convert/attachment_heic_convert', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/attachment_heic_convert/attachment_heic_convert/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('attachment_heic_convert.listing', {
#             'root': '/attachment_heic_convert/attachment_heic_convert',
#             'objects': http.request.env['attachment_heic_convert.attachment_heic_convert'].search([]),
#         })

#     @http.route('/attachment_heic_convert/attachment_heic_convert/objects/<model("attachment_heic_convert.attachment_heic_convert"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('attachment_heic_convert.object', {
#             'object': obj
#         })
