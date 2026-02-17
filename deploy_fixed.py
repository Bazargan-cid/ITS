import boto3
import tarfile
import os
from time import gmtime, strftime

# Configuration
BUCKET_NAME = 'powerbank9'
ROLE_ARN = 'arn:aws:iam::991727098664:role/SageMakerRole'
MODEL_PATH = 's3://powerbank9/sagemaker-output/churn-training-2026-02-17-08-15-19/output/model.tar.gz'

# Initialize
sagemaker_client = boto3.client('sagemaker')
s3_client = boto3.client('s3')
region = boto3.Session().region_name or 'us-east-1'

print("Step 1: Download trained model...")
s3_client.download_file(BUCKET_NAME, 'sagemaker-output/churn-training-2026-02-17-08-15-19/output/model.tar.gz', 'model.tar.gz')

print("Step 2: Extract and repackage with inference.py...")
os.system('tar -xzf model.tar.gz')
with tarfile.open('model_with_inference.tar.gz', 'w:gz') as tar:
    tar.add('model.pkl')
    tar.add('inference.py')

print("Step 3: Upload repackaged model...")
s3_client.upload_file('model_with_inference.tar.gz', BUCKET_NAME, 'models/model_with_inference.tar.gz')
new_model_path = f's3://{BUCKET_NAME}/models/model_with_inference.tar.gz'

print(f"Step 4: Create SageMaker model...")
model_name = f'churn-model-{strftime("%Y-%m-%d-%H-%M-%S", gmtime())}'

sagemaker_client.create_model(
    ModelName=model_name,
    PrimaryContainer={
        'Image': f'683313688378.dkr.ecr.{region}.amazonaws.com/sagemaker-scikit-learn:1.2-1-cpu-py3',
        'ModelDataUrl': new_model_path,
        'Environment': {
            'SAGEMAKER_PROGRAM': 'inference.py',
            'SAGEMAKER_SUBMIT_DIRECTORY': new_model_path
        }
    },
    ExecutionRoleArn=ROLE_ARN
)

print(f"Model created: {model_name}")

print("Step 5: Create endpoint config...")
endpoint_config_name = f'churn-config-{strftime("%Y-%m-%d-%H-%M-%S", gmtime())}'

sagemaker_client.create_endpoint_config(
    EndpointConfigName=endpoint_config_name,
    ProductionVariants=[
        {
            'VariantName': 'AllTraffic',
            'ModelName': model_name,
            'InstanceType': 'ml.t2.medium',
            'InitialInstanceCount': 1
        }
    ]
)

print(f"Endpoint config created: {endpoint_config_name}")

print("Step 6: Delete old endpoint if exists...")
try:
    sagemaker_client.delete_endpoint(EndpointName='churn-prediction-endpoint')
    print("Old endpoint deleted, waiting 30 seconds...")
    import time
    time.sleep(30)
except:
    pass

print("Step 7: Create new endpoint...")
endpoint_name = 'churn-prediction-endpoint'

sagemaker_client.create_endpoint(
    EndpointName=endpoint_name,
    EndpointConfigName=endpoint_config_name
)

print(f"\n✅ Endpoint deployment started!")
print(f"Endpoint name: {endpoint_name}")
print(f"\nMonitor: aws sagemaker describe-endpoint --endpoint-name {endpoint_name}")
print(f"\nWait ~5-10 minutes for InService status")

# Cleanup
os.remove('model.tar.gz')
os.remove('model.pkl')
os.remove('model_with_inference.tar.gz')
