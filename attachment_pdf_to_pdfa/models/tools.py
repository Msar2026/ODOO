# -*- coding: utf-8 -*-
import base64
import subprocess
import tempfile
import os

def convert_pdf_to_pdfa(datas, format="2b"):
    # Decode the base64 string into bytes
    pdf_data = base64.b64decode(datas)

    # Map string format to Ghostscript integer
    gs_format = 1 if format == "1b" else 2  # 1b=PDF/A-1b, else PDF/A-2b

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as input_pdf, \
         tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as output_pdfa:

        input_pdf.write(pdf_data)
        input_pdf.flush()

        # Ghostscript command
        gs_command = [
            'gs',
            '-dPDFA',
            f'-dPDFACompatibilityPolicy={gs_format}',
            '-dBATCH',
            '-dNOPAUSE',
            '-dNOOUTERSAVE',
            '-sDEVICE=pdfwrite',
            '-dEmbedAllFonts=true',
            '-dSubsetFonts=true',
            '-sOutputFile=' + output_pdfa.name,
            input_pdf.name
        ]

        # Execute the command
        subprocess.run(gs_command, check=True)

    # Read converted PDF/A content
    with open(output_pdfa.name, 'rb') as f:
        pdfa_data = f.read()

    # Cleanup temporary files
    os.remove(input_pdf.name)
    os.remove(output_pdfa.name)

    return base64.b64encode(pdfa_data).decode('utf-8')
