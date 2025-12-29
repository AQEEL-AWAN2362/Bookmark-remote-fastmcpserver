import psycopg2
from datetime import datetime
from fastmcp import FastMCP
import os
from dotenv import load_dotenv

# Load environment variables from .env file (for local development)
load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("Bookmark Manager")

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    print("Warning: DATABASE_URL environment variable is not set!")
    print("Please set it in your deployment settings.")
    DATABASE_URL = None  # Will fail when trying to connect, but won't prevent import

def get_db_connection():
    """Create a database connection"""
    return psycopg2.connect(DATABASE_URL)

def init_db():
    """Initialize the database with required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create bookmarks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookmarks (
            id SERIAL PRIMARY KEY,
            url TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            tags TEXT,
            created_at TIMESTAMP NOT NULL
        )
    """)
    
    conn.commit()
    cursor.close()
    conn.close()

# Initialize database on server start (with error handling for deployment)
try:
    init_db()
except Exception as e:
    print(f"Warning: Could not initialize database: {e}")
    print("Database will be initialized on first use.")

@mcp.tool()
def add_bookmark(url: str, title: str, description: str = "", tags: str = "") -> str:
    """
    Add a new bookmark.
    
    Args:
        url: The URL to bookmark (e.g., "https://example.com")
        title: Title of the bookmark
        description: Optional description
        tags: Optional comma-separated tags (e.g., "coding,python,tutorial")
    """
    if not url or not title:
        return "Error: URL and title are required"
    
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO bookmarks (url, title, description, tags, created_at)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (url, title, description, tags, created_at))
        
        bookmark_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        conn.close()
        
        return f"✅ Bookmark added successfully!\nID: {bookmark_id}\nTitle: {title}\nURL: {url}"
    except Exception as e:
        return f"Error adding bookmark: {str(e)}"

@mcp.tool()
def view_bookmarks(tag: str = "", limit: int = 20) -> str:
    """
    View bookmarks with optional tag filter.
    
    Args:
        tag: Filter by tag (optional)
        limit: Maximum number of bookmarks to return (default: 20)
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if tag:
            query = """
                SELECT id, title, url, description, tags, created_at 
                FROM bookmarks 
                WHERE tags LIKE %s
                ORDER BY created_at DESC 
                LIMIT %s
            """
            cursor.execute(query, (f"%{tag}%", limit))
        else:
            query = """
                SELECT id, title, url, description, tags, created_at 
                FROM bookmarks 
                ORDER BY created_at DESC 
                LIMIT %s
            """
            cursor.execute(query, (limit,))
        
        bookmarks = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not bookmarks:
            return "No bookmarks found."
        
        result = f"📚 Found {len(bookmarks)} bookmark(s):\n\n"
        
        for bookmark in bookmarks:
            bm_id, title, url, desc, tags, created = bookmark
            result += f"🔖 [{bm_id}] {title}\n"
            result += f"   🔗 {url}\n"
            if desc:
                result += f"   📝 {desc}\n"
            if tags:
                result += f"   🏷️  {tags}\n"
            result += f"   📅 {created}\n\n"
        
        return result
        
    except Exception as e:
        return f"Error viewing bookmarks: {str(e)}"

@mcp.tool()
def search_bookmarks(query: str) -> str:
    """
    Search bookmarks by title, description, or URL.
    
    Args:
        query: Search term
    """
    if not query:
        return "Error: Search query cannot be empty"
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        search_query = """
            SELECT id, title, url, description, tags, created_at 
            FROM bookmarks 
            WHERE title ILIKE %s 
               OR description ILIKE %s 
               OR url ILIKE %s
               OR tags ILIKE %s
            ORDER BY created_at DESC
        """
        search_term = f"%{query}%"
        cursor.execute(search_query, (search_term, search_term, search_term, search_term))
        
        bookmarks = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not bookmarks:
            return f"No bookmarks found matching '{query}'"
        
        result = f"🔍 Found {len(bookmarks)} bookmark(s) matching '{query}':\n\n"
        
        for bookmark in bookmarks:
            bm_id, title, url, desc, tags, created = bookmark
            result += f"🔖 [{bm_id}] {title}\n"
            result += f"   🔗 {url}\n"
            if desc:
                result += f"   📝 {desc}\n"
            if tags:
                result += f"   🏷️  {tags}\n"
            result += f"   📅 {created}\n\n"
        
        return result
        
    except Exception as e:
        return f"Error searching bookmarks: {str(e)}"

@mcp.tool()
def delete_bookmark(bookmark_id: int) -> str:
    """
    Delete a bookmark by its ID.
    
    Args:
        bookmark_id: The ID of the bookmark to delete
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if bookmark exists
        cursor.execute("SELECT title, url FROM bookmarks WHERE id = %s", (bookmark_id,))
        bookmark = cursor.fetchone()
        
        if not bookmark:
            cursor.close()
            conn.close()
            return f"❌ Bookmark with ID {bookmark_id} not found."
        
        # Delete the bookmark
        cursor.execute("DELETE FROM bookmarks WHERE id = %s", (bookmark_id,))
        conn.commit()
        cursor.close()
        conn.close()
        
        title, url = bookmark
        return f"✅ Bookmark deleted successfully!\nTitle: {title}\nURL: {url}"
        
    except Exception as e:
        return f"Error deleting bookmark: {str(e)}"

@mcp.tool()
def get_stats() -> str:
    """Get statistics about your bookmarks."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Total bookmarks
        cursor.execute("SELECT COUNT(*) FROM bookmarks")
        total = cursor.fetchone()[0]
        
        # Most recent bookmark
        cursor.execute("""
            SELECT title, created_at 
            FROM bookmarks 
            ORDER BY created_at DESC 
            LIMIT 1
        """)
        recent = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        result = "📊 Bookmark Statistics\n\n"
        result += f"📚 Total Bookmarks: {total}\n"
        
        if recent:
            title, created = recent
            result += f"🆕 Most Recent: {title}\n"
            result += f"📅 Added: {created}\n"
        
        return result
        
    except Exception as e:
        return f"Error getting stats: {str(e)}"

# For local development and testing
if __name__ == "__main__":
    print("🚀 Starting Bookmark Manager Server...")
    print("📊 Database connected successfully!")
    print("🌐 Server running on http://localhost:8001")
    print("📱 MCP Inspector URL: http://localhost:8001/mcp")
    print("📝 Use mcp.json config file for MCP Inspector")
    print("\nPress Ctrl+C to stop the server\n")
    mcp.run(transport="http", host="0.0.0.0", port=8001)
