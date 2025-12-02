import streamlit as st
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import json
from datetime import datetime
from collections import defaultdict
import certifi
import ssl

# Page configuration
st.set_page_config(
    page_title="MongoDB Logs Viewer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# MongoDB connection URI
MONGODB_URI = "mongodb+srv://ljupchotripunoski_db_user:dFXWVP8n9WCp3gn7@cluster0.6k7s1hx.mongodb.net/?appName=Cluster0"

@st.cache_resource
def get_mongodb_client():
    """Create and cache MongoDB client connection"""
    try:
        # Add SSL certificate configuration for better compatibility
        client = MongoClient(
            MONGODB_URI,
            server_api=ServerApi('1'),
            tlsCAFile=certifi.where(),
            tlsAllowInvalidCertificates=False,
            connectTimeoutMS=30000,
            socketTimeoutMS=30000,
            serverSelectionTimeoutMS=30000,
            retryWrites=True
        )
        # Test connection
        client.admin.command('ping')
        return client
    except Exception as e:
        error_msg = str(e)
        # Provide more helpful error messages
        if "SSL" in error_msg or "TLS" in error_msg:
            st.error(f"SSL/TLS Connection Error: {error_msg}")
            st.info("💡 Try: 1) Update certificates with: pip install --upgrade certifi 2) Check MongoDB Atlas IP whitelist 3) Verify your internet connection")
        else:
            st.error(f"Failed to connect to MongoDB: {error_msg}")
        return None

def get_databases(client):
    """Get list of databases"""
    try:
        return client.list_database_names()
    except Exception as e:
        st.error(f"Error fetching databases: {str(e)}")
        return []

def get_collections(client, db_name):
    """Get list of collections in a database"""
    try:
        db = client[db_name]
        return db.list_collection_names()
    except Exception as e:
        st.error(f"Error fetching collections: {str(e)}")
        return []

def fetch_logs(client, db_name, collection_name, limit=1000):
    """Fetch logs from MongoDB collection"""
    try:
        db = client[db_name]
        collection = db[collection_name]
        # Fetch all documents, limited by limit parameter
        logs = list(collection.find().limit(limit))
        return logs
    except Exception as e:
        st.error(f"Error fetching logs: {str(e)}")
        return []

def group_logs_by_username(logs):
    """Group logs by username field"""
    grouped = defaultdict(list)
    
    for log in logs:
        # Get username from log (should always be present)
        username = str(log.get('username', 'Unknown User'))
        grouped[username].append(log)
    
    return dict(grouped)

def group_logs_by_date(logs):
    """Group logs by DateCreated field"""
    grouped = defaultdict(list)
    
    for log in logs:
        # Get DateCreated from log (try different field name variations)
        date_created = log.get('DateCreated') or log.get('dateCreated') or log.get('date_created')
        if date_created:
            parsed_date = parse_date(date_created)
            if parsed_date:
                # Group by date only (YYYY-MM-DD format)
                date_key = parsed_date.date().isoformat()
                grouped[date_key].append(log)
            else:
                # If parsing fails, use string representation
                grouped[str(date_created)].append(log)
        else:
            # Logs without DateCreated go to "Unknown Date"
            grouped['Unknown Date'].append(log)
    
    return dict(grouped)

def parse_date(value):
    """Parse DateCreated field - handles datetime, string, timestamp, or MongoDB ISODate"""
    if isinstance(value, datetime):
        return value
    elif isinstance(value, str):
        # Try to parse common date formats
        date_formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ]
        
        # First try ISO format
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00').split('.')[0])
        except:
            pass
        
        # Try other formats
        for fmt in date_formats:
            try:
                return datetime.strptime(value, fmt)
            except:
                continue
        
        return None
    elif isinstance(value, (int, float)):
        # Handle timestamp (seconds or milliseconds)
        try:
            if value > 1e10:  # milliseconds
                return datetime.fromtimestamp(value / 1000)
            else:  # seconds
                return datetime.fromtimestamp(value)
        except:
            return None
    return None

def filter_logs(logs, username_filter=None, date_from=None, date_to=None):
    """Filter logs by username and DateCreated range"""
    filtered = logs.copy()
    
    # Filter by username if provided
    if username_filter:
        username_lower = username_filter.lower()
        filtered = [
            log for log in filtered 
            if username_lower in str(log.get('username', '')).lower()
        ]
    
    # Filter by DateCreated range if provided
    if date_from or date_to:
        date_filtered = []
        for log in filtered:
            date_created = log.get('DateCreated') or log.get('dateCreated') or log.get('date_created')
            if date_created:
                parsed_date = parse_date(date_created)
                if parsed_date:
                    # Convert to date only (no time) for comparison
                    log_date = parsed_date.date()
                    
                    # Check if within range
                    in_range = True
                    if date_from and log_date < date_from:
                        in_range = False
                    if date_to and log_date > date_to:
                        in_range = False
                    
                    if in_range:
                        date_filtered.append(log)
            # If no DateCreated found, include it (optional - you might want to exclude)
        filtered = date_filtered
    
    return filtered

def format_datetime(value):
    """Format datetime objects for display"""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return value

def display_log(log, username, log_idx):
    """Display a single log entry in a formatted way"""
    # Remove _id from display (it's MongoDB's internal ID)
    display_log = {k: v for k, v in log.items() if k != '_id'}
    
    # Format the log for better readability
    formatted_log = {}
    for key, value in display_log.items():
        formatted_log[key] = format_datetime(value)
    
    # Display as JSON in an expandable section (unique label for each log)
    with st.expander(f"📄 View Log #{log_idx + 1} Details", expanded=False):
        st.json(formatted_log)

def main():
    st.title("📊 MongoDB Logs Viewer")
    st.markdown("View and analyze logs from your MongoDB database, grouped by DateCreated")
    
    # Initialize MongoDB client
    client = get_mongodb_client()
    
    if client is None:
        st.error("❌ Could not connect to MongoDB. Please check your connection settings.")
        return
    
    st.success("✅ Connected to MongoDB successfully!")
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Database selection
        databases = get_databases(client)
        if not databases:
            st.warning("No databases found")
            return
        
        selected_db = st.selectbox(
            "Select Database",
            options=databases,
            index=0
        )
        
        # Collection selection
        collections = get_collections(client, selected_db)
        if not collections:
            st.warning("No collections found in this database")
            return
        
        selected_collection = st.selectbox(
            "Select Collection",
            options=collections,
            index=0
        )
        
        # Limit results
        limit = st.number_input(
            "Maximum Logs to Fetch",
            min_value=1,
            max_value=10000,
            value=1000,
            step=100
        )
        
        # Refresh button
        if st.button("🔄 Refresh Logs", type="primary"):
            st.cache_data.clear()
    
    # Main content area
    st.header(f"Logs from: `{selected_db}.{selected_collection}`")
    
    # Fetch logs
    with st.spinner("Fetching logs from MongoDB..."):
        logs = fetch_logs(client, selected_db, selected_collection, limit)
    
    if not logs:
        st.info("No logs found in this collection.")
        return
    
    st.success(f"Found {len(logs)} log entries")
    
    st.divider()
    
    # Filters section
    st.subheader("🔍 Filters")
    
    # Get date range from logs for default values
    dates_in_logs = []
    for log in logs:
        date_created = log.get('DateCreated') or log.get('dateCreated') or log.get('date_created')
        if date_created:
            parsed_date = parse_date(date_created)
            if parsed_date:
                dates_in_logs.append(parsed_date.date())
    
    min_date = min(dates_in_logs) if dates_in_logs else None
    max_date = max(dates_in_logs) if dates_in_logs else None
    
    # Filter inputs in columns
    filter_col1, filter_col2, filter_col3 = st.columns(3)
    
    with filter_col1:
        username_filter = st.text_input(
            "👤 Filter by Username",
            placeholder="Enter username to filter...",
            help="Filter logs by username (partial match supported)"
        )
    
    with filter_col2:
        date_from = st.date_input(
            "📅 From Date",
            value=min_date if min_date else datetime.now().date(),
            min_value=min_date if min_date else datetime(1900, 1, 1).date(),
            max_value=max_date if max_date else datetime.now().date(),
            help="Show logs from this date onwards"
        )
    
    with filter_col3:
        date_to = st.date_input(
            "📅 To Date",
            value=max_date if max_date else datetime.now().date(),
            min_value=min_date if min_date else datetime(1900, 1, 1).date(),
            max_value=max_date if max_date else datetime.now().date(),
            help="Show logs up to this date"
        )
    
    # Apply filters
    filtered_logs = filter_logs(
        logs,
        username_filter=username_filter if username_filter else None,
        date_from=date_from,
        date_to=date_to
    )
    
    # Show filter status
    filters_applied = []
    if username_filter:
        filters_applied.append(f"username: '{username_filter}'")
    if min_date and max_date and (date_from != min_date or date_to != max_date):
        filters_applied.append(f"date: {date_from} to {date_to}")
    
    if filters_applied:
        st.success(f"🔍 Filters applied ({', '.join(filters_applied)}): Showing {len(filtered_logs)} of {len(logs)} logs")
    elif len(filtered_logs) < len(logs):
        st.info(f"📊 Showing {len(filtered_logs)} logs (some may not have DateCreated field)")
    else:
        st.info(f"📊 Showing all {len(filtered_logs)} logs. Use filters above to narrow down results.")
    
    # Group filtered logs by DateCreated
    grouped_logs = group_logs_by_date(filtered_logs)
    
    st.divider()
    
    # Display statistics
    st.subheader("📊 Statistics")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Logs", len(logs))
    with col2:
        st.metric("Filtered Logs", len(filtered_logs))
    with col3:
        st.metric("Unique Dates", len(grouped_logs))
    with col4:
        avg_logs_per_date = len(filtered_logs) / len(grouped_logs) if grouped_logs else 0
        st.metric("Avg Logs per Date", f"{avg_logs_per_date:.1f}")
    
    st.divider()
    
    # Display grouped logs
    st.subheader("📋 Logs Grouped by DateCreated")
    
    if not filtered_logs:
        st.warning("No logs match the current filters. Try adjusting your filter criteria.")
        return
    
    # Sort dates for consistent display (Unknown Date at the end)
    sorted_dates = sorted([d for d in grouped_logs.keys() if d != 'Unknown Date'], reverse=True)
    if 'Unknown Date' in grouped_logs:
        sorted_dates.append('Unknown Date')
    
    # Display each group
    for idx, date_key in enumerate(sorted_dates):
        logs_for_date = grouped_logs[date_key]
        
        # Create a container for each date group
        with st.container():
            # Header with date and count
            date_display = date_key if date_key == 'Unknown Date' else datetime.fromisoformat(date_key).strftime("%B %d, %Y")
            st.markdown(f"### 📅 Date: `{date_display}` ({len(logs_for_date)} log(s))")
            
            # Display logs for this date
            for log_idx, log in enumerate(logs_for_date):
                display_log(log, date_key, log_idx)
            
            st.divider()
    
    # Download option
    st.divider()
    st.subheader("📥 Export Data")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Download all logs as JSON
        json_data = json.dumps(logs, default=str, indent=2)
        st.download_button(
            label="📥 Download All Logs (JSON)",
            data=json_data,
            file_name=f"logs_all_{selected_db}_{selected_collection}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    
    with col2:
        # Download filtered logs as JSON
        filtered_json_data = json.dumps(filtered_logs, default=str, indent=2)
        st.download_button(
            label="📥 Download Filtered Logs (JSON)",
            data=filtered_json_data,
            file_name=f"logs_filtered_{selected_db}_{selected_collection}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    
    with col3:
        # Download grouped logs as JSON
        grouped_json = json.dumps(grouped_logs, default=str, indent=2)
        st.download_button(
            label="📥 Download Grouped by Date (JSON)",
            data=grouped_json,
            file_name=f"logs_grouped_by_date_{selected_db}_{selected_collection}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )

if __name__ == "__main__":
    main()

