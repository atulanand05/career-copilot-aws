import boto3

API_ID = '4psklumjfd'
REGION = 'ap-south-1'

apigateway = boto3.client('apigateway', region_name=REGION)

print("🔧 Enabling CORS for all endpoints...")

# Get all resources
resources = apigateway.get_resources(restApiId=API_ID)

for resource in resources['items']:
    resource_id = resource['id']
    path = resource.get('path', '/')
    
    if path == '/':
        continue
    
    print(f"\nProcessing: {path}")
    
    # Get existing methods
    try:
        resource_detail = apigateway.get_resource(
            restApiId=API_ID,
            resourceId=resource_id
        )
        
        methods = resource_detail.get('resourceMethods', {})
        
        # Add OPTIONS method for CORS
        if 'OPTIONS' not in methods:
            try:
                apigateway.put_method(
                    restApiId=API_ID,
                    resourceId=resource_id,
                    httpMethod='OPTIONS',
                    authorizationType='NONE'
                )
                print(f"  ✅ Added OPTIONS method")
                
                # Add mock integration
                apigateway.put_integration(
                    restApiId=API_ID,
                    resourceId=resource_id,
                    httpMethod='OPTIONS',
                    type='MOCK',
                    requestTemplates={
                        'application/json': '{"statusCode": 200}'
                    }
                )
                
                # Add method response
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
                
                # Add integration response
                apigateway.put_integration_response(
                    restApiId=API_ID,
                    resourceId=resource_id,
                    httpMethod='OPTIONS',
                    statusCode='200',
                    responseParameters={
                        'method.response.header.Access-Control-Allow-Headers': "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'",
                        'method.response.header.Access-Control-Allow-Methods': "'GET,POST,PUT,DELETE,OPTIONS'",
                        'method.response.header.Access-Control-Allow-Origin': "'*'"
                    }
                )
                print(f"  ✅ CORS configured")
                
            except Exception as e:
                print(f"  ⚠️  {e}")
    except Exception as e:
        print(f"  ⚠️  Error: {e}")

# Redeploy API
print("\n🚀 Redeploying API...")
apigateway.create_deployment(
    restApiId=API_ID,
    stageName='prod'
)

print("\n✅ CORS enabled and API redeployed!")
print(f"🌐 Test URL: https://{API_ID}.execute-api.{REGION}.amazonaws.com/prod/interview")