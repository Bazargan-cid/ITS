import boto3
import sagemaker
from time import gmtime, strftime
import os
import tarfile

# Configuration
BUCKET_NAME = 'powerbank9'
ROLE_ARN = 'arn:aws:iam::991727098664:role/SageMakerRole'
INSTANCE_TYPE = 'ml.m5.xlarge'

# Initialize clients
sagemaker_client = boto3.client('sagemaker')
s3_client = boto3.client('s3')
region = boto3.Session().region_name or 'us-east-1'

# Prepare training script as tar.gz
print("Preparing training code...")
with tarfile.open('sourcedir.tar.gz', 'w:gz') as tar:
    tar.add('train.py')
    tar.add('inference.py')  # Add inference script

# Upload to S3
code_location = f's3://{BUCKET_NAME}/code/sourcedir.tar.gz'
s3_client.upload_file('sourcedir.tar.gz', BUCKET_NAME, 'code/sourcedir.tar.gz')
print(f"Code uploaded to: {code_location}")

# S3 paths
s3_input_data = f's3://{BUCKET_NAME}/customer_churn.csv'
s3_output_path = f's3://{BUCKET_NAME}/sagemaker-output'

print(f"Training data: {s3_input_data}")
print(f"Output path: {s3_output_path}")

# Training job configuration
job_name = f'churn-training-{strftime("%Y-%m-%d-%H-%M-%S", gmtime())}'

training_params = {
    'TrainingJobName': job_name,
    'RoleArn': ROLE_ARN,
    'AlgorithmSpecification': {
        'TrainingImage': f'683313688378.dkr.ecr.{region}.amazonaws.com/sagemaker-scikit-learn:1.2-1-cpu-py3',
        'TrainingInputMode': 'File'
    },
    'InputDataConfig': [
        {
            'ChannelName': 'train',
            'DataSource': {
                'S3DataSource': {
                    'S3DataType': 'S3Prefix',
                    'S3Uri': s3_input_data,
                    'S3DataDistributionType': 'FullyReplicated'
                }
            }
        }
    ],
    'OutputDataConfig': {
        'S3OutputPath': s3_output_path
    },
    'ResourceConfig': {
        'InstanceType': INSTANCE_TYPE,
        'InstanceCount': 1,
        'VolumeSizeInGB': 10
    },
    'StoppingCondition': {
        'MaxRuntimeInSeconds': 3600
    },
    'HyperParameters': {
        'sagemaker_program': 'train.py',
        'sagemaker_submit_directory': code_location,
        'n-estimators': '100',
        'random-state': '42'
    }
}

print(f"\nStarting training job: {job_name}")
print(f"Instance type: {INSTANCE_TYPE}")

# Start training
response = sagemaker_client.create_training_job(**training_params)

print(f"\n✅ Training job started!")
print(f"Job name: {job_name}")
print(f"\nMonitor progress:")
print(f"AWS Console → SageMaker → Training jobs → {job_name}")
print(f"\nOr run: aws sagemaker describe-training-job --training-job-name {job_name}")
