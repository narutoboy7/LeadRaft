import os
import csv
import io
import gzip
from datetime import datetime
from clickhouse_driver import Client as ClickHouseClient
from app.utils import build_clickhouse_filter_query
from app.models import FilterModel
from app.s3_client import get_s3_client
import asyncpg
import asyncio


async def get_pg_connection():
    """Get async Postgres connection"""
    return await asyncpg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", 5432)),
        user=os.getenv("POSTGRES_USER", "app"),
        password=os.getenv("POSTGRES_PASSWORD", "supersecret"),
        database=os.getenv("POSTGRES_DB", "appdb")
    )


def process_export(export_id: str, user_id: str, filters_dict: dict):
    """
    Process an export job: query ClickHouse, stream to CSV, upload to S3,
    deduct credits, and update export status.
    
    Args:
        export_id: Export job ID
        user_id: User ID who requested the export
        filters_dict: Search filters as dictionary
    """
    # Initialize clients
    ch = ClickHouseClient(
        host=os.getenv("CLICKHOUSE_HOST", "localhost"),
        port=int(os.getenv("CLICKHOUSE_PORT", 9000)),
        user=os.getenv("CLICKHOUSE_USER", "default"),
        password=os.getenv("CLICKHOUSE_PASSWORD", ""),
    )
    s3 = get_s3_client()
    
    # Create async event loop for Postgres operations
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        # Update export status to 'processing'
        async def update_status_processing():
            conn = await get_pg_connection()
            try:
                await conn.execute(
                    "UPDATE exports SET status = $1 WHERE id = $2",
                    "processing", export_id
                )
            finally:
                await conn.close()
        
        loop.run_until_complete(update_status_processing())
        
        # Check if this is a bulk export (ID-based) or filter-based export
        is_bulk_export = filters_dict.get('bulk_export', False)
        
        if is_bulk_export:
            # Bulk export: query by specific IDs
            lead_ids = filters_dict.get('lead_ids', [])
            if not lead_ids:
                raise Exception("Bulk export requires lead_ids")
            
            # Build SQL for ID-based query
            ids_str = ','.join([str(int(id)) for id in lead_ids])
            sql = f"""
                SELECT id, created_at, company_name, domain, first_name, last_name,
                       full_name, title, seniority, department, email, email_status,
                       country, city, industry, employees_range, revenue_range,
                       technologies, keywords
                FROM leads_db.leads_main
                WHERE id IN ({ids_str})
            """
            params = {}
        else:
            # Convert filters dict to FilterModel
            filters = FilterModel(**filters_dict)
            
            # Build query (no limit for exports)
            sql, params = build_clickhouse_filter_query(
                filters, 
                candidate_ids=None,
                limit=1000000,  # Large limit for exports
                offset=0
            )
        
        # Execute query and stream results
        rows = ch.execute(sql, params)
        row_count = len(rows)
        
        # Calculate credits needed (1 credit per lead)
        credits_per_lead = int(os.getenv("CREDITS_PER_LEAD", 1))
        credits_needed = row_count * credits_per_lead
        
        # Check if user has enough credits
        async def check_and_deduct_credits():
            conn = await get_pg_connection()
            try:
                # Get current credits
                user_credits = await conn.fetchval(
                    "SELECT credits FROM users WHERE id = $1",
                    user_id
                )
                
                if user_credits < credits_needed:
                    raise Exception(f"Insufficient credits. Need {credits_needed}, have {user_credits}")
                
                # Deduct credits
                await conn.execute(
                    "UPDATE users SET credits = credits - $1 WHERE id = $2",
                    credits_needed, user_id
                )
                
                # Log credit deduction
                await conn.execute("""
                    INSERT INTO credits_log (user_id, org_id, delta, reason)
                    SELECT $1, org_id, $2, $3 FROM users WHERE id = $1
                """, user_id, -credits_needed, f"Export {export_id} - {row_count} leads")
                
                return True
            finally:
                await conn.close()
        
        loop.run_until_complete(check_and_deduct_credits())
        
        # Create CSV in memory
        csv_buffer = io.StringIO()
        csv_writer = csv.writer(csv_buffer)
        
        # Write header
        csv_writer.writerow([
            'id', 'created_at', 'company_name', 'domain', 'first_name', 'last_name',
            'full_name', 'title', 'seniority', 'department', 'email', 'email_status',
            'country', 'city', 'industry', 'employees_range', 'revenue_range',
            'technologies', 'keywords'
        ])
        
        # Write data rows
        for row in rows:
            csv_writer.writerow(row)
        
        # Get CSV content and compress
        csv_content = csv_buffer.getvalue()
        csv_buffer.close()
        
        # Compress with gzip
        gzip_buffer = io.BytesIO()
        with gzip.GzipFile(fileobj=gzip_buffer, mode='wb') as gz:
            gz.write(csv_content.encode('utf-8'))
        
        gzip_buffer.seek(0)
        
        # Upload to S3
        s3_key = f"exports/{user_id}/{export_id}.csv.gz"
        s3_url = s3.upload_file(gzip_buffer, s3_key, content_type="application/gzip")
        
        if not s3_url:
            raise Exception("Failed to upload to S3")
        
        # Generate presigned download URL (valid for 7 days)
        download_url = s3.generate_presigned_url(s3_key, expiration=7 * 24 * 3600)
        
        # Update export status to 'completed'
        async def update_status_completed():
            conn = await get_pg_connection()
            try:
                await conn.execute("""
                    UPDATE exports 
                    SET status = $1, completed_at = $2, s3_url = $3, 
                        download_url = $4, row_count = $5, credits_used = $6
                    WHERE id = $7
                """, "completed", datetime.now(), s3_url, download_url, 
                     row_count, credits_needed, export_id)
            finally:
                await conn.close()
        
        loop.run_until_complete(update_status_completed())
        
        print(f"Export {export_id} completed successfully: {row_count} rows, {credits_needed} credits")
        
    except Exception as e:
        print(f"Export {export_id} failed: {str(e)}")
        
        # Update export status to 'failed'
        async def update_status_failed():
            conn = await get_pg_connection()
            try:
                await conn.execute(
                    "UPDATE exports SET status = $1, error = $2 WHERE id = $3",
                    "failed", str(e), export_id
                )
            finally:
                await conn.close()
        
        loop.run_until_complete(update_status_failed())
        
    finally:
        loop.close()
