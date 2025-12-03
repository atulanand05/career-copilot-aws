import boto3
import time

API_ID = '4psklumjfd'
REGION = 'ap-south-1'

apigateway = boto3.client('apigateway', region_name=REGION)
lambda_client = boto3.client('lambda', region_name=REGION)

print("🔧 Recreating API Gateway properly...")

# Get Lambda ARN
lambda_arn = lambda_client.get_function(
    FunctionName='career-copilot-interview'
)['Configuration']['FunctionArn']

account_id = lambda_arn.split(':')[4]

# Get resources
resources = apigateway.get_resources(restApiId=API_ID)
root_id = resources['items'][0]['id']

# Delete old /interview resource if exists
for resource in resources['items']:
    if resource.get('pathPart') == 'interview':
        print(f"Deleting old resource: {resource['id']}")
        try:
            apigateway.delete_resource(
                restApiId=API_ID,
                resourceId=resource['id']
            )
        except:
            pass

time.sleep(2)

# Create fresh /interview resource
print("Creating new /interview endpoint...")

interview_resource = apigateway.create_resource(
    restApiId=API_ID,
    parentId=root_id,
    pathPart='interview'
)
resource_id = interview_resource['id']

print(f"Resource ID: {resource_id}")

# Create POST method
apigateway.put_method(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='POST',
    authorizationType='NONE'
)
print("✅ POST method created")

# Create integration
apigateway.put_integration(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='POST',
    type='AWS_PROXY',
    integrationHttpMethod='POST',
    uri=f'arn:aws:apigateway:{REGION}:lambda:path/2015-03-31/functions/{lambda_arn}/invocations'
)
print("✅ Lambda integration created")

# Add Lambda permission
try:
    lambda_client.remove_permission(
        FunctionName='career-copilot-interview',
        StatementId='apigateway-access'
    )
except:
    pass

time.sleep(1)

lambda_client.add_permission(
    FunctionName='career-copilot-interview',
    StatementId='apigateway-access-new',
    Action='lambda:InvokeFunction',
    Principal='apigateway.amazonaws.com',
    SourceArn=f'arn:aws:execute-api:{REGION}:{account_id}:{API_ID}/*/*/*'
)
print("✅ Lambda permission added")

# Enable CORS
apigateway.put_method(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='OPTIONS',
    authorizationType='NONE'
)

apigateway.put_integration(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='OPTIONS',
    type='MOCK',
    requestTemplates={'application/json': '{"statusCode": 200}'}
)

apigateway.put_method_response(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='OPTIONS',
    statusCode='200',
    responseParameters={
        'method.response.header.Access-Control-Allow-Headers': True,
        'method.response.header.Access-Control-Allow-Methods': True,
        'method.response.header.Access-Control-Allow-Origin': True
    }
)

apigateway.put_integration_response(
    restApiId=API_ID,
    resourceId=resource_id,
    httpMethod='OPTIONS',
    statusCode='200',
    responseParameters={
        'method.response.header.Access-Control-Allow-Headers': "'Content-Type,X-Amz-Date,Authorization,X-Api-Key'",
        'method.response.header.Access-Control-Allow-Methods': "'POST,OPTIONS'",
        'method.response.header.Access-Control-Allow-Origin': "'*'"
    }
)
print("✅ CORS enabled")

# Deploy
apigateway.create_deployment(
    restApiId=API_ID,
    stageName='prod',
    description='Recreated with proper CORS'
)
print("✅ API deployed!")

print("\n" + "="*60)
print("✅ API RECREATION COMPLETE!")
print("="*60)
print(f"\n🌐 API URL: https://{API_ID}.execute-api.{REGION}.amazonaws.com/prod/interview")
print("\n🧪 Test now:")
print('curl -X POST https://4psklumjfd.execute-api.ap-south-1.amazonaws.com/prod/interview -H "Content-Type: application/json" -d "{\\"company\\":\\"Microsoft\\",\\"role\\":\\"SDE\\"}"')