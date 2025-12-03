import boto3
import zipfile

REGION = 'ap-south-1'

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
        
        prompt = f"""Generate 5 interview questions for {role} role at {company}.

For each question provide:
- The question
- An ideal answer (2-3 sentences)
- A follow-up question  
- Difficulty level (Easy/Medium/Hard)

Format as clear text, not JSON."""
        
        # USE CROSS-REGION INFERENCE PROFILE (This is the fix!)
        response = bedrock.invoke_model(
            modelId='us.anthropic.claude-3-5-sonnet-20241022-v2:0',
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
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': headers,
            'body': json.dumps({'success': False, 'error': str(e)})
        }
'''

print("📦 Creating updated Lambda package...")

# Create zip
with zipfile.ZipFile('function.zip', 'w') as z:
    z.writestr('lambda_function.py', lambda_code)

# Update Lambda
lambda_client = boto3.client('lambda', region_name=REGION)

with open('function.zip', 'rb') as f:
    zip_content = f.read()

print("⬆️  Uploading to Lambda...")

lambda_client.update_function_code(
    FunctionName='career-copilot-interview',
    ZipFile=zip_content
)

print("✅ Lambda function updated!")
print("\n🧪 Test again with:")
print('curl -X POST https://4psklumjfd.execute-api.ap-south-1.amazonaws.com/prod/interview -H "Content-Type: application/json" -d "{\\"company\\":\\"Google\\",\\"role\\":\\"SDE\\"}"')

import os
os.remove('function.zip')