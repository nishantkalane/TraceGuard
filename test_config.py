from config import Config

print("AWS Region:", Config.AWS_REGION)
print("S3 Bucket:", Config.S3_BUCKET_NAME)
print("Debug Mode:", Config.DEBUG)
print("Secret Key Loaded:", bool(Config.SECRET_KEY))