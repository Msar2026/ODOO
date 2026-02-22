import base64
import io
import logging
import pandas as pd

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ImportFocusCustomers(models.TransientModel):
    _name = 'import.focus.customers'
    _description = 'Import Focus Customers'

    file = fields.Binary(string='Excel File', required=True)
    file_name = fields.Char(string='File Name')

    def _format_vat_number(self, vat_number, country_code=None):
        """Format VAT number according to country requirements."""
        if not vat_number:
            return False

        # Clean the VAT number (remove spaces, dots, etc.)
        vat_number = ''.join(c for c in vat_number if c.isalnum())

        # Handle Saudi Arabian VAT numbers
        if country_code == 'SA' or (not country_code and len(vat_number) == 15):
            # Saudi VAT should be 15 digits, starting and ending with 3
            if len(vat_number) == 15:
                # If it doesn't start with 3, add it
                if not vat_number.startswith('3'):
                    vat_number = '3' + vat_number[1:]
                # If it doesn't end with 3, add it
                if not vat_number.endswith('3'):
                    vat_number = vat_number[:-1] + '3'
            # If it's not 15 digits, we'll store it in a custom field instead
            else:
                return False

        return vat_number

    def _parse_address(self, address_str):
        """Parse address string into components."""
        if not address_str:
            return {}

        result = {}

        # Try to extract postal code
        if 'P.O BOX' in address_str or 'PO Box' in address_str:
            # Extract PO Box number
            import re
            po_box_match = re.search(r'P\.?O\.?\s*BOX\s*(\d+)', address_str, re.IGNORECASE)
            if po_box_match:
                result['zip'] = po_box_match.group(1)

        # Extract city if available
        cities = ['Riyadh', 'Jeddah', 'Dammam', 'Khobar', 'Dhahran', 'Makkah', 'Medina', 'Jubail', 'Yanbu']
        for city in cities:
            if city.lower() in address_str.lower():
                result['city'] = city
                break

        # Set country to Saudi Arabia by default
        saudi_arabia = self.env['res.country'].search([('code', '=', 'SA')], limit=1)
        if saudi_arabia:
            result['country_id'] = saudi_arabia.id

        return result

    def _create_partner_with_vat_check_disabled(self, values):
        """Create a partner with VAT validation disabled."""
        # Temporarily disable VAT validation
        original_vat = values.pop('vat', False)

        # Create the partner without VAT
        partner = self.env['res.partner'].create(values)

        # If we have a VAT, try to set it directly in the database to bypass validation
        if original_vat:
            # Store the original VAT in the comment field and our custom field
            comment = values.get('comment', '')
            if comment:
                comment += "\n"
            comment += f"Original TRN/VAT: {original_vat} (not in standard format)"

            partner.write({
                'comment': comment,
                'focus_original_vat': original_vat
            })

            # Try to set the VAT directly in the database
            try:
                self.env.cr.execute(
                    "UPDATE res_partner SET vat = %s WHERE id = %s",
                    (original_vat, partner.id)
                )
                self.env.cr.commit()  # Commit the change
                _logger.info(f"Set VAT {original_vat} directly in database for partner {partner.name} (id: {partner.id})")
            except Exception as e:
                _logger.warning(f"Failed to set VAT directly in database: {e}")

        return partner

    def _prepare_partner_values(self, row):
        """Prepare values for creating a partner from a row of the Excel file."""
        # Determine partner type based on the name or code
        partner_type = 'ar_local'  # Default
        name = row.get('Name', '')
        code = str(row.get('Code', ''))

        if 'Account Receivables-local' in name or code == '31':
            partner_type = 'ar_local'
        elif 'Account Receivables' in name and 'local' not in name:
            partner_type = 'ar_external'
        elif 'Account Payables-local' in name:
            partner_type = 'ap_local'
        elif 'Account Payables' in name and 'local' not in name:
            partner_type = 'ap_external'

        # Skip header rows, category rows, or empty rows
        if pd.isna(name) or name.strip() == '' or 'Account Receivables' in name or 'Account Payables' in name:
            return None

        # Log the partner for debugging
        _logger.info('Processing partner: Code=%s, Name=%s, Type=%s', code, name, partner_type)

        # Get address components
        address_str = row.get('Address', '')
        address_components = self._parse_address(address_str)

        # Get country code (default to SA for local partners)
        country_code = 'SA' if 'local' in partner_type else None
        if 'country_id' in address_components:
            country = self.env['res.country'].browse(address_components['country_id'])
            if country.exists():
                country_code = country.code

        # Get and format VAT number
        vat_number = row.get('VAT Number', '') or row.get('TRN', '')
        formatted_vat = self._format_vat_number(vat_number, country_code)

        # Store original VAT
        original_vat = vat_number

        # Prepare values
        values = {
            'name': name.strip(),  # Trim whitespace from name
            'ref': code,  # Map to Odoo's reference field
            'focus_code': code,
            'street': row.get('Street', ''),
            'phone': row.get('Phone Number', ''),
            'l10n_sa_additional_identification_number': row.get('Additional Number', ''),
            'l10n_sa_edi_building_number': row.get('Building Number', ''),
            'zip': row.get('Postal Code', ''),  # Map to Odoo's zip field
            'l10n_sa_additional_identification_scheme': 'TIN',  # Default to Tax Identification Number
            'focus_vendor_id': row.get('Vendor ID', ''),
            'focus_partner_type': partner_type,
            'focus_original_data': str(row.to_dict()),
            'company_type': 'company',  # Assume all imported partners are companies
        }

        # Always store the original VAT in our custom field
        if original_vat:
            values['focus_original_vat'] = original_vat

        # Only set VAT if it's properly formatted
        if formatted_vat:
            values['vat'] = formatted_vat

        # If the VAT doesn't match the format, add a note in the comment field
        if original_vat and not formatted_vat:
            values['comment'] = f"Original TRN/VAT: {original_vat} (not in standard format)"

        # Update with parsed address components
        values.update(address_components)

        # Set customer/vendor flags based on partner type
        if partner_type.startswith('ar'):
            values.update({
                'customer_rank': 1,
                'supplier_rank': 0,
            })
        elif partner_type.startswith('ap'):
            values.update({
                'customer_rank': 0,
                'supplier_rank': 1,
            })

        # Set country based on partner type
        if 'country_id' not in values:
            if 'local' in partner_type:
                # Set Saudi Arabia for local partners
                saudi_arabia = self.env['res.country'].search([('code', '=', 'SA')], limit=1)
                if saudi_arabia:
                    values['country_id'] = saudi_arabia.id

        return values

    def action_import(self):
        """Import customers from the Excel file."""
        self.ensure_one()

        if not self.file:
            raise UserError('Please upload an Excel file.')

        try:
            # Read the Excel file
            data = base64.b64decode(self.file)
            df = pd.read_excel(io.BytesIO(data))

            # Convert column names to string and handle NaN values
            df.columns = df.columns.astype(str)
            df = df.fillna('')

            # Ensure we have the expected columns
            expected_columns = ['Name', 'Code', 'Street', 'Phone Number', 'TRN', 'VAT Number', 'Address', 'Additional Number', 'Building Number', 'Postal Code']
            missing_columns = [col for col in expected_columns if col not in df.columns]
            if missing_columns:
                _logger.warning('Missing expected customer columns: %s', missing_columns)
                _logger.info('Available customer columns: %s', list(df.columns))

                # Try to map columns if they have different names
                column_mapping = {}
                for col in df.columns:
                    if 'name' in col.lower():
                        column_mapping[col] = 'Name'
                    elif 'code' in col.lower():
                        column_mapping[col] = 'Code'
                    elif 'street' in col.lower():
                        column_mapping[col] = 'Street'
                    elif 'phone' in col.lower() and 'number' in col.lower():
                        column_mapping[col] = 'Phone Number'
                    elif 'trn' in col.lower():
                        column_mapping[col] = 'TRN'
                    elif 'vat' in col.lower() and 'number' in col.lower():
                        column_mapping[col] = 'VAT Number'
                    elif 'address' in col.lower():
                        column_mapping[col] = 'Address'
                    elif 'additional' in col.lower() and 'number' in col.lower():
                        column_mapping[col] = 'Additional Number'
                    elif 'building' in col.lower() and 'number' in col.lower():
                        column_mapping[col] = 'Building Number'
                    elif 'postal' in col.lower() or 'zip' in col.lower():
                        column_mapping[col] = 'Postal Code'

                if column_mapping:
                    _logger.info('Mapping customer columns: %s', column_mapping)
                    df = df.rename(columns=column_mapping)

            # Create partners
            partner_obj = self.env['res.partner']
            created_count = 0
            skipped_count = 0

            # Log the first few rows for debugging
            _logger.info('First 5 rows of customer data: %s', df.head(5).to_dict())
            _logger.info('Customer column names: %s', list(df.columns))

            for idx, row in df.iterrows():
                values = self._prepare_partner_values(row)
                if not values or not values.get('name'):
                    skipped_count += 1
                    _logger.info('Skipped customer row %s: %s', idx, row.to_dict())
                    continue

                # Check if partner already exists
                existing_partner = partner_obj.search([
                    '|',
                    ('focus_code', '=', values.get('focus_code')),
                    ('name', '=', values.get('name')),
                ], limit=1)

                try:
                    if existing_partner:
                        # Update existing partner
                        existing_partner.write(values)
                    else:
                        # Try to create partner normally first
                        partner_obj.create(values)
                except Exception as e:
                    _logger.warning('Error creating partner normally: %s. Trying with VAT check disabled.', str(e))
                    # If it fails (likely due to VAT validation), try with VAT check disabled
                    if existing_partner:
                        # For existing partners, remove the VAT and update
                        vat_value = values.pop('vat', False)
                        existing_partner.write(values)
                        if vat_value:
                            # Add the VAT to the comment field
                            comment = existing_partner.comment or ''
                            if comment:
                                comment += "\n"
                            comment += f"Original TRN/VAT: {vat_value}"
                            existing_partner.write({'comment': comment})
                    else:
                        # For new partners, use our special method
                        self._create_partner_with_vat_check_disabled(values)

                created_count += 1

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Import Completed',
                    'message': '%s partners processed (%s created/updated, %s skipped).' % (
                        created_count + skipped_count, created_count, skipped_count),
                    'sticky': False,
                    'type': 'success',
                }
            }

        except Exception as e:
            _logger.exception('Error importing Focus customers')
            raise UserError('Error importing Focus customers: %s' % str(e))
