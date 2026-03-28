# SMS Gateway Local Setup Guide

## 🚀 Running SMS Gateway on Your Local PC

This guide will help you run the SMS Gateway application on your local Windows PC with XAMPP integration.

## 📋 Prerequisites

1. **Python 3.8 or higher** installed on your system
2. **XAMPP** (optional, for web server integration)
3. **Huawei E303 GSM Modem** connected to your PC

## 🔧 Installation Steps

### 1. Install Required Python Packages

Open Command Prompt as Administrator and run:
```bash
pip install streamlit pandas sqlalchemy pyserial
```

### 2. Download Application Files

Ensure you have all these files in your `C:\Users\Lithum\Desktop\smsgateway\` folder:
- `app.py` - Main application
- `database.py` - Database operations
- `gsm_modem.py` - GSM modem communication
- `enhanced_sms_handler.py` - SMS processing
- `sms_scheduler.py` - Message scheduling
- `utils.py` - Utility functions

### 3. Create Streamlit Configuration

Create folder `.streamlit` in your smsgateway directory and add `config.toml`:
```toml
[server]
headless = true
address = "0.0.0.0"
port = 5000
```

## 🗄️ Database Configuration

The application automatically uses SQLite for local deployment:
- **Database file**: `sms_gateway.db` (created automatically)
- **Location**: Same folder as your application
- **No setup required**: Database tables are created automatically

## 📱 GSM Modem Setup

1. **Connect your Huawei E303 modem** to USB port
2. **Check COM ports** in Device Manager (usually COM12, COM15, COM16)
3. **Use the application's port scanner** to detect your modem

## 🚀 Running the Application

### Option 1: Direct Python Execution
Open Command Prompt in your smsgateway folder:
```bash
cd C:\Users\Lithum\Desktop\smsgateway
streamlit run app.py --server.port 5000
```

### Option 2: XAMPP Integration
1. **Start Apache** in XAMPP Control Panel
2. **Configure reverse proxy** in Apache (optional)
3. **Run the Streamlit app** as above
4. **Access via**: `http://localhost:5000`

## 🌐 XAMPP Reverse Proxy Setup (Optional)

To integrate with XAMPP Apache server, add this to your `httpd.conf`:

```apache
# Enable required modules
LoadModule proxy_module modules/mod_proxy.so
LoadModule proxy_http_module modules/mod_proxy_http.so

# SMS Gateway Proxy
ProxyPreserveHost On
ProxyPass /sms http://localhost:5000/
ProxyPassReverse /sms http://localhost:5000/
```

Then access your app via: `http://localhost/sms`

## 🔍 Troubleshooting

### Database Issues
- **Error**: SQLite database locked
  - **Solution**: Close any other applications accessing the database

### COM Port Issues
- **Error**: Modem not detected
  - **Solution**: Use the port scanner in the application
  - **Check**: Device Manager for COM port numbers

### Permission Issues
- **Error**: Access denied to COM port
  - **Solution**: Run Command Prompt as Administrator

## 📞 Using Your Huawei E303 Modem

1. **Launch the application**
2. **Go to Connection tab**
3. **Click "Scan Ports"** to find your modem
4. **Select the correct COM port** (usually COM12, COM15, or COM16)
5. **Click "Connect"** - should show "Connected" status

## ✨ Features Available

- **📱 Regular SMS** - Standard text messaging
- **⚡ Flash SMS** - Urgent messages that appear on screen
- **📢 Bulk SMS** - Send to multiple contacts
- **📁 CSV Import** - Import contacts from spreadsheets
- **⏰ Scheduling** - Send messages at specific times
- **📊 Analytics** - View message history and statistics

## 🆘 Support

If you encounter any issues:
1. Check COM port numbers in Device Manager
2. Ensure modem is properly connected
3. Run Command Prompt as Administrator
4. Check that all Python packages are installed

Your SMS Gateway is now ready for local deployment! 🎉