from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import boto3
from botocore.exceptions import ClientError
import os
from typing import List
import uuid

app = FastAPI(title="S3 Image Manager - Complete deployment using AWS")

# AWS S3 Configuration
s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION', 'us-east-1')
)

BUCKET_NAME = os.getenv('S3_BUCKET_NAME')

@app.get("/")
def read_root():
    return {"message": "Welcome To FastAPI S3 Image Manager API", "status": "running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """Upload an image to S3"""
    try:
        # Generate unique filename
        file_extension = file.filename.split(".")[-1]
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        
        # Upload to S3
        s3_client.upload_fileobj(
            file.file,
            BUCKET_NAME,
            unique_filename,
            ExtraArgs={'ContentType': file.content_type}
        )
        
        # Generate URL
        file_url = f"https://{BUCKET_NAME}.s3.amazonaws.com/{unique_filename}"
        
        return {
            "message": "File uploaded successfully",
            "filename": unique_filename,
            "url": file_url
        }
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"S3 error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.get("/list")
def list_images():
    """List all images in S3 bucket"""
    try:
        response = s3_client.list_objects_v2(Bucket=BUCKET_NAME)
        
        if 'Contents' not in response:
            return {"images": []}
        
        images = []
        for obj in response['Contents']:
            images.append({
                "filename": obj['Key'],
                "size": obj['Size'],
                "last_modified": obj['LastModified'].isoformat(),
                "url": f"https://{BUCKET_NAME}.s3.amazonaws.com/{obj['Key']}"
            })
        
        return {"images": images, "count": len(images)}
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"S3 error: {str(e)}")

@app.delete("/delete/{filename}")
def delete_image(filename: str):
    """Delete an image from S3"""
    try:
        s3_client.delete_object(Bucket=BUCKET_NAME, Key=filename)
        return {"message": f"File {filename} deleted successfully"}
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"S3 error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)