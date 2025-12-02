# MongoDB Logs Viewer - Streamlit App

A user-friendly web application built with Streamlit to view and analyze logs stored in MongoDB, with the ability to group logs by ID.

## Features

- 🔌 **MongoDB Connection**: Connect to MongoDB Atlas using the provided credentials
- 📊 **Log Visualization**: View logs in a clean, readable format
- 👤 **Group by Username**: Automatically group logs by username field
- 🔍 **Search & Filter**: Search logs by username for quick access
- 📥 **Export Data**: Download logs as JSON files
- 📈 **Statistics**: View summary statistics about your logs

## Installation

1. Install the required dependencies:

```bash
python -m pip install "pymongo[srv]"
pip install -r requirements.txt
```

Or install all at once:

```bash
pip install streamlit pymongo[srv] python-dotenv
```

## Usage

1. Run the Streamlit app:

```bash
streamlit run app.py
```

2. The app will automatically open in your default web browser at `http://localhost:8501`

3. Use the sidebar to:
   - Select a database
   - Select a collection
   - Set the maximum number of logs to fetch

4. View your logs grouped by username in the main area

## Configuration

The MongoDB connection URI is currently hardcoded in `app.py`. For production use, consider:

- Using environment variables
- Using Streamlit secrets management
- Using a `.env` file

## Features in Detail

### Grouping by Username
The app automatically groups logs by the `username` field present in each record. All logs with the same username are grouped together for easy viewing.

### Search Functionality
Use the search box to filter logs by username. This is useful when you have many user groups.

### Export Options
- **Download All Logs**: Export all fetched logs as a JSON file
- **Download Grouped Logs**: Export logs grouped by ID as a JSON file

## Requirements

- Python 3.7+
- MongoDB Atlas account (or MongoDB instance)
- Internet connection (for MongoDB Atlas)

## Troubleshooting

### SSL/TLS Connection Errors

If you encounter SSL/TLS handshake errors when connecting to MongoDB Atlas:

1. **Update certificates**:
   ```bash
   pip install --upgrade certifi
   pip install --upgrade pymongo[srv]
   ```

2. **Check MongoDB Atlas IP Whitelist**:
   - Go to MongoDB Atlas Dashboard
   - Navigate to Network Access
   - Add your current IP address (or use `0.0.0.0/0` for development only)

3. **Verify Python version compatibility**:
   - Ensure you're using Python 3.7 or higher
   - Some older Python versions may have SSL issues

4. **Check network/firewall**:
   - Ensure your network allows connections to MongoDB Atlas
   - Check if corporate firewalls are blocking the connection

5. **Clear Streamlit cache**:
   ```bash
   # In the Streamlit app, click the hamburger menu → Clear cache
   # Or restart the Streamlit server
   ```

## Notes

- The app limits the number of logs fetched to prevent performance issues (default: 1000)
- Large collections may take some time to load
- The connection is cached to improve performance


