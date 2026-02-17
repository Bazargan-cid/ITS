import boto3

dynamodb = boto3.client('dynamodb', region_name='us-east-1')

print("Creating DynamoDB tables...")

# Table 1: Predictions
try:
    dynamodb.create_table(
        TableName='churn-predictions',
        KeySchema=[
            {'AttributeName': 'prediction_id', 'KeyType': 'HASH'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'prediction_id', 'AttributeType': 'S'},
            {'AttributeName': 'customer_id', 'AttributeType': 'S'}
        ],
        GlobalSecondaryIndexes=[
            {
                'IndexName': 'customer_id-index',
                'KeySchema': [
                    {'AttributeName': 'customer_id', 'KeyType': 'HASH'}
                ],
                'Projection': {'ProjectionType': 'ALL'},
                'BillingMode': 'PAY_PER_REQUEST'
            }
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print("✅ Table 'churn-predictions' created")
except dynamodb.exceptions.ResourceInUseException:
    print("⚠️  Table 'churn-predictions' already exists")

# Table 2: Transactions
try:
    dynamodb.create_table(
        TableName='customer-transactions',
        KeySchema=[
            {'AttributeName': 'customer_id', 'KeyType': 'HASH'},
            {'AttributeName': 'transaction_id', 'KeyType': 'RANGE'}
        ],
        AttributeDefinitions=[
            {'AttributeName': 'customer_id', 'AttributeType': 'S'},
            {'AttributeName': 'transaction_id', 'AttributeType': 'S'}
        ],
        BillingMode='PAY_PER_REQUEST'
    )
    print("✅ Table 'customer-transactions' created")
except dynamodb.exceptions.ResourceInUseException:
    print("⚠️  Table 'customer-transactions' already exists")

print("\n🎉 Setup complete! Run: python its_complete.py")
