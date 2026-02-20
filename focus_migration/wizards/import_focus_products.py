import base64
import io
import logging
import pandas as pd

from odoo import api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ImportFocusProducts(models.TransientModel):
    _name = 'import.focus.products'
    _description = 'Import Focus Products'

    file = fields.Binary(string='Excel File', required=True)
    file_name = fields.Char(string='File Name')

    def _get_or_create_uom(self, uom_name):
        """Get or create a UoM based on the name."""
        if not uom_name:
            return False

        # Normalize the UoM name
        uom_name_upper = uom_name.upper().strip()

        # Common UoM mappings
        uom_mapping = {
            # Units
            'EA': 'uom.product_uom_unit',      # Each
            'EACH': 'uom.product_uom_unit',    # Each
            'PC': 'uom.product_uom_unit',      # Piece
            'PCS': 'uom.product_uom_unit',     # Pieces
            'PIECE': 'uom.product_uom_unit',   # Piece
            'PIECES': 'uom.product_uom_unit',  # Pieces
            'UNIT': 'uom.product_uom_unit',    # Unit
            'UNITS': 'uom.product_uom_unit',   # Units
            'NOS': 'uom.product_uom_unit',     # Numbers
            'NO': 'uom.product_uom_unit',      # Number
            'BOX': 'uom.product_uom_unit',     # Box
            'BOXES': 'uom.product_uom_unit',   # Boxes
            'SET': 'uom.product_uom_unit',     # Set
            'SETS': 'uom.product_uom_unit',    # Sets
            'PKT': 'uom.product_uom_unit',     # Packet
            'PACKET': 'uom.product_uom_unit',  # Packet
            'PACK': 'uom.product_uom_unit',    # Pack
            'BAG': 'uom.product_uom_unit',     # Bag
            'ROLL': 'uom.product_uom_unit',    # Roll

            # Weight
            'KG': 'uom.product_uom_kgm',       # Kilogram
            'KGS': 'uom.product_uom_kgm',      # Kilograms
            'KILO': 'uom.product_uom_kgm',     # Kilo
            'KILOGRAM': 'uom.product_uom_kgm', # Kilogram
            'G': 'uom.product_uom_gram',       # Gram
            'GM': 'uom.product_uom_gram',      # Gram
            'GRAM': 'uom.product_uom_gram',    # Gram
            'GRAMS': 'uom.product_uom_gram',   # Grams
            'LB': 'uom.product_uom_lb',        # Pound
            'LBS': 'uom.product_uom_lb',       # Pounds
            'POUND': 'uom.product_uom_lb',     # Pound
            'POUNDS': 'uom.product_uom_lb',    # Pounds

            # Volume
            'L': 'uom.product_uom_litre',      # Liter
            'LTR': 'uom.product_uom_litre',    # Liter
            'LITER': 'uom.product_uom_litre',  # Liter
            'LITRE': 'uom.product_uom_litre',  # Litre
            'ML': 'uom.product_uom_litre',     # Milliliter (convert to liter)
            'GALLON': 'uom.product_uom_litre', # Gallon (convert to liter)

            # Length
            'M': 'uom.product_uom_meter',      # Meter
            'MTR': 'uom.product_uom_meter',    # Meter
            'METER': 'uom.product_uom_meter',  # Meter
            'METRE': 'uom.product_uom_meter',  # Metre
            'CM': 'uom.product_uom_cm',        # Centimeter
            'MM': 'uom.product_uom_mm',        # Millimeter
            'FT': 'uom.product_uom_foot',      # Foot
            'FOOT': 'uom.product_uom_foot',    # Foot
            'FEET': 'uom.product_uom_foot',    # Feet
            'IN': 'uom.product_uom_inch',      # Inch
            'INCH': 'uom.product_uom_inch',    # Inch
            'INCHES': 'uom.product_uom_inch',  # Inches
        }

        # Try to find the UoM by external ID
        if uom_name_upper in uom_mapping:
            try:
                return self.env.ref(uom_mapping[uom_name_upper]).id
            except ValueError:
                pass

        # Try to find by partial match
        for key, value in uom_mapping.items():
            if key in uom_name_upper or uom_name_upper in key:
                try:
                    return self.env.ref(value).id
                except ValueError:
                    pass

        # Try to find the UoM by name with different variations
        uom = self.env['uom.uom'].search([('name', '=ilike', uom_name)], limit=1)
        if not uom:
            uom = self.env['uom.uom'].search([('name', '=ilike', uom_name_upper)], limit=1)
        if not uom:
            uom = self.env['uom.uom'].search([('name', 'ilike', uom_name)], limit=1)

        if uom:
            return uom.id

        # Create a new UoM if not found
        # First, get the default category (Unit)
        category = self.env.ref('uom.product_uom_categ_unit', raise_if_not_found=False)
        if not category:
            category = self.env['uom.category'].search([], limit=1)
            if not category:
                category = self.env['uom.category'].create({'name': 'Unit'})

        try:
            # Get the reference unit for this category
            reference_uom = self.env['uom.uom'].search([('category_id', '=', category.id), ('uom_type', '=', 'reference')], limit=1)

            # Create the new UoM
            new_uom = self.env['uom.uom'].create({
                'name': uom_name,
                'category_id': category.id,
                'uom_type': 'smaller' if reference_uom else 'reference',  # Use 'smaller' if a reference already exists
                'rounding': 0.01,
                'factor': 1.0,  # Same as reference
                'factor_inv': 1.0,  # Same as reference
            })
            _logger.info('Created new UoM: %s (type: %s)', uom_name, 'smaller' if reference_uom else 'reference')
            return new_uom.id
        except Exception as e:
            _logger.warning('Failed to create UoM %s: %s', uom_name, str(e))
            # Fallback to the default unit
            default_uom = self.env.ref('uom.product_uom_unit', raise_if_not_found=False)
            if default_uom:
                _logger.info('Using default unit UoM as fallback')
                return default_uom.id
            return False

    def _get_general_category(self):
        """Get or create a general category to use instead of 'All'."""
        general_category = self.env['product.category'].search([('name', '=', 'General')], limit=1)
        if not general_category:
            general_category = self.env['product.category'].create({
                'name': 'General',
            })
            _logger.info('Created General category as top-level category')
        return general_category.id

    def _get_or_create_category(self, category_name, sub_category_name=None, parent_id=None):
        """Get or create a product category based on the name."""
        # If both category and subcategory are empty, use 'All' as fallback
        if not category_name and not sub_category_name:
            return self.env.ref('product.product_category_all').id

        # If only subcategory is provided, create it as a top-level category
        if not category_name and sub_category_name:
            return self._get_or_create_category(sub_category_name)

        # If category_name is empty but parent_id is provided, this is a special case
        # where we're creating a subcategory directly
        if not category_name and parent_id:
            return parent_id

        # Clean up category name - remove quotes, trailing colons, and trim whitespace
        if category_name:
            category_name = category_name.replace('"', '').strip()
            # Remove colon from the end of the category name if present
            if category_name.endswith(':'):
                category_name = category_name[:-1].strip()

        # Check if we need to handle a semicolon-separated category (e.g. "FALK; F/COUPLING")
        if category_name and ';' in category_name:
            parts = category_name.split(';', 1)
            parent_name = parts[0].strip()
            # Remove colon from the end of parent name if present
            if parent_name.endswith(':'):
                parent_name = parent_name[:-1].strip()

            child_name = parts[1].strip() if len(parts) > 1 else None
            # Remove colon from the end of child name if present
            if child_name and child_name.endswith(':'):
                child_name = child_name[:-1].strip()

            # First get or create the parent category
            parent_id = self._get_or_create_category(parent_name)

            # If there's a child part after the semicolon, create it as subcategory
            if child_name:
                return self._get_or_create_category(child_name, parent_id=parent_id)
            return parent_id

        # Check if we need to handle a hierarchical category structure with slashes
        if category_name and '/' in category_name:
            parts = category_name.split('/', 1)
            parent_name = parts[0].strip()
            # Remove colon from the end of parent name if present
            if parent_name.endswith(':'):
                parent_name = parent_name[:-1].strip()

            child_name = parts[1].strip() if len(parts) > 1 else None
            # Remove colon from the end of child name if present
            if child_name and child_name.endswith(':'):
                child_name = child_name[:-1].strip()

            # First get or create the parent category
            parent_id = self._get_or_create_category(parent_name)

            # If there's a child part after the slash, create it as subcategory
            if child_name:
                return self._get_or_create_category(child_name, parent_id=parent_id)
            return parent_id

        # Try to find the category by name
        domain = [('name', '=ilike', category_name)]
        if parent_id:
            domain.append(('parent_id', '=', parent_id))
        category = self.env['product.category'].search(domain, limit=1)

        if not category and parent_id:
            # If not found with parent_id, try without parent_id constraint
            category = self.env['product.category'].search([('name', '=ilike', category_name)], limit=1)
        if not category:
            # Create the category
            create_vals = {
                'name': category_name,
            }

            # If a parent_id was provided, use it
            if parent_id:
                create_vals['parent_id'] = parent_id
            elif sub_category_name:  # If this is a main category with a subcategory, don't set parent
                pass
            else:  # For standalone categories, use General as parent unless explicitly creating a top-level category
                general_id = self._get_general_category()
                create_vals['parent_id'] = general_id

            category = self.env['product.category'].create(create_vals)
            _logger.info('Created new category: %s%s',
                         category_name,
                         f" (parent: {parent_id})" if parent_id else
                         (f" (parent: General)" if 'parent_id' in create_vals and create_vals['parent_id'] == self._get_general_category() else ""))

        # If there's a subcategory, create it under the main category
        if sub_category_name:
            # Clean up subcategory name if it's a string
            if isinstance(sub_category_name, str):
                sub_category_name = sub_category_name.replace('"', '').strip()
                # Remove colon from the end of the subcategory name if present
                if sub_category_name.endswith(':'):
                    sub_category_name = sub_category_name[:-1].strip()

            # Check if sub_category_name is actually a category ID
            if isinstance(sub_category_name, int):
                # This is a parent_id, not a name
                parent_category = self.env['product.category'].browse(sub_category_name)
                if parent_category.exists():
                    category.write({'parent_id': sub_category_name})
                    _logger.info('Set parent category for %s: %s',
                                 category.name, parent_category.name)
                    return category.id
                else:
                    _logger.warning('Parent category with ID %s not found', sub_category_name)

            # Otherwise, it's a subcategory name
            sub_category = self.env['product.category'].search([
                ('name', '=ilike', sub_category_name),
                ('parent_id', '=', category.id)
            ], limit=1)

            if not sub_category:
                sub_category = self.env['product.category'].create({
                    'name': sub_category_name,
                    'parent_id': category.id,
                })
                _logger.info('Created new subcategory: %s (parent: %s)',
                             sub_category_name, category.name)
            return sub_category.id

        return category.id

    def _check_barcode_exists(self, barcode):
        """Check if a barcode already exists in the system."""
        if not barcode:
            return False

        product = self.env['product.template'].search([('barcode', '=', barcode)], limit=1)
        return product.id if product else False

    def _generate_unique_barcode(self, barcode, focus_code):
        """Generate a unique barcode by appending the focus_code."""
        if not barcode:
            return False

        # Try appending the focus_code
        if focus_code:
            new_barcode = f"{barcode}_{focus_code}"
            if not self._check_barcode_exists(new_barcode):
                return new_barcode

        # Try appending a random number
        import random
        for _ in range(5):  # Try 5 times
            random_suffix = random.randint(1000, 9999)
            new_barcode = f"{barcode}_{random_suffix}"
            if not self._check_barcode_exists(new_barcode):
                return new_barcode

        # If all else fails, don't use a barcode
        return False

    def _prepare_product_values(self, row):
        """Prepare values for creating a product from a row of the Excel file."""
        # Skip header rows or empty rows
        if pd.isna(row.get('Code')) or str(row.get('Code')).strip() == '' or \
           pd.isna(row.get('Name')) or str(row.get('Name')).strip() == '':
            return None

        # Log the row for debugging
        _logger.info('Processing row: Code=%s, Name=%s', row.get('Code'), row.get('Name'))

        # Get UoM
        uom_name = row.get('Default Base Unit Name', '')
        uom_id = self._get_or_create_uom(uom_name) if uom_name else False

        # Clean product name - remove quotes and trailing colons
        product_name = row.get('Name', '')
        if product_name:
            product_name = product_name.replace('"', '').strip()
            # Remove colon from the end of the product name if present
            if product_name.endswith(':'):
                product_name = product_name[:-1].strip()

        # Get Category
        category_name = row.get('Category Name', '')
        sub_category_name = row.get('Sub Category', '')

        # Handle category assignment based on available data
        if category_name:
            # If both category and subcategory are provided
            categ_id = self._get_or_create_category(category_name, sub_category_name)
        elif sub_category_name:
            # If only subcategory is provided, create it as a top-level category
            categ_id = self._get_or_create_category(sub_category_name)
        else:
            # If no category info is provided, use the General category
            categ_id = self._get_general_category()

        # Prepare values
        values = {
            'name': product_name,
            'default_code': row.get('Code', ''),  # Map to Odoo's internal reference
            'description': row.get('Item Description', ''),  # Map to Odoo's description
            'focus_code': row.get('Code', ''),
            'focus_item_description': row.get('Item Description', ''),
            'focus_customer_part_no': row.get('Item Customer Part No', ''),
            'focus_base_unit': uom_name,
            'focus_vendor_part_no': row.get('Item Vendor Part No', ''),
            'focus_stock_no': row.get('Item Stock No', ''),
            'focus_category': category_name,
            'focus_vendor': row.get('Item Vendor', ''),
            'focus_bin_name': row.get('Bin Name', ''),
            'focus_mfr': row.get('Item MFR', ''),
            'focus_serial_no': row.get('Item Serial NO', ''),
            'focus_manufacturer': row.get('Item Manufacturer', ''),
            'focus_sub_category': sub_category_name,
            'focus_original_data': str(row.to_dict()),
        }

        # Add UoM if found
        if uom_id:
            values['uom_id'] = uom_id
            values['uom_po_id'] = uom_id  # Use same UoM for purchase

        # Add category if found
        if categ_id:
            values['categ_id'] = categ_id

        # Handle barcode (Item Stock No)
        stock_no = row.get('Item Stock No', '')
        if stock_no:
            # Check if barcode already exists
            existing_product_id = self._check_barcode_exists(stock_no)
            if existing_product_id:
                # Barcode already exists, generate a unique one or skip
                _logger.warning('Barcode %s already exists for product ID %s', stock_no, existing_product_id)
                unique_barcode = self._generate_unique_barcode(stock_no, row.get('Code', ''))
                if unique_barcode:
                    _logger.info('Generated unique barcode: %s', unique_barcode)
                    values['barcode'] = unique_barcode
                else:
                    _logger.warning('Could not generate unique barcode for %s, skipping barcode', stock_no)
                    # This will be incremented in the action_import method
            else:
                # Barcode doesn't exist, use it
                values['barcode'] = stock_no

        return values

    def action_import(self):
        """Import products from the Excel file."""
        self.ensure_one()

        if not self.file:
            raise UserError('Please upload an Excel file.')

        try:
            # Read the Excel file
            data = base64.b64decode(self.file)

            # Try different approaches to read the Excel file
            try:
                # First try: Skip the first 4 rows which are headers/metadata
                df = pd.read_excel(io.BytesIO(data), skiprows=0)
                _logger.info('Successfully read Excel file with skiprows=4')
            except Exception as e1:
                _logger.warning('Failed to read Excel with skiprows=4: %s', str(e1))
                try:
                    # Second try: Read with header=None and set column names manually
                    df = pd.read_excel(io.BytesIO(data), header=None)
                    # Set column names based on the 5th row (index 4)
                    if len(df) > 4:
                        column_names = df.iloc[4].tolist()
                        df = df.iloc[5:].reset_index(drop=True)  # Keep only data rows
                        df.columns = column_names
                        _logger.info('Successfully read Excel file with manual column names')
                    else:
                        # If file has less than 5 rows, use default approach
                        df = pd.read_excel(io.BytesIO(data))
                        _logger.info('Using default Excel reading approach')
                except Exception as e2:
                    _logger.warning('Failed with manual column names: %s', str(e2))
                    # Third try: Just read the file normally
                    df = pd.read_excel(io.BytesIO(data))
                    _logger.info('Using default Excel reading approach after failures')

            # Convert column names to string and handle NaN values
            df.columns = df.columns.astype(str)
            df = df.fillna('')

            # Ensure we have the expected columns
            expected_columns = ['Code', 'Name', 'Item Description', 'Default Base Unit Name', 'Category Name', 'Sub Category']
            missing_columns = [col for col in expected_columns if col not in df.columns]
            if missing_columns:
                _logger.warning('Missing expected columns: %s', missing_columns)
                _logger.info('Available columns: %s', list(df.columns))

                # Try to map columns if they have different names
                column_mapping = {}
                for col in df.columns:
                    if 'code' in col.lower():
                        column_mapping[col] = 'Code'
                    elif 'name' in col.lower() and 'category' not in col.lower() and 'unit' not in col.lower():
                        column_mapping[col] = 'Name'
                    elif 'description' in col.lower():
                        column_mapping[col] = 'Item Description'
                    elif 'unit' in col.lower():
                        column_mapping[col] = 'Default Base Unit Name'
                    elif 'category' in col.lower() and 'sub' not in col.lower():
                        column_mapping[col] = 'Category Name'
                    elif 'sub' in col.lower() and 'category' in col.lower():
                        column_mapping[col] = 'Sub Category'

                if column_mapping:
                    _logger.info('Mapping columns: %s', column_mapping)
                    df = df.rename(columns=column_mapping)

            # Create products
            product_obj = self.env['product.template']
            created_count = 0
            skipped_count = 0
            barcode_issues_count = 0

            # Log the first few rows for debugging
            _logger.info('First 5 rows of data: %s', df.head(5).to_dict())
            _logger.info('Column names: %s', list(df.columns))

            for idx, row in df.iterrows():
                values = self._prepare_product_values(row)
                if not values or not values.get('name'):
                    skipped_count += 1
                    _logger.info('Skipped row %s: %s', idx, row.to_dict())
                    continue

                # Check if this row had a barcode issue
                stock_no = row.get('Item Stock No', '')
                if stock_no and self._check_barcode_exists(stock_no) and ('barcode' not in values or values['barcode'] != stock_no):
                    barcode_issues_count += 1
                    _logger.info('Counted barcode issue for row %s with stock_no %s', idx, stock_no)

                # Check if product already exists
                existing_product = product_obj.search([
                    '|',
                    ('focus_code', '=', values.get('focus_code')),
                    ('name', '=', values.get('name')),
                ], limit=1)

                if existing_product:
                    # Update existing product
                    existing_product.write(values)
                else:
                    # Create new product
                    product_obj.create(values)

                created_count += 1

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Import Completed',
                    'message': '%s products processed (%s created/updated, %s skipped). %s products had barcode issues that were resolved.' % (
                        created_count + skipped_count, created_count, skipped_count, barcode_issues_count),
                    'sticky': False,
                    'type': 'success',
                }
            }

        except Exception as e:
            _logger.exception('Error importing Focus products')
            raise UserError('Error importing Focus products: %s' % str(e))
