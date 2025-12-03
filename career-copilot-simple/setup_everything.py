import boto3
import json
import time
import os

# Configuration
REGION = 'ap-south-1'
BUCKET_NAME = f'career-copilot-{int(time.time())}'
TABLE_NAME = 'career_copilot_users'
ROLE_NAME = 'CareerCopilotRole'

print("🚀 Starting AWS Career Copilot Setup")
print("=" * 50)

# Initialize AWS clients
iam = boto3.client('iam', region_name=REGION)
s3 = boto3.client('s3', region_name=REGION)
dynamodb = boto3.client('dynamodb', region_name=REGION)
lambda_client = boto3.client('lambda', region_name=REGION)
apigateway = boto3.client('apigateway', region_name=REGION)

# Step 1: Create S3 Bucket
print("\n📦 Step 1: Creating S3 Bucket...")
try:
    if REGION == 'us-east-1':
        s3.create_bucket(Bucket=BUCKET_NAME)
    else:
        s3.create_bucket(
            Bucket=BUCKET_NAME,
            CreateBucketConfiguration={'LocationConstraint': REGION}
        )
    print(f"✅ Created bucket: {BUCKET_NAME}")
except Exception as e:
    print(f"❌ Error: {e}")

# Create folders in S3
s3.put_object(Bucket=BUCKET_NAME, Key='reference_images/')
s3.put_object(Bucket=BUCKET_NAME, Key='resumes/')
print("✅ Created folders in S3")

# Step 2: Create DynamoDB Table
print("\n📊 Step 2: Creating DynamoDB Table...")
try:
    dynamodb.create_table(
        TableName=TABLE_NAME,
        KeySchema=[
            {'AttributeName': 'user_id', 'KeyType': 'HASH'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'user_id', 'AttributeType': 'S'}
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print(f"✅ Created table: {TABLE_NAME}")
    time.sleep(5)  # Wait for table to be ready
except Exception as e:
    print(f"❌ Error: {e}")

# Step 3: Create IAM Role
print("\n🔐 Step 3: Creating IAM Role...")

trust_policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }
    ]
}

try:
    role_response = iam.create_role(
        RoleName=ROLE_NAME,
        AssumeRolePolicyDocument=json.dumps(trust_policy)
    )
    role_arn = role_response['Role']['Arn']
    print(f"✅ Created role: {ROLE_NAME}")
except Exception as e:
    print(f"⚠️  Role might exist: {e}")
    role_arn = iam.get_role(RoleName=ROLE_NAME)['Role']['Arn']

# Attach policies
policies = [
    'arn:aws:iam::aws:policy/AmazonS3FullAccess',
    'arn:aws:iam::aws:policy/AmazonRekognitionFullAccess',
    'arn:aws:iam::aws:policy/AmazonTextractFullAccess',
    'arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess',
    'arn:aws:iam::aws:policy/CloudWatchLogsFullAccess'
]

for policy in policies:
    try:
        iam.attach_role_policy(RoleName=ROLE_NAME, PolicyArn=policy)
        print(f"✅ Attached policy: {policy.split('/')[-1]}")
    except:
        pass

# Add Bedrock permission
bedrock_policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            "Resource": "*"
        }
    ]
}

try:
    iam.put_role_policy(
        RoleName=ROLE_NAME,
        PolicyName='BedrockAccess',
        PolicyDocument=json.dumps(bedrock_policy)
    )
    print("✅ Added Bedrock permissions")
except:
    pass

print("\n⏳ Waiting 10 seconds for IAM role to propagate...")
time.sleep(10)

# Step 4: Create Lambda Function (Interview Questions)
print("\n⚡ Step 4: Creating Lambda Function...")

lambda_code = '''
import boto3
import json

bedrock = boto3.client('bedrock-runtime', region_name='ap-south-1')

def lambda_handler(event, context):
    headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Content-Type': 'application/json'
    }
    
    try:
        body = json.loads(event.get('body', '{}'))
        company = body.get('company', 'Google')
        role = body.get('role', 'SDE')
        
        prompt = f"Generate 5 interview questions for {role} role at {company}. Return as JSON array with question, answer, difficulty fields."
        
        response = bedrock.invoke_model(
            modelId='anthropic.claude-3-5-sonnet-20241022-v2:0',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 2000,
                "messages": [{"role": "user", "content": prompt}]
            })
        )
        
        result = json.loads(response['body'].read())
        text = result['content'][0]['text']
        
        return {
            'statusCode': 200,
            'headers': headers,
            'body': json.dumps({
                'success': True,
                'content': text,
                'company': company,
                'role': role
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'success': False, 'error': str(e)})
        }
'''

# Create zip file
import zipfile
with zipfile.ZipFile('function.zip', 'w') as z:
    z.writestr('lambda_function.py', lambda_code)

with open('function.zip', 'rb') as f:
    zip_content = f.read()

try:
    lambda_response = lambda_client.create_function(
        FunctionName='career-copilot-interview',
        Runtime='python3.11',
        Role=role_arn,
        Handler='lambda_function.lambda_handler',
        Code={'ZipFile': zip_content},
        Timeout=60,
        MemorySize=512
    )
    lambda_arn = lambda_response['FunctionArn']
    print(f"✅ Created Lambda function")
except Exception as e:
    print(f"❌ Error: {e}")
    lambda_arn = lambda_client.get_function(FunctionName='career-copilot-interview')['Configuration']['FunctionArn']

# Step 5: Create API Gateway
print("\n🌐 Step 5: Creating API Gateway...")

try:
    api_response = apigateway.create_rest_api(
        name='CareerCopilotAPI',
        description='Simple Career Copilot API'
    )
    api_id = api_response['id']
    print(f"✅ Created API: {api_id}")
    
    # Get root resource
    resources = apigateway.get_resources(restApiId=api_id)
    root_id = resources['items'][0]['id']
    
    # Create resource
    resource = apigateway.create_resource(
        restApiId=api_id,
        parentId=root_id,
        pathPart='interview'
    )
    resource_id = resource['id']
    
    # Create method
    apigateway.put_method(
        restApiId=api_id,
        resourceId=resource_id,
        httpMethod='POST',
        authorizationType='NONE'
    )
    
    # Create integration
    apigateway.put_integration(
        restApiId=api_id,
        resourceId=resource_id,
        httpMethod='POST',
        type='AWS_PROXY',
        integrationHttpMethod='POST',
        uri=f'arn:aws:apigateway:{REGION}:lambda:path/2015-03-31/functions/{lambda_arn}/invocations'
    )
    
    # Add permission
    lambda_client.add_permission(
        FunctionName='career-copilot-interview',
        StatementId='apigateway-access',
        Action='lambda:InvokeFunction',
        Principal='apigateway.amazonaws.com',
        SourceArn=f'arn:aws:execute-api:{REGION}:*:{api_id}/*/*'
    )
    
    # Deploy
    apigateway.create_deployment(
        restApiId=api_id,
        stageName='prod'
    )
    
    api_url = f"https://{api_id}.execute-api.{REGION}.amazonaws.com/prod"
    print(f"✅ API deployed!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    api_url = "ERROR"

# Save configuration
print("\n💾 Saving configuration...")
config = f"""
BUCKET_NAME={BUCKET_NAME}
API_URL={api_url}
REGION={REGION}
TABLE_NAME={TABLE_NAME}
"""

with open('config.txt', 'w') as f:
    f.write(config)

print("\n" + "=" * 50)
print("🎉 SETUP COMPLETE!")
print("=" * 50)
print(f"\n📦 S3 Bucket: {BUCKET_NAME}")
print(f"🌐 API URL: {api_url}")
print(f"📊 DynamoDB: {TABLE_NAME}")
print(f"\n✅ Configuration saved to config.txt")
print("\n🧪 Test your API:")
print(f"   curl -X POST {api_url}/interview -d '{{\"company\":\"Google\",\"role\":\"SDE\"}}'")

# Cleanup
os.remove('function.zip')