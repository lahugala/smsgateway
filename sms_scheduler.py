import threading
import time
from datetime import datetime
from typing import List, Dict, Any
import queue

class SMSScheduler:
    """SMS Scheduler for delayed message sending"""
    
    def __init__(self):
        self.scheduled_messages = []
        self.running = False
        self.scheduler_thread = None
        self.lock = threading.Lock()
        self.message_queue = queue.Queue()
    
    def schedule_sms(self, recipient: str, message: str, send_time: datetime):
        """Schedule a regular SMS"""
        with self.lock:
            scheduled_msg = {
                'recipient': recipient,
                'message': message,
                'datetime': send_time,
                'flash': False,
                'id': len(self.scheduled_messages)
            }
            self.scheduled_messages.append(scheduled_msg)
            
            # Start scheduler if not running
            if not self.running:
                self.start()
    
    def schedule_flash_sms(self, recipient: str, message: str, send_time: datetime):
        """Schedule a flash SMS"""
        with self.lock:
            scheduled_msg = {
                'recipient': recipient,
                'message': message,
                'datetime': send_time,
                'flash': True,
                'id': len(self.scheduled_messages)
            }
            self.scheduled_messages.append(scheduled_msg)
            
            # Start scheduler if not running
            if not self.running:
                self.start()
    
    def get_scheduled_messages(self) -> List[Dict[str, Any]]:
        """Get list of scheduled messages"""
        with self.lock:
            # Return copy sorted by datetime
            return sorted(self.scheduled_messages.copy(), key=lambda x: x['datetime'])
    
    def cancel_message(self, index: int):
        """Cancel a scheduled message by index"""
        with self.lock:
            if 0 <= index < len(self.scheduled_messages):
                self.scheduled_messages.pop(index)
                # Update IDs
                for i, msg in enumerate(self.scheduled_messages):
                    msg['id'] = i
    
    def clear_all(self):
        """Clear all scheduled messages"""
        with self.lock:
            self.scheduled_messages = []
    
    def start(self):
        """Start the scheduler thread"""
        if not self.running:
            self.running = True
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.scheduler_thread.start()
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
            self.scheduler_thread = None
    
    def is_running(self) -> bool:
        """Check if scheduler is running"""
        if not self.running or not self.scheduler_thread:
            return False
        return self.scheduler_thread.is_alive()
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                current_time = datetime.now()
                messages_to_send = []
                
                with self.lock:
                    # Find messages that should be sent now
                    remaining_messages = []
                    for msg in self.scheduled_messages:
                        if msg['datetime'] <= current_time:
                            messages_to_send.append(msg)
                        else:
                            remaining_messages.append(msg)
                    
                    # Update scheduled messages list
                    self.scheduled_messages = remaining_messages
                    # Update IDs
                    for i, msg in enumerate(self.scheduled_messages):
                        msg['id'] = i
                
                # Send messages (outside the lock to avoid blocking)
                for msg in messages_to_send:
                    self.message_queue.put(msg)
                
                # Sleep for 30 seconds before next check
                time.sleep(30)
            
            except Exception as e:
                print(f"Scheduler error: {e}")
                time.sleep(30)
    
    def get_pending_messages(self) -> List[Dict[str, Any]]:
        """Get messages that are ready to be sent"""
        messages = []
        try:
            while not self.message_queue.empty():
                messages.append(self.message_queue.get_nowait())
        except queue.Empty:
            pass
        return messages
    
    def process_pending_messages(self, modem):
        """Process pending messages with the given modem"""
        pending_messages = self.get_pending_messages()
        
        for msg in pending_messages:
            try:
                if msg['flash']:
                    success = modem.send_flash_sms(msg['recipient'], msg['message'])
                else:
                    success = modem.send_sms(msg['recipient'], msg['message'])
                
                if success:
                    print(f"Scheduled message sent to {msg['recipient']}")
                else:
                    print(f"Failed to send scheduled message to {msg['recipient']}")
                    # Optionally, you could re-queue the message for retry
            
            except Exception as e:
                print(f"Error processing scheduled message: {e}")
    
    def get_next_scheduled_time(self) -> datetime | None:
        """Get the next scheduled message time"""
        with self.lock:
            if not self.scheduled_messages:
                return None
            
            return min(msg['datetime'] for msg in self.scheduled_messages)
    
    def get_scheduled_count(self) -> int:
        """Get count of scheduled messages"""
        with self.lock:
            return len(self.scheduled_messages)
