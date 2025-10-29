"""Google Sheets integration service"""
import gspread
from google.oauth2 import service_account
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime
import json

logger = logging.getLogger(__name__)

class GoogleSheetsService:
    """Service for Google Sheets integration"""

    def __init__(self, credentials_file: str, spreadsheet_id: str):
        """Initialize Google Sheets service"""
        self.credentials_file = credentials_file
        self.spreadsheet_id = spreadsheet_id
        self.client = None
        self.spreadsheet = None
        self._connect()

    def _connect(self):
        """Connect to Google Sheets"""
        try:
            # Load credentials
            scope = ['https://spreadsheets.google.com/feeds',
                    'https://www.googleapis.com/auth/drive']

            creds = service_account.Credentials.from_service_account_file(
                self.credentials_file,
                scopes=scope
            )

            # Authorize client
            self.client = gspread.authorize(creds)

            # Open spreadsheet
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)

            logger.info(f"Connected to Google Sheets: {self.spreadsheet_id}")

        except Exception as e:
            logger.error(f"Failed to connect to Google Sheets: {e}")
            raise

    def get_apartments(self, apartment_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get apartments data from Google Sheets"""
        try:
            # Get worksheet
            worksheet = self.spreadsheet.get_worksheet(0)  # First worksheet

            # Get all records
            records = worksheet.get_all_records()

            apartments = []
            for record in records:
                apartment = {
                    'type': record.get('Тип квартиры', ''),
                    'area': float(record.get('Площадь (м²)', 0)),
                    'price_per_sqm': float(record.get('Цена за м²', 0)),
                    'total_price': float(record.get('Общая стоимость', 0)),
                    'floor': int(record.get('Этаж', 0)),
                    'status': record.get('Статус', 'available'),
                    'building': record.get('Корпус', ''),
                    'planning_url': record.get('Планировка', ''),
                    'description': record.get('Описание', '')
                }

                # Filter by type if specified
                if apartment_type:
                    if self._match_apartment_type(apartment['type'], apartment_type):
                        apartments.append(apartment)
                else:
                    apartments.append(apartment)

            return apartments

        except Exception as e:
            logger.error(f"Error getting apartments: {e}")
            return []

    def _match_apartment_type(self, sheet_type: str, requested_type: str) -> bool:
        """Match apartment type from sheet with requested type"""
        type_mapping = {
            '1room': ['1-к', '1-комнатная', '1 комната'],
            '2room': ['2-к', '2-комнатная', '2 комнаты'],
            '3room': ['3-к', '3-комнатная', '3 комнаты'],
            'penthouse': ['пентхаус', 'penthouse', 'пент-хаус']
        }

        sheet_type_lower = sheet_type.lower()

        if requested_type in type_mapping:
            return any(variant in sheet_type_lower for variant in type_mapping[requested_type])

        return False

    def add_application(self, application_data: Dict[str, Any]) -> bool:
        """Add new application to Google Sheets"""
        try:
            # Get or create applications worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Заявки')
            except gspread.exceptions.WorksheetNotFound:
                worksheet = self.spreadsheet.add_worksheet(
                    title='Заявки',
                    rows=1000,
                    cols=10
                )
                # Add headers
                headers = ['ID', 'Дата', 'Имя', 'Телефон', 'Тип квартиры',
                          'Telegram ID', 'Username', 'Статус', 'Примечания']
                worksheet.append_row(headers)

            # Prepare row data
            row = [
                application_data.get('id', ''),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                application_data.get('name', ''),
                application_data.get('phone', ''),
                application_data.get('apartment_type', ''),
                application_data.get('telegram_id', ''),
                application_data.get('username', ''),
                'Новая',
                ''
            ]

            # Append row
            worksheet.append_row(row)

            logger.info(f"Application added to Google Sheets: {application_data}")
            return True

        except Exception as e:
            logger.error(f"Error adding application: {e}")
            return False

    def get_apartment_stats(self) -> Dict[str, Any]:
        """Get apartment statistics"""
        try:
            apartments = self.get_apartments()

            stats = {
                'total': len(apartments),
                'available': 0,
                'reserved': 0,
                'sold': 0,
                'by_type': {
                    '1room': {'total': 0, 'available': 0},
                    '2room': {'total': 0, 'available': 0},
                    '3room': {'total': 0, 'available': 0},
                    'penthouse': {'total': 0, 'available': 0}
                }
            }

            for apartment in apartments:
                # Count by status
                status = apartment['status'].lower()
                if 'свободна' in status or 'available' in status:
                    stats['available'] += 1
                elif 'резерв' in status or 'reserved' in status:
                    stats['reserved'] += 1
                elif 'продан' in status or 'sold' in status:
                    stats['sold'] += 1

                # Count by type
                for apt_type in ['1room', '2room', '3room', 'penthouse']:
                    if self._match_apartment_type(apartment['type'], apt_type):
                        stats['by_type'][apt_type]['total'] += 1
                        if 'свободна' in status or 'available' in status:
                            stats['by_type'][apt_type]['available'] += 1
                        break

            return stats

        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}

    def update_apartment_status(self, apartment_id: int, new_status: str) -> bool:
        """Update apartment status in Google Sheets"""
        try:
            worksheet = self.spreadsheet.get_worksheet(0)

            # Find row by ID (assuming ID is in first column)
            cell = worksheet.find(str(apartment_id))

            if cell:
                # Update status column (assuming it's column 6)
                worksheet.update_cell(cell.row, 6, new_status)
                logger.info(f"Updated apartment {apartment_id} status to {new_status}")
                return True

            return False

        except Exception as e:
            logger.error(f"Error updating apartment status: {e}")
            return False

    def get_promotions(self) -> List[Dict[str, Any]]:
        """Get active promotions from Google Sheets"""
        try:
            # Try to get promotions worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Акции')
            except gspread.exceptions.WorksheetNotFound:
                return []

            records = worksheet.get_all_records()

            promotions = []
            for record in records:
                if record.get('Активна', '').lower() in ['да', 'yes', 'true', '1']:
                    promotion = {
                        'title': record.get('Название', ''),
                        'description': record.get('Описание', ''),
                        'image_url': record.get('Изображение', ''),
                        'start_date': record.get('Дата начала', ''),
                        'end_date': record.get('Дата окончания', ''),
                        'discount': record.get('Скидка', '')
                    }
                    promotions.append(promotion)

            return promotions

        except Exception as e:
            logger.error(f"Error getting promotions: {e}")
            return []