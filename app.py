import streamlit as st
import pandas as pd
import io
import threading
import time
from datetime import datetime, timedelta
from gsm_modem import GSMModem
from sms_scheduler import SMSScheduler
from utils import count_sms_parts, validate_phone_number, format_phone_number
from database import db_manager
from enhanced_sms_handler import EnhancedSMSHandler

# Initialize session state
if 'modem' not in st.session_state:
    st.session_state.modem = None
if 'enhanced_sms_handler' not in st.session_state:
    st.session_state.enhanced_sms_handler = None
if 'scheduler' not in st.session_state:
    st.session_state.scheduler = SMSScheduler()
if 'contacts' not in st.session_state:
    # Load contacts from database
    st.session_state.contacts = []
    try:
        db_contacts = db_manager.get_contacts()
        st.session_state.contacts = [{
            'id': c['id'],
            'name': c['name'],
            'phone': c['phone'],
            'email': c['email'] or '',
            'group_id': c['group_id']
        } for c in db_contacts]
    except Exception as e:
        st.session_state.contacts = []
if 'modem_status' not in st.session_state:
    st.session_state.modem_status = "Disconnected"
if 'signal_strength' not in st.session_state:
    st.session_state.signal_strength = 0

def initialize_modem():
    """Initialize GSM modem connection"""
    try:
        if st.session_state.modem is None:
            st.session_state.modem = GSMModem()
        
        if st.session_state.modem.connect():
            st.session_state.modem_status = "Connected"
            st.session_state.signal_strength = st.session_state.modem.get_signal_strength()
            # Initialize enhanced SMS handler
            st.session_state.enhanced_sms_handler = EnhancedSMSHandler(st.session_state.modem)
            st.success("GSM Modem connected successfully!")
            return True
        else:
            st.session_state.modem_status = "Connection Failed"
            st.error("Failed to connect to GSM modem. Please check connection.")
            return False
    except Exception as e:
        st.session_state.modem_status = f"Error: {str(e)}"
        st.error(f"Error initializing modem: {str(e)}")
        return False

def display_modem_status():
    """Display modem status and port selection in sidebar"""
    st.sidebar.header("📱 Modem Status")
    
    status_color = {
        "Connected": "🟢",
        "Disconnected": "🔴",
        "Connection Failed": "🟡"
    }
    
    color = status_color.get(st.session_state.modem_status, "🔴")
    st.sidebar.write(f"{color} **Status:** {st.session_state.modem_status}")
    
    # Port Selection Section
    st.sidebar.subheader("🔌 Port Selection")
    
    # Initialize modem if not already done
    if st.session_state.modem is None:
        st.session_state.modem = GSMModem()
    
    # Scan ports button
    if st.sidebar.button("🔍 Scan Ports"):
        st.session_state.available_ports = st.session_state.modem.get_all_ports()
        st.rerun()
    
    # Port selection dropdown
    if 'available_ports' in st.session_state and st.session_state.available_ports:
        port_options = []
        port_mapping = {}
        
        for port_info in st.session_state.available_ports:
            display_name = f"{port_info['device']} - {port_info['description']}"
            port_options.append(display_name)
            port_mapping[display_name] = port_info['device']
        
        selected_port_display = st.sidebar.selectbox(
            "📋 Select Port:",
            options=port_options,
            key="selected_port"
        )
        
        selected_port = port_mapping.get(selected_port_display)
        
        # Connect button
        if st.sidebar.button("🔗 Connect to Selected Port"):
            if selected_port:
                try:
                    with st.spinner(f"Connecting to {selected_port}..."):
                        if st.session_state.modem.connect_to_port(selected_port):
                            st.session_state.modem_status = "Connected"
                            st.session_state.signal_strength = st.session_state.modem.get_signal_strength()
                            # Initialize enhanced SMS handler
                            st.session_state.enhanced_sms_handler = EnhancedSMSHandler(st.session_state.modem)
                            st.sidebar.success(f"✅ Connected to {selected_port}")
                        else:
                            st.session_state.modem_status = "Connection Failed"
                            st.sidebar.error(f"❌ Failed to connect to {selected_port}")
                except Exception as e:
                    st.session_state.modem_status = f"Error: {str(e)}"
                    st.sidebar.error(f"❌ Connection error: {str(e)}")
                st.rerun()
    else:
        st.sidebar.info("Click 'Scan Ports' to find available COM ports")
    
    # Show connection details if connected
    if st.session_state.modem_status == "Connected" and st.session_state.modem:
        st.sidebar.write(f"🔌 **Port:** {st.session_state.modem.port}")
        st.sidebar.write(f"📶 **Signal:** {st.session_state.signal_strength}%")
        
        # Disconnect button
        if st.sidebar.button("🔌 Disconnect"):
            st.session_state.modem.disconnect()
            st.session_state.modem_status = "Disconnected"
            st.session_state.signal_strength = 0
            st.rerun()
        
        # Network Information Section
        st.sidebar.subheader("🌐 Network Info")
        
        if st.sidebar.button("🔍 Get Network Info"):
            try:
                network_info = st.session_state.modem.get_network_info()
                if network_info:
                    for key, value in network_info.items():
                        if key == 'registration':
                            st.sidebar.write(f"📡 **Registration:** {value}")
                        elif key == 'operator':
                            st.sidebar.write(f"📞 **Operator:** {value}")
                        elif key == 'sim_status':
                            st.sidebar.write(f"💳 **SIM Status:** {value}")
                else:
                    st.sidebar.warning("Could not retrieve network info")
            except Exception as e:
                st.sidebar.error(f"Network info error: {str(e)}")
        
        # SIM Balance Section
        st.sidebar.subheader("💰 SIM Balance")
        if st.sidebar.button("💳 Check Balance"):
            with st.spinner("Checking balance..."):
                try:
                    balance = st.session_state.modem.get_sim_balance()
                    if balance:
                        st.sidebar.success(f"💰 **Balance:** {balance}")
                    else:
                        st.sidebar.warning("Balance check not available or failed")
                except Exception as e:
                    st.sidebar.error(f"Balance error: {str(e)}")

def flash_sms_tab():
    """Flash SMS sending interface"""
    st.header("⚡ Flash SMS")
    st.info("Flash SMS appears directly on the recipient's screen without saving to inbox")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        recipient = st.text_input("📞 Recipient Number", placeholder="+1234567890")
        
        message = st.text_area(
            "💬 Message", 
            placeholder="Enter your flash SMS message...",
            height=150,
            help="Flash SMS will appear directly on screen"
        )
        
        # Character counter
        if message:
            char_count = len(message)
            sms_count = count_sms_parts(message)
            st.write(f"📊 Characters: {char_count} | SMS Parts: {sms_count}")
        
        send_now = st.checkbox("📤 Send Immediately", value=True)
        
        schedule_date = None
        schedule_time = None
        if not send_now:
            st.subheader("⏰ Schedule Delivery")
            col_date, col_time = st.columns(2)
            with col_date:
                schedule_date = st.date_input("📅 Date", min_value=datetime.now().date())
            with col_time:
                schedule_time = st.time_input("🕐 Time", value=datetime.now().time())
    
    with col2:
        st.subheader("📋 Quick Info")
        st.write("**Flash SMS Features:**")
        st.write("• Immediate display")
        st.write("• No inbox storage")
        st.write("• High priority")
        st.write("• Emergency alerts")
    
    if st.button("⚡ Send Flash SMS", type="primary"):
        if not recipient or not message:
            st.error("Please fill in all required fields")
            return
        
        if not validate_phone_number(recipient):
            st.error("Please enter a valid phone number")
            return
        
        if st.session_state.modem_status != "Connected":
            st.error("GSM modem not connected. Please connect first.")
            return
        
        try:
            recipient_formatted = format_phone_number(recipient)
            
            if send_now:
                if st.session_state.enhanced_sms_handler:
                    result = st.session_state.enhanced_sms_handler.send_sms_with_logging(
                        recipient_formatted, message, 'flash'
                    )
                    if result['success']:
                        st.success(f"✅ Flash SMS sent to {recipient_formatted} (Message ID: {result['message_id']})")
                    else:
                        st.error(f"❌ Failed to send Flash SMS: {result.get('error', 'Unknown error')}")
                else:
                    st.error("Enhanced SMS handler not initialized. Please connect to modem first.")
            else:
                if schedule_date is None or schedule_time is None:
                    st.error("Please select both date and time for scheduling")
                    return
                
                schedule_datetime = datetime.combine(schedule_date, schedule_time)
                if schedule_datetime <= datetime.now():
                    st.error("Scheduled time must be in the future")
                    return
                
                st.session_state.scheduler.schedule_flash_sms(
                    recipient_formatted, message, schedule_datetime
                )
                st.success(f"⏰ Flash SMS scheduled for {schedule_datetime.strftime('%Y-%m-%d %H:%M')}")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")

def bulk_sms_tab():
    """Bulk SMS sending interface"""
    st.header("📢 Bulk SMS")
    
    # Contact management section
    st.subheader("👥 Contact Management")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # CSV Upload
        st.write("**📁 Import Contacts from CSV**")
        uploaded_file = st.file_uploader(
            "Choose CSV file", 
            type=['csv'],
            help="CSV should have columns: Name, Phone, Email (optional)"
        )
        
        if uploaded_file is not None:
            try:
                df = pd.read_csv(uploaded_file)
                st.write("📋 Preview:")
                st.dataframe(df.head())
                
                if st.button("📥 Import Contacts"):
                    # Validate and import contacts
                    imported_count = 0
                    for _, row in df.iterrows():
                        phone_value = row.get('Phone')
                        if phone_value is not None and pd.notna(phone_value):
                            phone = str(phone_value).strip()
                            if validate_phone_number(phone):
                                formatted_phone = format_phone_number(phone)
                                name = str(row.get('Name', 'Unknown'))
                                email = str(row.get('Email', ''))
                                
                                # Check if contact already exists in database
                                existing_contacts = db_manager.get_contacts()
                                contact_exists = any(c['phone'] == formatted_phone for c in existing_contacts)
                                
                                if not contact_exists:
                                    # Save to database
                                    try:
                                        db_contact = db_manager.create_contact(
                                            name=name,
                                            phone=formatted_phone,
                                            email=email
                                        )
                                        
                                        # Add to session state
                                        contact = {
                                            'id': db_contact['id'],
                                            'name': name,
                                            'phone': formatted_phone,
                                            'email': email,
                                            'group_id': None
                                        }
                                        st.session_state.contacts.append(contact)
                                        imported_count += 1
                                    except Exception as e:
                                        st.warning(f"Failed to import {name}: {str(e)}")
                    
                    st.success(f"✅ Imported {imported_count} contacts to database")
                    st.rerun()
            
            except Exception as e:
                st.error(f"Error reading CSV: {str(e)}")
        
        # Manual contact addition
        st.write("**✏️ Add Contact Manually**")
        col_name, col_phone = st.columns(2)
        with col_name:
            contact_name = st.text_input("👤 Name", key="manual_name")
        with col_phone:
            contact_phone = st.text_input("📞 Phone", key="manual_phone")
        
        if st.button("➕ Add Contact"):
            if contact_name and contact_phone:
                if validate_phone_number(contact_phone):
                    formatted_phone = format_phone_number(contact_phone)
                    
                    # Check if contact already exists
                    existing_contacts = db_manager.get_contacts()
                    contact_exists = any(c['phone'] == formatted_phone for c in existing_contacts)
                    
                    if not contact_exists:
                        try:
                            # Save to database
                            db_contact = db_manager.create_contact(
                                name=contact_name,
                                phone=formatted_phone,
                                email=''
                            )
                            
                            # Add to session state
                            contact = {
                                'id': db_contact['id'],
                                'name': contact_name,
                                'phone': formatted_phone,
                                'email': '',
                                'group_id': None
                            }
                            st.session_state.contacts.append(contact)
                            st.success(f"Added {contact_name} to database")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to add contact: {str(e)}")
                    else:
                        st.warning("Contact with this phone number already exists")
                else:
                    st.error("Invalid phone number")
            else:
                st.error("Please fill in name and phone")
    
    with col2:
        st.subheader("📊 Contact Stats")
        st.metric("Total Contacts", len(st.session_state.contacts))
        
        # Contact Groups Management
        st.subheader("👥 Contact Groups")
        
        # Create new group
        new_group_name = st.text_input("Create Group", placeholder="e.g., VIP Customers")
        if st.button("➕ Create Group"):
            if new_group_name:
                try:
                    db_manager.create_contact_group(
                        name=new_group_name,
                        description=f"Group created for {new_group_name}"
                    )
                    st.success(f"Created group: {new_group_name}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to create group: {str(e)}")
            else:
                st.error("Please enter a group name")
        
        # Display existing groups
        try:
            groups = db_manager.get_contact_groups()
            if groups:
                group_names = [g['name'] for g in groups]
                selected_group = st.selectbox("View Group", ["All Contacts"] + group_names)
                
                if selected_group != "All Contacts":
                    # Filter contacts by group
                    group_id = next((g['id'] for g in groups if g['name'] == selected_group), None)
                    if group_id:
                        group_contacts = [c for c in st.session_state.contacts if c.get('group_id') == group_id]
                        st.metric("Contacts in Group", len(group_contacts))
        except:
            st.info("No groups created yet")
        
        if st.button("🗑️ Clear All Contacts"):
            try:
                # Clear from database (this would need to be implemented in db_manager)
                st.session_state.contacts = []
                st.success("All contacts cleared")
                st.rerun()
            except:
                st.warning("Could not clear contacts from database")
    
    # Display contacts
    if st.session_state.contacts:
        st.subheader("📋 Contact List")
        
        # Contact management actions
        col_assign, col_display = st.columns([1, 2])
        
        with col_assign:
            st.write("**👥 Assign to Group**")
            # Get available groups for assignment
            try:
                available_groups = db_manager.get_contact_groups()
                if available_groups:
                    contact_options = [f"{c['name']} ({c['phone']})" for c in st.session_state.contacts]
                    selected_contact_idx = st.selectbox("Select Contact", range(len(contact_options)), format_func=lambda x: contact_options[x], key="contact_assign")
                    
                    group_options = ["No Group"] + [g['name'] for g in available_groups]
                    selected_group = st.selectbox("Assign to Group", group_options, key="group_assign")
                    
                    if st.button("📝 Update Assignment"):
                        contact_to_update = st.session_state.contacts[selected_contact_idx]
                        group_id = None
                        if selected_group != "No Group":
                            group_id = next((g['id'] for g in available_groups if g['name'] == selected_group), None)
                        
                        # Update in database
                        try:
                            db_manager.update_contact(contact_to_update['id'], group_id=group_id)
                            # Update in session state
                            st.session_state.contacts[selected_contact_idx]['group_id'] = group_id
                            st.success(f"✅ Updated {contact_to_update['name']} assignment")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to update assignment: {str(e)}")
                else:
                    st.info("Create groups first to assign contacts")
            except:
                st.warning("Error loading groups")
        
        with col_display:
            contacts_df = pd.DataFrame(st.session_state.contacts)
            # Add group names to display
            if 'group_id' in contacts_df.columns:
                try:
                    groups = db_manager.get_contact_groups()
                    group_map = {g['id']: g['name'] for g in groups}
                    contacts_df['Group'] = contacts_df['group_id'].map(lambda x: group_map.get(x, 'No Group'))
                except:
                    contacts_df['Group'] = 'No Group'
            st.dataframe(contacts_df, width='stretch')
        
        # Bulk message section
        st.subheader("📤 Send Bulk SMS")
        
        # Group selection for bulk messaging
        col_group, col_message = st.columns([1, 2])
        
        # Initialize default values
        selected_bulk_group = "All Contacts"
        target_contacts = st.session_state.contacts
        
        with col_group:
            st.write("**👥 Send to Group**")
            try:
                available_groups = db_manager.get_contact_groups()
                group_options = ["All Contacts"] + [g['name'] for g in available_groups] if available_groups else ["All Contacts"]
                selected_bulk_group = st.selectbox("Select Recipients", group_options, key="bulk_group_select")
                
                # Filter contacts based on selected group
                if selected_bulk_group == "All Contacts":
                    target_contacts = st.session_state.contacts
                else:
                    group_id = next((g['id'] for g in available_groups if g['name'] == selected_bulk_group), None)
                    target_contacts = [c for c in st.session_state.contacts if c.get('group_id') == group_id]
                
                st.metric("Recipients", len(target_contacts))
                
                if len(target_contacts) == 0:
                    st.warning("No contacts in selected group")
                    
            except:
                target_contacts = st.session_state.contacts
                st.metric("Recipients", len(target_contacts))
        
        with col_message:
            message = st.text_area(
                f"💬 Message for {selected_bulk_group}",
                placeholder="Enter your bulk SMS message...",
                height=120
            )
            
            if message:
                char_count = len(message)
                sms_count = count_sms_parts(message)
                total_parts = sms_count * len(target_contacts)
                st.write(f"📊 Characters: {char_count} | SMS Parts per contact: {sms_count} | Total SMS parts: {total_parts}")
        
        col1, col2 = st.columns(2)
        with col1:
            send_now = st.checkbox("📤 Send Immediately", value=True, key="bulk_send_now")
        with col2:
            flash_mode = st.checkbox("⚡ Send as Flash SMS", value=False, key="bulk_flash_mode", help="Flash SMS appears directly on recipient's screen without saving to inbox")
        
        bulk_schedule_date = None
        bulk_schedule_time = None
        if not send_now:
            col_date, col_time = st.columns(2)
            with col_date:
                bulk_schedule_date = st.date_input("📅 Date", min_value=datetime.now().date(), key="bulk_date")
            with col_time:
                bulk_schedule_time = st.time_input("🕐 Time", value=datetime.now().time(), key="bulk_time")
        
        if st.button("📢 Send Bulk SMS", type="primary"):
            if not message:
                st.error("Please enter a message")
                return
            
            if len(target_contacts) == 0:
                st.error("No contacts available to send messages to.")
                return
            
            if st.session_state.modem_status != "Connected":
                st.error("GSM modem not connected. Please connect first.")
                return
            
            try:
                if send_now:
                    if st.session_state.enhanced_sms_handler:
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        # Determine message type based on flash mode
                        message_type = 'flash' if flash_mode else 'bulk'
                        
                        # Use enhanced bulk SMS sending with database logging
                        results = st.session_state.enhanced_sms_handler.send_bulk_sms_with_logging(
                            target_contacts, message, message_type
                        )
                        
                        # Update progress bar to completion
                        progress_bar.progress(1.0)
                        status_text.text("✅ Bulk SMS sending completed")
                        
                        # Show detailed results
                        message_type_display = "Flash SMS" if flash_mode else "Bulk SMS"
                        st.success(f"✅ Sent {results['sent']}/{results['total']} {message_type_display} messages successfully")
                        
                        if results['failed'] > 0:
                            st.warning(f"⚠️ {results['failed']} messages failed. Check Analytics tab for details.")
                        
                        # Show summary of results in an expander
                        with st.expander("📋 View Detailed Results"):
                            for result in results['results']:
                                status_icon = "✅" if result['success'] else "❌"
                                st.write(f"{status_icon} {result['name']} ({result['phone']}) - Message ID: {result.get('message_id', 'N/A')}")
                                if not result['success'] and result.get('error'):
                                    st.error(f"   Error: {result['error']}")
                    else:
                        st.error("Enhanced SMS handler not initialized. Please connect to modem first.")
                
                else:
                    if bulk_schedule_date is None or bulk_schedule_time is None:
                        st.error("Please select both date and time for scheduling")
                        return
                    
                    schedule_datetime = datetime.combine(bulk_schedule_date, bulk_schedule_time)
                    if schedule_datetime <= datetime.now():
                        st.error("Scheduled time must be in the future")
                        return
                    
                    for contact in target_contacts:
                        if flash_mode:
                            st.session_state.scheduler.schedule_flash_sms(
                                contact['phone'], message, schedule_datetime
                            )
                        else:
                            st.session_state.scheduler.schedule_sms(
                                contact['phone'], message, schedule_datetime
                            )
                    
                    message_type_display = "Flash SMS" if flash_mode else "SMS"
                    st.success(f"⏰ Bulk {message_type_display} scheduled for {schedule_datetime.strftime('%Y-%m-%d %H:%M')}")
            
            except Exception as e:
                st.error(f"Error sending bulk SMS: {str(e)}")
    
    else:
        st.info("📝 No contacts available. Please import or add contacts first.")

def regular_sms_tab():
    """Regular SMS sending interface"""
    st.header("📱 Regular SMS")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        recipient = st.text_input("📞 Recipient Number", placeholder="+1234567890", key="regular_recipient")
        
        message = st.text_area(
            "💬 Message",
            placeholder="Enter your SMS message...",
            height=150,
            key="regular_message"
        )
        
        if message:
            char_count = len(message)
            sms_count = count_sms_parts(message)
            st.write(f"📊 Characters: {char_count} | SMS Parts: {sms_count}")
            
            if sms_count > 1:
                st.info(f"ℹ️ Long message will be split into {sms_count} parts")
        
        send_now = st.checkbox("📤 Send Immediately", value=True, key="regular_send_now")
        
        schedule_date = None
        schedule_time = None
        if not send_now:
            st.subheader("⏰ Schedule Delivery")
            col_date, col_time = st.columns(2)
            with col_date:
                schedule_date = st.date_input("📅 Date", min_value=datetime.now().date(), key="regular_date")
            with col_time:
                schedule_time = st.time_input("🕐 Time", value=datetime.now().time(), key="regular_time")
    
    with col2:
        st.subheader("📋 SMS Info")
        st.write("**Character Limits:**")
        st.write("• Single SMS: 160 chars")
        st.write("• Multi-part: 153 chars each")
        st.write("• Auto-split enabled")
    
    if st.button("📱 Send SMS", type="primary", key="send_regular"):
        if not recipient or not message:
            st.error("Please fill in all required fields")
            return
        
        if not validate_phone_number(recipient):
            st.error("Please enter a valid phone number")
            return
        
        if st.session_state.modem_status != "Connected":
            st.error("GSM modem not connected. Please connect first.")
            return
        
        try:
            recipient_formatted = format_phone_number(recipient)
            
            if send_now:
                if st.session_state.enhanced_sms_handler:
                    result = st.session_state.enhanced_sms_handler.send_sms_with_logging(
                        recipient_formatted, message, 'regular'
                    )
                    if result['success']:
                        st.success(f"✅ SMS sent to {recipient_formatted} (Message ID: {result['message_id']})")
                        if result['parts'] > 1:
                            st.info(f"📱 Message was split into {result['parts']} parts")
                    else:
                        st.error(f"❌ Failed to send SMS: {result.get('error', 'Unknown error')}")
                else:
                    st.error("Enhanced SMS handler not initialized. Please connect to modem first.")
            else:
                if schedule_date is None or schedule_time is None:
                    st.error("Please select both date and time for scheduling")
                    return
                
                schedule_datetime = datetime.combine(schedule_date, schedule_time)
                if schedule_datetime <= datetime.now():
                    st.error("Scheduled time must be in the future")
                    return
                
                st.session_state.scheduler.schedule_sms(
                    recipient_formatted, message, schedule_datetime
                )
                st.success(f"⏰ SMS scheduled for {schedule_datetime.strftime('%Y-%m-%d %H:%M')}")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")

def scheduled_messages_tab():
    """View and manage scheduled messages"""
    st.header("⏰ Scheduled Messages")
    
    scheduled_messages = st.session_state.scheduler.get_scheduled_messages()
    
    if scheduled_messages:
        # Display scheduled messages
        for i, msg in enumerate(scheduled_messages):
            with st.expander(f"📅 {msg['datetime'].strftime('%Y-%m-%d %H:%M')} - {msg['recipient']}"):
                st.write(f"**Recipient:** {msg['recipient']}")
                st.write(f"**Message:** {msg['message'][:100]}{'...' if len(msg['message']) > 100 else ''}")
                st.write(f"**Type:** {'Flash SMS' if msg['flash'] else 'Regular SMS'}")
                st.write(f"**Scheduled for:** {msg['datetime'].strftime('%Y-%m-%d %H:%M:%S')}")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"🗑️ Cancel", key=f"cancel_{i}"):
                        st.session_state.scheduler.cancel_message(i)
                        st.success("Message cancelled")
                        st.rerun()
                
                with col2:
                    if st.button(f"📤 Send Now", key=f"send_now_{i}"):
                        if st.session_state.modem_status != "Connected":
                            st.error("GSM modem not connected")
                        else:
                            try:
                                if msg['flash']:
                                    success = st.session_state.modem.send_flash_sms(msg['recipient'], msg['message'])
                                else:
                                    success = st.session_state.modem.send_sms(msg['recipient'], msg['message'])
                                
                                if success:
                                    st.session_state.scheduler.cancel_message(i)
                                    st.success("Message sent successfully")
                                    st.rerun()
                                else:
                                    st.error("Failed to send message")
                            except Exception as e:
                                st.error(f"Error: {str(e)}")
        
        # Clear all scheduled messages
        if st.button("🗑️ Clear All Scheduled Messages"):
            st.session_state.scheduler.clear_all()
            st.success("All scheduled messages cleared")
            st.rerun()
    
    else:
        st.info("📝 No scheduled messages")
    
    # Scheduler status
    st.subheader("🔄 Scheduler Status")
    if st.session_state.scheduler.is_running():
        st.success("✅ Scheduler is running")
        if st.button("⏸️ Stop Scheduler"):
            st.session_state.scheduler.stop()
            st.warning("Scheduler stopped")
            st.rerun()
    else:
        st.warning("⏸️ Scheduler is stopped")
        if st.button("▶️ Start Scheduler"):
            st.session_state.scheduler.start()
            st.success("Scheduler started")
            st.rerun()

def analytics_tab():
    """SMS Analytics and Statistics Dashboard"""
    st.header("📊 SMS Analytics & Message History")
    
    try:
        # Get statistics from database
        stats = db_manager.get_sms_statistics()
        
        # Display key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Messages", stats['total_messages'])
        with col2:
            st.metric("Successfully Sent", stats['sent_messages'], 
                     delta=f"{stats['success_rate']:.1f}% success rate")
        with col3:
            st.metric("Failed Messages", stats['failed_messages'])
        with col4:
            st.metric("Today's Messages", stats['today_messages'], 
                     delta=f"{stats['today_sent']} sent today")
        
        # Additional stats
        col5, col6 = st.columns(2)
        with col5:
            st.metric("Total Contacts", stats['total_contacts'])
        with col6:
            st.metric("SMS Templates", stats['total_templates'])
        
        st.markdown("---")
        
        # Message history section
        st.subheader("📋 Recent Message History")
        
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            status_filter = st.selectbox(
                "Filter by Status", 
                options=['All', 'sent', 'failed', 'pending'],
                key="status_filter"
            )
        with col2:
            limit = st.number_input("Number of messages", min_value=10, max_value=2000, value=50)
        
        # Get message history
        if status_filter == 'All':
            messages = db_manager.get_sms_history(limit=int(limit))
        else:
            messages = db_manager.get_sms_history(limit=int(limit), status=status_filter)
        
        if messages:
            # Create a dataframe for display
            message_data = []
            for msg in messages:
                message_data.append({
                    'ID': msg['id'],
                    'Recipient': msg['recipient_phone'],
                    'Contact': msg['contact_name'] if msg['contact_name'] else 'Unknown',
                    'Message': msg['message_content'][:50] + '...' if len(msg['message_content']) > 50 else msg['message_content'],
                    'Type': msg['message_type'].title(),
                    'Status': msg['status'].title(),
                    'Parts': msg['sms_parts'],
                    'Sent At': msg['sent_at'].strftime('%Y-%m-%d %H:%M') if msg['sent_at'] else 'Not sent',
                    'Created': msg['created_at'].strftime('%Y-%m-%d %H:%M'),
                    'Retries': msg['retry_count']
                })
            
            df = pd.DataFrame(message_data)
            st.dataframe(df, width='stretch')
            
            # Retry failed messages button
            if st.session_state.enhanced_sms_handler and stats['failed_messages'] > 0:
                if st.button("🔄 Retry Failed Messages"):
                    with st.spinner("Retrying failed messages..."):
                        retry_results = st.session_state.enhanced_sms_handler.retry_failed_messages()
                        
                        if retry_results['successful_retries'] > 0:
                            st.success(f"✅ Successfully retried {retry_results['successful_retries']} messages")
                        if retry_results['still_failed'] > 0:
                            st.warning(f"⚠️ {retry_results['still_failed']} messages still failed")
                        
                        st.rerun()
        else:
            st.info("📝 No message history available")
    
    except Exception as e:
        st.error(f"Error loading analytics: {str(e)}")

def templates_tab():
    """SMS Templates Management"""
    st.header("📋 SMS Templates Library")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("➕ Create New Template")
        
        template_name = st.text_input("📝 Template Name", placeholder="e.g., Welcome Message")
        template_description = st.text_input("📄 Description", placeholder="Brief description of this template")
        template_content = st.text_area(
            "💬 Template Content", 
            placeholder="Enter your template message...",
            height=100
        )
        
        if template_content:
            char_count = len(template_content)
            sms_count = count_sms_parts(template_content)
            st.write(f"📊 Characters: {char_count} | SMS Parts: {sms_count}")
        
        if st.button("💾 Save Template"):
            if template_name and template_content:
                try:
                    db_manager.create_sms_template(
                        name=template_name,
                        content=template_content,
                        description=template_description
                    )
                    st.success(f"✅ Template '{template_name}' saved successfully")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to save template: {str(e)}")
            else:
                st.error("Please fill in template name and content")
    
    with col2:
        st.subheader("📊 Template Stats")
        try:
            templates = db_manager.get_sms_templates()
            st.metric("Total Templates", len(templates))
            if templates:
                most_used = max(templates, key=lambda t: t['usage_count'])
                st.metric("Most Used", most_used['name'], delta=f"{most_used['usage_count']} times")
        except:
            st.metric("Total Templates", 0)
    
    st.markdown("---")
    
    # Display existing templates
    st.subheader("📚 Existing Templates")
    
    try:
        templates = db_manager.get_sms_templates()
        
        if templates:
            for template in templates:
                with st.expander(f"📋 {template['name']} (Used {template['usage_count']} times)"):
                    st.write(f"**Description:** {template['description'] or 'No description'}")
                    st.write(f"**Content:**")
                    st.code(template['content'])
                    st.write(f"**Created:** {template['created_at'].strftime('%Y-%m-%d %H:%M')}")
                    st.write(f"**Characters:** {len(template['content'])} | **SMS Parts:** {count_sms_parts(template['content'])}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"📋 Use Template", key=f"use_{template['id']}"):
                           # Mark template as used
                            db_manager.use_sms_template(template['id'])
                            # Copy content to clipboard (show instruction)
                            st.success("Template marked as used! Copy the content above to use in SMS tabs.")
                    
                    with col2:
                        if st.button(f"🗑️ Delete", key=f"delete_{template['id']}"):
                            # Note: Would need to implement delete in db_manager
                            st.warning("Delete functionality not implemented yet")
        else:
            st.info("📝 No templates created yet. Create your first template above.")
    
    except Exception as e:
        st.error(f"Error loading templates: {str(e)}")

def main():
    """Main application"""
    st.set_page_config(
        page_title="SMS Gateway",
        page_icon="📱",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    st.title("📱 SMS Gateway Application")
    st.markdown("---")
    
    # Sidebar for modem status
    display_modem_status()
    
    # Initialize modem if not connected
    if st.session_state.modem_status == "Disconnected":
        if st.sidebar.button("🔌 Connect GSM Modem"):
            initialize_modem()
            st.rerun()
    
    # Main tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "⚡ Flash SMS", "📢 Bulk SMS", "📱 Regular SMS", 
        "⏰ Scheduled", "📊 Analytics", "📋 Templates"
    ])
    
    with tab1:
        flash_sms_tab()
    
    with tab2:
        bulk_sms_tab()
    
    with tab3:
        regular_sms_tab()
    
    with tab4:
        scheduled_messages_tab()
    
    with tab5:
        analytics_tab()
    
    with tab6:
        templates_tab()
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<div style='text-align: center; color: #666; padding: 10px;'>"
        "📱 SMS Gateway Application | Built with Streamlit & Python"
        "</div>",
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
