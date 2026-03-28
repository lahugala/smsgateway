# SMS Gateway Application

## Overview

This is a Streamlit-based SMS Gateway application that provides a web interface for sending SMS messages through GSM modems. The system supports both regular and flash SMS messaging, contact management, message scheduling, and comprehensive delivery tracking. It features automatic GSM modem detection, database logging of all messages, and a user-friendly interface for managing contacts and sending bulk messages.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Framework**: Streamlit web application framework
- **Session Management**: Uses Streamlit's built-in session state for maintaining user data and connection states across interactions
- **File Upload Support**: Integrated pandas for CSV/Excel file processing for bulk contact imports
- **Real-time Updates**: Threading support for background SMS processing and status updates

### Backend Architecture
- **Modular Design**: Separated concerns across multiple modules:
  - `gsm_modem.py`: Hardware abstraction layer for GSM modem communication
  - `enhanced_sms_handler.py`: High-level SMS operations with database integration
  - `sms_scheduler.py`: Message scheduling and queuing system
  - `database.py`: Data persistence layer with SQLAlchemy ORM
  - `utils.py`: Utility functions for phone number validation and SMS part calculation

### SMS Processing
- **Modem Communication**: Direct serial communication with GSM modems using AT commands
- **Auto-detection**: Automatic GSM modem port discovery across different operating systems
- **Message Types**: Support for both regular SMS and flash SMS (class 0 messages)
- **Multi-part Messages**: Automatic handling of long messages that exceed 160 character SMS limits
- **Threading**: Background processing for non-blocking SMS operations

### Data Storage
- **ORM**: SQLAlchemy with declarative base for database operations
- **Models**: Structured data models for contacts, contact groups, and SMS message logging
- **Relationships**: Foreign key relationships between contacts, groups, and messages
- **Message Tracking**: Complete audit trail of all SMS operations including delivery status

### Contact Management
- **Import/Export**: CSV and Excel file support for bulk contact operations
- **Grouping**: Hierarchical contact organization with group-based messaging
- **Validation**: Phone number format validation and international number formatting
- **Deduplication**: Unique constraints to prevent duplicate contacts

### Scheduling System
- **Queue-based**: Thread-safe message queuing for delayed delivery
- **Datetime Scheduling**: Precise scheduling for future message delivery
- **Background Processing**: Separate thread for monitoring and executing scheduled messages

## External Dependencies

### Database
- **PostgreSQL**: Primary database system (configured via DATABASE_URL environment variable)
- **SQLAlchemy**: Object-relational mapping and database abstraction layer

### Hardware Integration
- **Serial Communication**: Direct GSM modem communication via serial ports
- **Cross-platform Support**: Compatible with Windows COM ports and Linux USB serial devices

### Python Libraries
- **Streamlit**: Web application framework for the user interface
- **pandas**: Data manipulation and CSV/Excel file processing
- **pyserial**: Serial port communication for GSM modem integration
- **threading**: Concurrent processing for background operations
- **queue**: Thread-safe message queuing system

### GSM Hardware
- **GSM Modems**: Compatible with standard AT command-based GSM modems
- **Auto-detection**: Supports various GSM modem manufacturers (Huawei, Qualcomm, Sierra, Telit, SimCom, Quectel)
- **AT Commands**: Standard GSM AT command protocol for SMS operations