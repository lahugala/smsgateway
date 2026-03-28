import re
import math
from typing import List

def count_sms_parts(message: str) -> int:
    """Count how many SMS parts a message will be split into"""
    if len(message) <= 160:
        return 1
    
    # For concatenated SMS, each part can contain 153 characters
    return math.ceil(len(message) / 153)

def validate_phone_number(phone: str) -> bool:
    """Validate phone number format"""
    if not phone:
        return False
    
    # Remove spaces, dashes, and parentheses
    cleaned = re.sub(r'[\s\-\(\)]', '', phone)
    
    # Check if it matches common phone number patterns
    patterns = [
        r'^\+\d{10,15}$',  # International format with +
        r'^\d{10,15}$',    # Without + but 10-15 digits
        r'^00\d{10,15}$'   # International format with 00
    ]
    
    for pattern in patterns:
        if re.match(pattern, cleaned):
            return True
    
    return False

def format_phone_number(phone: str) -> str:
    """Format phone number to international format"""
    if not phone:
        return phone
    
    # Remove spaces, dashes, and parentheses
    cleaned = re.sub(r'[\s\-\(\)]', '', phone)
    
    # If it already starts with +, return as is
    if cleaned.startswith('+'):
        return cleaned
    
    # If it starts with 00, replace with +
    if cleaned.startswith('00'):
        return '+' + cleaned[2:]
    
    # If it's a 10-digit number (assuming US), add +94
    if re.match(r'^\d{10}$', cleaned):
        return '+94' + cleaned
    
    # If it doesn't start with + and is longer than 10 digits, add +
    if re.match(r'^\d{11,15}$', cleaned):
        return '+' + cleaned
    
    return cleaned

def estimate_sms_cost(message: str, recipient_count: int = 1) -> dict:
    """Estimate SMS cost and details"""
    parts_per_message = count_sms_parts(message)
    total_parts = parts_per_message * recipient_count
    
    return {
        'message_length': len(message),
        'parts_per_message': parts_per_message,
        'recipient_count': recipient_count,
        'total_parts': total_parts,
        'character_limit_per_part': 153 if parts_per_message > 1 else 160
    }

def split_message_preview(message: str) -> List[str]:
    """Split message and return preview of parts"""
    if len(message) <= 160:
        return [message]
    
    parts = []
    max_length = 153
    
    for i in range(0, len(message), max_length):
        parts.append(message[i:i + max_length])
    
    return parts

def sanitize_message(message: str) -> str:
    """Sanitize message for SMS sending"""
    # Remove or replace problematic characters
    # Replace smart quotes with regular quotes
    message = message.replace('"', '"').replace('"', '"')
    message = message.replace(''', "'").replace(''', "'")
    
    # Remove other problematic Unicode characters
    message = re.sub(r'[^\x00-\x7F]+', '?', message)
    
    return message

def extract_contacts_from_text(text: str) -> List[dict]:
    """Extract phone numbers from text"""
    contacts = []
    
    # Pattern to match phone numbers
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    
    matches = re.finditer(phone_pattern, text)
    
    for i, match in enumerate(matches):
        phone = match.group().strip()
        if validate_phone_number(phone):
            contacts.append({
                'name': f'Contact {i+1}',
                'phone': format_phone_number(phone),
                'email': ''
            })
    
    return contacts

def parse_csv_contacts(csv_content: str) -> List[dict]:
    """Parse CSV content and extract contacts"""
    import csv
    import io
    
    contacts = []
    
    try:
        # Try to parse CSV
        csv_reader = csv.DictReader(io.StringIO(csv_content))
        
        for row in csv_reader:
            # Look for phone number in various column names
            phone = None
            name = None
            email = None
            
            # Common phone column names
            phone_columns = ['phone', 'Phone', 'PHONE', 'mobile', 'Mobile', 'number', 'Number']
            for col in phone_columns:
                if col in row and row[col]:
                    phone = str(row[col]).strip()
                    break
            
            # Common name column names
            name_columns = ['name', 'Name', 'NAME', 'full_name', 'Full Name', 'contact']
            for col in name_columns:
                if col in row and row[col]:
                    name = str(row[col]).strip()
                    break
            
            # Common email column names
            email_columns = ['email', 'Email', 'EMAIL', 'e-mail', 'E-mail']
            for col in email_columns:
                if col in row and row[col]:
                    email = str(row[col]).strip()
                    break
            
            if phone and validate_phone_number(phone):
                contacts.append({
                    'name': name or 'Unknown',
                    'phone': format_phone_number(phone),
                    'email': email or ''
                })
    
    except Exception as e:
        print(f"Error parsing CSV: {e}")
    
    return contacts

def generate_delivery_report(sent_count: int, total_count: int, start_time, end_time) -> dict:
    """Generate delivery report"""
    duration = end_time - start_time
    success_rate = (sent_count / total_count * 100) if total_count > 0 else 0
    
    return {
        'sent_count': sent_count,
        'failed_count': total_count - sent_count,
        'total_count': total_count,
        'success_rate': round(success_rate, 2),
        'duration_seconds': duration.total_seconds(),
        'start_time': start_time.strftime('%Y-%m-%d %H:%M:%S'),
        'end_time': end_time.strftime('%Y-%m-%d %H:%M:%S')
    }
