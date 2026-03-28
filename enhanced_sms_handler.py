"""
Enhanced SMS handler with database integration and delivery tracking
"""
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from gsm_modem import GSMModem
from database import db_manager
from utils import count_sms_parts

class EnhancedSMSHandler:
    """Enhanced SMS handler with database logging and retry mechanisms"""
    
    def __init__(self, gsm_modem: GSMModem):
        self.modem = gsm_modem
        self.db = db_manager
    
    def send_sms_with_logging(self, recipient: str, message: str, 
                            message_type: str = 'regular', 
                            contact_id: Optional[int] = None) -> Dict[str, Any]:
        """Send SMS with database logging and status tracking"""
        
        # Calculate SMS parts
        sms_parts = count_sms_parts(message)
        
        # Log message to database
        db_message = self.db.log_sms_message(
            recipient_phone=recipient,
            message_content=message,
            message_type=message_type,
            contact_id=contact_id,
            sms_parts=sms_parts
        )
        
        result = {
            'success': False,
            'message_id': db_message['id'],
            'recipient': recipient,
            'parts': sms_parts,
            'error': None
        }
        
        try:
            # Send SMS based on type
            if message_type == 'flash':
                success = self.modem.send_flash_sms(recipient, message)
            else:
                success = self.modem.send_sms(recipient, message)
            
            if success:
                self.db.update_message_status(db_message['id'], 'sent')
                result['success'] = True
            else:
                self.db.update_message_status(db_message['id'], 'failed', 'SMS sending failed')
                result['error'] = 'SMS sending failed'
                
        except Exception as e:
            error_msg = f"Exception during SMS sending: {str(e)}"
            self.db.update_message_status(db_message['id'], 'failed', error_msg)
            result['error'] = error_msg
        
        return result
    
    def send_bulk_sms_with_logging(self, contacts: List[Dict], message: str, 
                                 message_type: str = 'regular') -> Dict[str, Any]:
        """Send bulk SMS with detailed logging and progress tracking"""
        
        results = {
            'total': len(contacts),
            'sent': 0,
            'failed': 0,
            'results': []
        }
        
        # Pre-fetch all contacts to avoid O(n^2) lookup
        db_contacts = self.db.get_contacts()
        contact_phone_to_id = {c['phone']: c['id'] for c in db_contacts}
        
        for contact in contacts:
            # Find contact ID efficiently using pre-fetched data
            contact_id = contact_phone_to_id.get(contact['phone'])
            
            # Send SMS
            result = self.send_sms_with_logging(
                recipient=contact['phone'],
                message=message,
                message_type=message_type,
                contact_id=contact_id
            )
            
            if result['success']:
                results['sent'] += 1
            else:
                results['failed'] += 1
            
            results['results'].append({
                'name': contact.get('name', 'Unknown'),
                'phone': contact['phone'],
                'success': result['success'],
                'message_id': result['message_id'],
                'error': result.get('error')
            })
            
            # Small delay between messages to prevent overwhelming the modem
            time.sleep(1)
        
        return results
    
    def retry_failed_messages(self) -> Dict[str, Any]:
        """Retry failed SMS messages"""
        failed_messages = self.db.get_failed_messages_for_retry()
        
        results = {
            'total_retried': len(failed_messages),
            'successful_retries': 0,
            'still_failed': 0,
            'details': []
        }
        
        for message in failed_messages:
            try:
                # Attempt to resend (message is now a dict)
                if message['message_type'] == 'flash':
                    success = self.modem.send_flash_sms(message['recipient_phone'], message['message_content'])
                else:
                    success = self.modem.send_sms(message['recipient_phone'], message['message_content'])
                
                if success:
                    self.db.update_message_status(message['id'], 'sent')
                    results['successful_retries'] += 1
                    results['details'].append({
                        'message_id': message['id'],
                        'recipient': message['recipient_phone'],
                        'success': True
                    })
                else:
                    self.db.update_message_status(message['id'], 'retry', 'Retry attempt failed')
                    results['still_failed'] += 1
                    results['details'].append({
                        'message_id': message['id'],
                        'recipient': message['recipient_phone'],
                        'success': False,
                        'retry_count': message['retry_count'] + 1
                    })
                
            except Exception as e:
                self.db.update_message_status(message['id'], 'retry', f'Retry exception: {str(e)}')
                results['still_failed'] += 1
                results['details'].append({
                    'message_id': message['id'],
                    'recipient': message['recipient_phone'],
                    'success': False,
                    'error': str(e)
                })
            
            # Delay between retry attempts
            time.sleep(2)
        
        return results
    
    def get_delivery_statistics(self) -> Dict[str, Any]:
        """Get comprehensive delivery statistics"""
        return self.db.get_sms_statistics()
    
    def get_recent_messages(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent message history"""
        messages = self.db.get_sms_history(limit=limit)
        
        result = []
        for msg in messages:
            result.append({
                'id': msg['id'],
                'recipient': msg['recipient_phone'],
                'contact_name': msg['contact_name'] if msg['contact_name'] else 'Unknown',
                'message': msg['message_content'][:50] + '...' if len(msg['message_content']) > 50 else msg['message_content'],
                'type': msg['message_type'],
                'status': msg['status'],
                'sent_at': msg['sent_at'].strftime('%Y-%m-%d %H:%M:%S') if msg['sent_at'] else 'Not sent',
                'created_at': msg['created_at'].strftime('%Y-%m-%d %H:%M:%S'),
                'parts': msg['sms_parts'],
                'retry_count': msg['retry_count']
            })
        
        return result