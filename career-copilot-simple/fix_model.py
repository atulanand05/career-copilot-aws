import boto3
import zipfile

REGION = 'ap-south-1'

# Updated Lambda code with Claude 3 Haiku (available in ap-south-1)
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
        
        prompt = f"""Generate 5 technical interview questions for a {role} position at {company}.

For each question include:
1. The question itself
2. A brief ideal answer
3. A follow-up question
4. Difficulty level

Make them practical and relevant to {company}'s tech stack."""
        
        # Try multiple model IDs that might work in ap-south-1
        model_ids = [
            'anthropic.claude-3-haiku-20240307-v1:0',
            'anthropic.claude-3-sonnet-20240229-v1:0',
            'anthropic.claude-v2:1',
            'anthropic.claude-v2'
        ]
        
        last_error = None
        
        for model_id in model_ids:
            try:
                print(f"Trying model: {model_id}")
                
                response = bedrock.invoke_model(
                    modelId=model_id,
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
                        'role': role,
                        'model_used': model_id
                    })
                }
            except Exception as e:
                print(f"Model {model_id} failed: {str(e)}")
                last_error = str(e)
                continue
        
        # If all models fail
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({
                'success': False,
                'error': f'All models failed. Last error: {last_error}'
            })
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'success': False, 'error': str(e)})
        }
'''

print("📦 Creating Lambda package with model fallback...")

with zipfile.ZipFile('function.zip', 'w') as z:
    z.writestr('lambda_function.py', lambda_code)

lambda_client = boto3.client('lambda', region_name=REGION)

with open('function.zip', 'rb') as f:
    zip_content = f.read()

print("⬆️  Updating Lambda function...")

lambda_client.update_function_code(
    FunctionName='career-copilot-interview',
    ZipFile=zip_content
)

print("✅ Lambda updated with model fallback!")
print("\n🧪 Test with:")
print('curl -X POST https://4psklumjfd.execute-api.ap-south-1.amazonaws.com/prod/interview -H "Content-Type: application/json" -d "{\\"company\\":\\"Google\\",\\"role\\":\\"SDE\\"}"')

import os
os.remove('function.zip')