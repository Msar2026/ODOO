from odoo import models
import base64
import subprocess
import tempfile
import os

class ReportPDFa(models.Model):
    _inherit = 'ir.actions.report'

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        pdf_content, content_type = super()._render_qweb_pdf(
            report_ref, res_ids=res_ids, data=data
        )

        # Convert to PDF/A
        pdfa_content = self._convert_to_pdfa(pdf_content)

        return pdfa_content, content_type

    # def _convert_to_pdfa(self, pdf_binary):
    #     with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as input_file:
    #         input_file.write(pdf_binary)
    #         input_path = input_file.name
    #
    #     output_path = input_path.replace(".pdf", "_pdfa.pdf")
    #     print('generating pdfa ', output_path)
    #
    #     command = [
    #         "gs",
    #         "-dPDFA=2",
    #         "-dBATCH",
    #         "-dNOPAUSE",
    #         "-dNOSAFER",
    #         "-sDEVICE=pdfwrite",
    #         "-sColorConversionStrategy=RGB",
    #         "-dUseCIEColor",
    #         "-dEmbedAllFonts=true",
    #         "-dSubsetFonts=true",
    #         "-dPDFACompatibilityPolicy=1",
    #         "-sOutputICCProfile=/usr/share/color/icc/ghostscript/srgb.icc",
    #         f"-sOutputFile={output_path}",
    #         input_path,
    #     ]
    #
    #     subprocess.run(command, check=True)
    #
    #     with open(output_path, "rb") as f:
    #         result = f.read()
    #
    #     os.remove(input_path)
    #     os.remove(output_path)
    #
    #     return result

    def _convert_to_pdfa(self, pdf_binary):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as input_file:
            input_file.write(pdf_binary)
            input_path = input_file.name

        output_path = input_path.replace(".pdf", "_pdfa.pdf")

        command = [
            "gs",
            "-dPDFA=2",
            "-dBATCH",
            "-dNOPAUSE",
            "-sDEVICE=pdfwrite",
            "-dEmbedAllFonts=true",
            "-dSubsetFonts=true",
            "-dCompressFonts=true",
            "-sColorConversionStrategy=RGB",
            "-dPDFACompatibilityPolicy=1",
            "-sOutputICCProfile=/usr/share/color/icc/ghostscript/srgb.icc",
            f"-sOutputFile={output_path}",
            input_path,
        ]

        subprocess.run(command, check=True)

        with open(output_path, "rb") as f:
            result = f.read()

        os.remove(input_path)
        os.remove(output_path)

        return result
