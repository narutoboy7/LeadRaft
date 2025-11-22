import boto3, os, uuid
from clickhouse_driver import Client
from time import time

CH = Client(host=os.getenv("CLICKHOUSE_HOST","clickhouse"))
s3 = boto3.client('s3',
                  endpoint_url=os.getenv("S3_ENDPOINT"),
                  aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
                  aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
                  region_name="us-east-1")

def stream_export(clickhouse_sql, s3_bucket, s3_key):
    # open a streaming query
    with CH.execute_iter(query=clickhouse_sql, settings={'max_result_rows':1000000}) as it:
        # multipart upload
        mp = s3.create_multipart_upload(Bucket=s3_bucket, Key=s3_key)
        parts = []
        part_no = 1
        buffer = []
        BUFFER_SIZE = 10000
        for row in it:
            buffer.append(",".join([str(x) if x is not None else "" for x in row]))
            if len(buffer) >= BUFFER_SIZE:
                part = s3.upload_part(Body="\n".join(buffer).encode('utf-8'), Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], PartNumber=part_no)
                parts.append({'PartNumber': part_no, 'ETag': part['ETag']})
                part_no += 1
                buffer = []
        if buffer:
            part = s3.upload_part(Body="\n".join(buffer).encode('utf-8'), Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], PartNumber=part_no)
            parts.append({'PartNumber': part_no, 'ETag': part['ETag']})
        s3.complete_multipart_upload(Bucket=s3_bucket, Key=s3_key, UploadId=mp['UploadId'], MultipartUpload={'Parts': parts})
    return True

def run_export_job(export_id, clickhouse_sql):
    # create s3 key and run stream_export
    bucket = os.getenv('S3_BUCKET')
    key = f"exports/{export_id}.csv"
    stream_export(clickhouse_sql, bucket, key)
    return f"s3://{bucket}/{key}"
