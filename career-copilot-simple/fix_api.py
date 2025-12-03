import boto3
import json

REGION = 'ap-south-1'
API_ID = '4psklumjfd'  # Your API ID
LAMBDA_NAME = 'career-copilot-interview'

print("🔧 Fixing API Gateway...")

lambda_client = boto3.client('lambda', region_name=REGION)
apigateway = boto3.client('apigateway', region_name=REGION)

# Get Lambda ARN
lambda_info = lambda_client.get_function(FunctionName=LAMBDA_NAME)
lambda_arn = lambda_info['Configuration']['FunctionArn']

# Get account ID from Lambda ARN
account_id = lambda_arn.split(':')[4]

print(f"Account ID: {account_id}")
print(f"Lambda ARN: {lambda_arn}")

# Add correct permission
try:
    lambda_client.add_permission(
        FunctionName=LAMBDA_NAME,
        StatementId='apigateway-invoke-' + API_ID,
        Action='lambda:InvokeFunction',
        Principal='apigateway.amazonaws.com',
        SourceArn=f'arn:aws:execute-api:{REGION}:{account_id}:{API_ID}/*/*/*'
    )
    print("✅ Added Lambda permission")
except Exception as e:
    if 'ResourceConflictException' in str(e):
        print("⚠️  Permission already exists")
    else:
        print(f"Error: {e}")

# Test deployment
try:
    apigateway.create_deployment(
        restApiId=API_ID,
        stageName='prod'
    )
    print("✅ Redeployed API")
except Exception as e:
    print(f"Note: {e}")

api_url = f"https://{API_ID}.execute-api.{REGION}.amazonaws.com/prod"

print("\n" + "="*50)
print("✅ FIX COMPLETE!")
print("="*50)
print(f"\n🌐 Your API URL: {api_url}")
print(f"\n🧪 Test command:")
print(f'curl -X POST {api_url}/interview -H "Content-Type: application/json" -d \'{{"company":"Google","role":"SDE"}}\'')

# Update config file
with open('config.txt', 'w') as f:
    f.write(f"""
BUCKET_NAME=career-copilot-1764742305
API_URL={api_url}
REGION={REGION}
TABLE_NAME=career_copilot_users
""")