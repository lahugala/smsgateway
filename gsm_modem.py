import serial
import serial.tools.list_ports
import time
import re
import threading
from typing import List, Optional, Tuple, Dict

class GSMModem:
    """GSM Modem interface for SMS operations"""
    
    def __init__(self):
        self.serial_connection = None
        self.port = None
        self.baudrate = 115200
        self.timeout = 5
        self.connected = False
        self.lock = threading.Lock()
    
    def find_gsm_ports(self) -> List[str]:
        """Auto-detect available COM ports that might have GSM modems"""
        ports = []
        available_ports = serial.tools.list_ports.comports()
        
        for port in available_ports:
            # Common GSM modem identifiers
            gsm_keywords = [
                'GSM', 'MODEM', 'HUAWEI', 'QUALCOMM', 'SIERRA', 'TELIT',
                'SIMCOM', 'QUECTEL', 'USB Serial Port', 'Communications Port'
            ]
            
            port_description = (port.description or '').upper()
            port_manufacturer = (port.manufacturer or '').upper()
            
            # Check if port description or manufacturer contains GSM-related keywords
            for keyword in gsm_keywords:
                if keyword in port_description or keyword in port_manufacturer:
                    ports.append(port.device)
                    break
            else:
                # Also add standard COM ports as potential candidates
                if port.device.startswith('COM') or port.device.startswith('/dev/ttyUSB'):
                    ports.append(port.device)
        
        return ports
    
    def get_all_ports(self) -> List[Dict[str, str]]:
        """Get all available serial ports with descriptions"""
        ports_info = []
        available_ports = serial.tools.list_ports.comports()
        
        for port in available_ports:
            port_info = {
                'device': port.device,
                'description': port.description or 'Unknown Device',
                'manufacturer': port.manufacturer or 'Unknown',
                'hwid': port.hwid or ''
            }
            ports_info.append(port_info)
        
        return ports_info
    
    def test_at_commands(self, port: str) -> bool:
        """Test if a port responds to AT commands"""
        try:
            test_serial = serial.Serial(
                port=port,
                baudrate=self.baudrate,
                timeout=2,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS
            )
            
            time.sleep(1)  # Wait for connection to stabilize
            
            # Clear any pending data
            test_serial.reset_input_buffer()
            test_serial.reset_output_buffer()
            
            # Send AT command
            test_serial.write(b'AT\r\n')
            time.sleep(0.5)
            
            response_data = test_serial.read_all()
            response = response_data.decode('utf-8', errors='ignore') if response_data else ''
            test_serial.close()
            
            return 'OK' in response
        
        except Exception:
            return False
    
    def connect(self) -> bool:
        """Connect to GSM modem with auto-detection"""
        if self.connected:
            return True
        
        # Find potential GSM ports
        potential_ports = self.find_gsm_ports()
        
        for port in potential_ports:
            try:
                if self.test_at_commands(port):
                    # Try to establish full connection
                    self.serial_connection = serial.Serial(
                        port=port,
                        baudrate=self.baudrate,
                        timeout=self.timeout,
                        parity=serial.PARITY_NONE,
                        stopbits=serial.STOPBITS_ONE,
                        bytesize=serial.EIGHTBITS
                    )
                    
                    time.sleep(2)  # Wait for modem to initialize
                    
                    # Initialize modem
                    if self._initialize_modem():
                        self.port = port
                        self.connected = True
                        return True
                    else:
                        self.serial_connection.close()
                        self.serial_connection = None
            
            except Exception as e:
                if self.serial_connection:
                    try:
                        self.serial_connection.close()
                    except:
                        pass
                    self.serial_connection = None
                continue
        
        return False
    
    def connect_to_port(self, port: str) -> bool:
        """Connect to a specific port using the working approach from user's code"""
        if self.connected:
            self.disconnect()
        
        try:
            print(f"Trying {port} at {self.baudrate} baud (like working code)...")
            
            # Use same approach as working code
            self.serial_connection = serial.Serial(
                port=port,
                baudrate=self.baudrate,
                timeout=5  # Same as working code
            )
            
            # Wait for connection to stabilize
            time.sleep(1)
            
            # Initialize modem with simplified commands
            if self._initialize_modem():
                self.port = port
                self.connected = True
                print(f"✅ Successfully connected to {port}")
                return True
            else:
                print(f"❌ Initialization failed on {port}")
                self.serial_connection.close()
                self.serial_connection = None
                return False
        
        except Exception as e:
            print(f"❌ Connection error on {port}: {str(e)}")
            if self.serial_connection:
                try:
                    self.serial_connection.close()
                except:
                    pass
                self.serial_connection = None
            return False
    
    def _initialize_modem(self) -> bool:
        """Initialize GSM modem with basic AT commands - simplified like working code"""
        try:
            if not self.serial_connection:
                return False
                
            # Clear buffers first
            self.serial_connection.reset_input_buffer()
            self.serial_connection.reset_output_buffer()
            time.sleep(1)
            
            # Test basic AT command
            self.serial_connection.write(b'AT\r')
            time.sleep(0.5)
            response = self.serial_connection.read_all()
            print(f"AT response: {response.decode('utf-8', errors='ignore')}")
            
            # Set text mode
            self.serial_connection.write(b'AT+CMGF=1\r')
            time.sleep(0.5)
            response = self.serial_connection.read_all()
            print(f"CMGF response: {response.decode('utf-8', errors='ignore')}")
            
            return True
        
        except Exception as e:
            print(f"Initialize modem error: {e}")
            return False
    
    def _send_at_command(self, command: str, timeout: int = 5) -> bool:
        """Send AT command and check for OK response"""
        try:
            with self.lock:
                if not self.serial_connection:
                    return False
                
                # Clear buffers
                self.serial_connection.reset_input_buffer()
                self.serial_connection.reset_output_buffer()
                
                # Send command
                self.serial_connection.write(f'{command}\r\n'.encode())
                
                # Read response
                start_time = time.time()
                response = ''
                
                while time.time() - start_time < timeout:
                    if self.serial_connection.in_waiting > 0:
                        data = self.serial_connection.read(self.serial_connection.in_waiting)
                        response += data.decode('utf-8', errors='ignore')
                        
                        if 'OK' in response:
                            return True
                        elif 'ERROR' in response:
                            return False
                    
                    time.sleep(0.1)
                
                return False
        
        except Exception:
            return False
    
    def _send_at_command_with_response(self, command: str, timeout: int = 10) -> str:
        """Send AT command and return full response"""
        try:
            with self.lock:
                if not self.serial_connection:
                    return ""
                
                # Clear buffers
                self.serial_connection.reset_input_buffer()
                self.serial_connection.reset_output_buffer()
                
                # Send command
                self.serial_connection.write(f'{command}\r\n'.encode())
                
                # Read response
                start_time = time.time()
                response = ''
                
                while time.time() - start_time < timeout:
                    if self.serial_connection.in_waiting > 0:
                        data = self.serial_connection.read(self.serial_connection.in_waiting)
                        response += data.decode('utf-8', errors='ignore')
                        
                        if 'OK' in response or 'ERROR' in response:
                            break
                    
                    time.sleep(0.1)
                
                return response
        
        except Exception:
            return ""
    
    def get_signal_strength(self) -> int:
        """Get signal strength percentage"""
        try:
            response = self._send_at_command_with_response('AT+CSQ')
            
            # Parse response like: +CSQ: 15,99
            match = re.search(r'\+CSQ:\s*(\d+),', response)
            if match:
                rssi = int(match.group(1))
                
                # Convert RSSI to percentage
                if rssi == 99:
                    return 0  # No signal
                elif rssi >= 31:
                    return 100
                else:
                    return int((rssi / 31) * 100)
            
            return 0
        
        except Exception:
            return 0
    
    def get_network_info(self) -> Dict[str, str]:
        """Get network information"""
        try:
            network_info = {}
            
            # Get network registration status
            response = self._send_at_command_with_response('AT+CREG?')
            if '+CREG:' in response:
                # Parse network registration
                match = re.search(r'\+CREG:\s*\d+,\s*(\d+)', response)
                if match:
                    status_code = match.group(1)
                    status_map = {
                        '0': 'Not registered',
                        '1': 'Registered (home)',
                        '2': 'Searching',
                        '3': 'Registration denied',
                        '4': 'Unknown',
                        '5': 'Registered (roaming)'
                    }
                    network_info['registration'] = status_map.get(status_code, 'Unknown')
            
            # Get operator information
            response = self._send_at_command_with_response('AT+COPS?')
            if '+COPS:' in response:
                match = re.search(r'\+COPS:\s*\d+,\d+,"([^"]*)"', response)
                if match:
                    network_info['operator'] = match.group(1)
            
            # Get SIM card status
            if self._send_at_command('AT+CPIN?'):
                response = self._send_at_command_with_response('AT+CPIN?')
                if '+CPIN:' in response:
                    if 'READY' in response:
                        network_info['sim_status'] = 'Ready'
                    elif 'SIM PIN' in response:
                        network_info['sim_status'] = 'PIN Required'
                    else:
                        network_info['sim_status'] = 'Not Ready'
            
            return network_info
        
        except Exception:
            return {}
    
    def get_sim_balance(self) -> Optional[str]:
        """Get SIM card balance (USSD query - may not work on all networks)"""
        try:
            # Common USSD codes for balance inquiry
            # This may vary by carrier
            ussd_codes = ['*124#', '*100#', '*101#', '*123#']
            
            for ussd_code in ussd_codes:
                try:
                    # Send USSD command
                    command = f'AT+CUSD=1,"{ussd_code}",15'
                    response = self._send_at_command_with_response(command, timeout=15)
                    
                    if '+CUSD:' in response:
                        # Parse USSD response
                        match = re.search(r'\+CUSD:\s*\d+,\s*"([^"]*)"', response)
                        if match:
                            balance_info = match.group(1)
                            # Decode if necessary (some responses might be encoded)
                            return balance_info
                
                except Exception:
                    continue
            
            return None
        
        except Exception:
            return None
    
    def send_sms(self, recipient: str, message: str) -> bool:
        """Send regular SMS"""
        try:
            if not self.connected or not self.serial_connection:
                return False
            
            # Split long messages
            message_parts = self._split_long_message(message)
            
            for part in message_parts:
                if not self._send_single_sms(recipient, part):
                    return False
                time.sleep(1)  # Delay between parts
            
            return True
        
        except Exception:
            return False
    
    def send_flash_sms(self, recipient: str, message: str) -> bool:
        """Send flash SMS"""
        try:
            if not self.connected or not self.serial_connection:
                return False
            
            # Split long messages for flash SMS too
            message_parts = self._split_long_message(message)
            
            for part in message_parts:
                if not self._send_single_flash_sms(recipient, part):
                    return False
                time.sleep(1)  # Delay between parts
            
            return True
        
        except Exception:
            return False
    
    def _send_single_sms(self, recipient: str, message: str) -> bool:
        """Send a single SMS message using the exact method from user's working code"""
        try:
            if not self.serial_connection:
                return False
                
            # Set character set (from user's working code)
            self.serial_connection.write(b'AT+CSCS="GSM"\r')
            time.sleep(1)
            response = self.serial_connection.read_all().decode(errors='ignore')
            print(f"CSCS response: {response}")
            
            # Set normal SMS parameters (Message Class 1/Default)
            self.serial_connection.write(b'AT+CSMP=17,167,0,0\r')
            time.sleep(0.3)
            
            # Send recipient command (from user's working code)
            cmd = f'AT+CMGS="{recipient}"\r'
            self.serial_connection.write(cmd.encode())
            time.sleep(2)  # User's code uses 2 seconds
            
            # Send message + carriage return (user's code adds \r)
            self.serial_connection.write(message.encode(errors='ignore'))
            self.serial_connection.write(b"\r")  # Important: carriage return
            time.sleep(1)
            
            # Send Ctrl+Z (from user's working code)
            self.serial_connection.write(bytes([26]))  # CTRL+Z
            time.sleep(5)  # User's code waits 5 seconds
            
            # Read response (from user's working code)
            response = self.serial_connection.read_all().decode(errors="ignore")
            print(f"CMGS Response: {response}")
            
            # Check for success (from user's working code)
            return "+CMGS" in response or "OK" in response
        
        except Exception as e:
            print(f"SMS send error: {e}")
            return False
    
    def _send_single_flash_sms(self, recipient: str, message: str) -> bool:
        """Send a single flash SMS message using text mode"""
        try:
            if not self.serial_connection:
                return False
            
            # Set text mode
            self.serial_connection.write(b'AT+CMGF=1\r')
            time.sleep(0.5)
            response = self.serial_connection.read_all()
            print(f"CMGF response: {response.decode('utf-8', errors='ignore')}")
            
            # Set flash SMS parameters (Message Class 0)
            self.serial_connection.write(b'AT+CSMP=17,167,0,16\r')
            time.sleep(0.3)
            response = self.serial_connection.read_all()
            print(f"CSMP response: {response.decode('utf-8', errors='ignore')}")
            
            # Set character set
            self.serial_connection.write(b'AT+CSCS="GSM"\r')
            time.sleep(1)
            response = self.serial_connection.read_all().decode(errors='ignore')
            print(f"CSCS response: {response}")
            
            # Send recipient command
            cmd = f'AT+CMGS="{recipient}"\r'
            self.serial_connection.write(cmd.encode())
            time.sleep(2)
            
            # Send message + carriage return
            self.serial_connection.write(message.encode(errors='ignore'))
            self.serial_connection.write(b"\r")
            time.sleep(1)
            
            # Send Ctrl+Z
            self.serial_connection.write(bytes([26]))
            time.sleep(5)
            
            # Read response
            response = self.serial_connection.read_all().decode(errors="ignore")
            print(f"Flash CMGS Response: {response}")
            
            # Check for success
            return "+CMGS" in response or "OK" in response
        
        except Exception as e:
            print(f"Flash SMS send error: {e}")
            return False
    
    def _create_flash_sms_pdu(self, recipient: str, message: str) -> str:
        """Create PDU for flash SMS"""
        try:
            # Remove + from international numbers
            if recipient.startswith('+'):
                recipient = recipient[1:]
            
            # Pad recipient to even length
            if len(recipient) % 2:
                recipient += 'F'
            
            # Swap digits in pairs for PDU format
            swapped_recipient = ''
            for i in range(0, len(recipient), 2):
                swapped_recipient += recipient[i+1] + recipient[i]
            
            # Convert message to hexadecimal
            message_hex = message.encode('utf-8').hex().upper()
            message_length = len(message)
            
            # Build PDU
            # SMSC length (using default)
            smsc = '00'
            
            # PDU type (Flash SMS = 0x10, plus other flags)
            pdu_type = '10'
            
            # Message reference
            msg_ref = '00'
            
            # Destination address length
            dest_length = f'{len(recipient.replace("F", "")):02X}'
            
            # Destination address type (international = 91, national = 81)
            dest_type = '91'
            
            # Protocol identifier
            pid = '00'
            
            # Data coding scheme (Flash SMS class 0)
            dcs = '10'
            
            # User data length
            udl = f'{message_length:02X}'
            
            # Combine all parts
            pdu = smsc + pdu_type + msg_ref + dest_length + dest_type + swapped_recipient + pid + dcs + udl + message_hex
            
            return pdu
        
        except Exception:
            return ""
    
    def _split_long_message(self, message: str) -> List[str]:
        """Split long messages into parts"""
        if len(message) <= 160:
            return [message]
        
        # For concatenated SMS, each part can be 153 characters
        parts = []
        max_length = 153
        
        for i in range(0, len(message), max_length):
            parts.append(message[i:i + max_length])
        
        return parts
    
    def disconnect(self):
        """Disconnect from GSM modem"""
        try:
            if self.serial_connection:
                self.serial_connection.close()
                self.serial_connection = None
            self.connected = False
            self.port = None
        except Exception:
            pass
    
    def __del__(self):
        """Cleanup on object destruction"""
        self.disconnect()
